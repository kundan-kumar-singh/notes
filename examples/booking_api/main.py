"""Meeting-room booking API: one small app that uses most of the ideas in these notes.

Run:  API_KEYS="demo-key:asha" fastapi dev main.py
"""
import hashlib
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

# --- Settings -----------------------------------------------------------------
DB_PATH = os.getenv("DB_PATH", "bookings.db")


def load_keys() -> dict[str, str]:
    """API_KEYS="key1:asha,key2:ben" -> {sha256(key1): "asha", ...}"""
    pairs = (p.split(":", 1) for p in os.getenv("API_KEYS", "").split(",") if ":" in p)
    return {hashlib.sha256(k.strip().encode()).hexdigest(): u.strip() for k, u in pairs}


# --- Database -----------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id       INTEGER PRIMARY KEY,
    room     TEXT NOT NULL,
    title    TEXT NOT NULL,
    starts   TEXT NOT NULL,
    ends     TEXT NOT NULL,
    status   TEXT NOT NULL DEFAULT 'active',
    owner    TEXT NOT NULL,
    idem_key TEXT,
    UNIQUE (owner, idem_key)
);
CREATE INDEX IF NOT EXISTS idx_room_time ON bookings (room, starts);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=5, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]


# --- Models: one per role -----------------------------------------------------
class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    room: Literal["atlas", "birch", "cedar"]
    title: str = Field(min_length=3, max_length=80)
    starts: AwareDatetime = Field(description="Must include a time zone", examples=["2030-01-31T09:00:00Z"])
    ends: AwareDatetime

    @model_validator(mode="after")
    def check_times(self):
        if self.ends <= self.starts:
            raise ValueError("ends must be after starts")
        if self.ends - self.starts > timedelta(hours=8):
            raise ValueError("a booking can last at most 8 hours")
        return self


class BookingOut(BaseModel):
    id: int
    room: str
    title: str
    starts: datetime
    ends: datetime
    status: str                     # owner and idem_key are deliberately left out


class BookingPage(BaseModel):
    items: list[BookingOut]
    next_after: int | None = None


# --- Who is calling? ----------------------------------------------------------
def current_user(x_api_key: Annotated[str | None, Header()] = None) -> str:
    given = hashlib.sha256((x_api_key or "").encode()).hexdigest()
    for stored, user in load_keys().items():
        if secrets.compare_digest(given, stored):
            return user
    raise HTTPException(401, "Missing or invalid API key", headers={"WWW-Authenticate": "ApiKey"})


User = Annotated[str, Depends(current_user)]


# --- App ----------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = connect()
    conn.executescript(SCHEMA)
    conn.close()
    yield


app = FastAPI(title="Booking API", version="1.0.0", lifespan=lifespan)


def utc(value: datetime) -> str:
    """One fixed format, so that comparing text also compares time."""
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@app.get("/health")
def health(db: Db):
    db.execute("SELECT 1")
    return {"status": "ok"}


@app.post("/bookings", status_code=201, response_model=BookingOut, responses={409: {"description": "Room taken"}})
def create_booking(
    body: BookingCreate, user: User, db: Db, response: Response,
    idempotency_key: Annotated[str | None, Header(max_length=100)] = None,
):
    starts, ends = utc(body.starts), utc(body.ends)
    db.execute("BEGIN IMMEDIATE")                      # take the write lock BEFORE checking
    try:
        if idempotency_key:
            old = db.execute("SELECT * FROM bookings WHERE owner = ? AND idem_key = ?",
                             (user, idempotency_key)).fetchone()
            if old:
                if (old["room"], old["title"], old["starts"], old["ends"]) != (body.room, body.title, starts, ends):
                    raise HTTPException(422, "This Idempotency-Key was used for a different booking")
                db.execute("COMMIT")
                response.headers["Location"] = f"/bookings/{old['id']}"
                return dict(old)                       # a retry: same answer, no second booking
        clash = db.execute(
            "SELECT id FROM bookings WHERE room = ? AND status = 'active' AND starts < ? AND ends > ?",
            (body.room, ends, starts)).fetchone()
        if clash:
            raise HTTPException(409, f"Room {body.room} is already booked at that time")
        row = db.execute(
            "INSERT INTO bookings (room, title, starts, ends, owner, idem_key) VALUES (?,?,?,?,?,?) RETURNING *",
            (body.room, body.title, starts, ends, user, idempotency_key)).fetchone()
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
    response.headers["Location"] = f"/bookings/{row['id']}"
    return dict(row)


@app.get("/bookings")
def list_bookings(
    user: User, db: Db,
    room: Literal["atlas", "birch", "cedar"] | None = None,
    after: Annotated[int, Query(ge=0, description="next_after from the previous page")] = 0,
    limit: Annotated[int, Query(gt=0, le=50)] = 20,
) -> BookingPage:
    rows = db.execute(
        "SELECT * FROM bookings WHERE owner = ? AND id > ? AND (? IS NULL OR room = ?) ORDER BY id LIMIT ?",
        (user, after, room, room, limit + 1)).fetchall()   # one extra row tells us if there is more
    items = [BookingOut(**dict(r)) for r in rows[:limit]]
    return BookingPage(items=items, next_after=items[-1].id if len(rows) > limit else None)


@app.delete("/bookings/{booking_id}", status_code=204)
def cancel_booking(booking_id: int, user: User, db: Db):
    done = db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ? AND owner = ?", (booking_id, user))
    if done.rowcount == 0:
        raise HTTPException(404, "Booking not found")      # also when it belongs to someone else
