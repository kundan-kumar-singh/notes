# Project: build a booking API from start to finish

The other pages explain one idea each. This one puts them together in a single small program: an API for booking meeting
rooms, with a login, a database, tests and a plan for deploying it. The code below runs as shown, and its 15 tests pass.

!!! tip "How to use this page"
    Read each step, **try to write it yourself**, then compare. The complete files are at the [end](#the-complete-code).

## What we're building

*"Staff book one of three rooms. Two bookings can't overlap. People can see and cancel their own bookings."*

```mermaid
flowchart TD
  C[Client] -- "X-API-Key" --> API
  subgraph API["Booking API"]
    direction TB
    A["Who are you?<br/>current_user"] --> V["Is the input valid?<br/>BookingCreate"] --> R["Is the room free?<br/>one transaction"] --> O["What may you see?<br/>BookingOut"]
  end
  R <--> D[(SQLite)]
  O --> C
```

## Step 1: write the contract first

Before any code, decide what callers will see. This table *is* the design:

| Need | Request | Success | Failures |
|------|---------|---------|----------|
| Book a room | `POST /bookings` | 201 + `Location` | 401, 409 room taken, 422 |
| See my bookings | `GET /bookings?room=&after=&limit=` | 200 | 401, 422 |
| Cancel one | `DELETE /bookings/{id}` | 204 | 401, 404 |
| Is it running? | `GET /health` | 200 | — |

Two decisions are hidden in there. A taken room is **409**, not 422, because the request is fine and only clashes with what's stored. Cancelling *someone else's* booking gives **404**, not 403, so nobody can discover which bookings exist.

→ [REST](web/rest.md) · [Status codes](web/status-codes.md)

## Step 2: describe valid input

```python
class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    room: Literal["atlas", "birch", "cedar"]
    title: str = Field(min_length=3, max_length=80)
    starts: AwareDatetime
    ends: AwareDatetime
```

| Choice | What it prevents |
|--------|------------------|
| `Literal[…]` | bookings for rooms that don't exist |
| `extra="forbid"` | a client sending `owner` and booking in someone else's name |
| `AwareDatetime` | times without a time zone. "09:00" means nothing until you know where |
| a model validator | an end before the start, or a week-long booking |

→ [Data validation](fastapi/data-validation.md) · [Pydantic](fastapi/pydantic.md)

## Step 3: the overlap rule

This is the heart of the program. When do two bookings clash?

```text
existing:            09:00 ■■■■■■■■■■ 10:00
A: 08:00-09:00  ■■■■■■                            ends as the other starts: no clash
B: 09:30-10:30                 ■■■■■■■■■■         clash
C: 08:00-11:00  ■■■■■■■■■■■■■■■■■■■■■■■■■■■       clash
D: 10:00-11:00                       ■■■■■■■■     starts as the other ends: no clash
```

Listing every kind of overlap is confusing. Turn it round: they *don't* clash if one ends before the other starts. So they clash when **both** of these are true:

```sql
starts < :new_end  AND  ends > :new_start
```

Using `<` and not `<=` is what allows back-to-back bookings.

## Step 4: two people, one room, the same second

The obvious code checks whether the room is free, then inserts. Between those two steps, someone else can do the same:

```mermaid
sequenceDiagram
  participant A as Asha
  participant D as Database
  participant B as Ben
  A->>D: is atlas free at 9?
  D-->>A: yes
  B->>D: is atlas free at 9?
  D-->>B: yes
  A->>D: insert
  B->>D: insert
  Note over D: booked twice
```

It's the same [race condition](concurrency/threading.md#race-conditions-and-locks) as with threads, but a Python lock won't help here: with several workers, each has its own. The **database** has to be the referee. `BEGIN IMMEDIATE` takes SQLite's write lock before the check, so Ben has to wait until Asha has finished:

```python
db.execute("BEGIN IMMEDIATE")
# check for a clash, insert, COMMIT
```

In PostgreSQL you'd use an **exclusion constraint** instead, which makes an overlap impossible however the data gets in:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE bookings ADD CONSTRAINT no_overlap
  EXCLUDE USING gist (room WITH =, tstzrange(starts, ends) WITH &&) WHERE (status = 'active');
```

## Step 5: survive a retry

Asha presses *Book*, her train enters a tunnel, and the app tries again. Without help she'd get "409, room taken" — by herself. With an [`Idempotency-Key`](web/idempotency.md), the second request returns the first answer:

```mermaid
flowchart TD
  A["POST with key k1"] --> B{Has this user<br/>used k1 before?}
  B -- no --> C[Check, then book] --> D[201]
  B -- "yes, same booking" --> E["201 with the saved booking"]
  B -- "yes, different booking" --> F["422: a client bug"]
```

`UNIQUE (owner, idem_key)` in the table backs this up, and including the owner means that two users can pick the same key without affecting each other.

## Step 6: who's asking?

`current_user` is a [dependency](fastapi/dependency-injection.md). It turns a header into a name, or stops the request with a 401. Three details matter:

- Keys are kept in memory as **hashes**, and compared with `compare_digest`.
- They come from an [environment variable](linux/environment-variables.md), never from the code.
- Each query includes `owner = ?`. The rule "only your own" is **part of the question** you ask the database, so it can't be forgotten later.

## Step 7: test what matters

A test that only checks the happy path proves little. These check the promises we made:

| Promise | Test |
|---------|------|
| No double booking | overlapping, surrounding, and back-to-back times |
| …in any time zone | 14:30+05:30 clashes with 09:00Z |
| …under pressure | ten simultaneous requests: exactly one gets 201 |
| Retrying is safe | the same key twice gives one booking |
| Privacy | the response has no `owner`; Ben can't cancel Asha's booking |

**Check that your tests can fail.** Change `<` to `<=` in the overlap query and run them. If nothing goes red, the test isn't testing what you think.

## Step 8: run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install "fastapi[standard]" pytest httpx
pytest -q                                              # 15 passed
API_KEYS="demo-key:asha" fastapi dev main.py
```

In another terminal:

```bash
B=http://127.0.0.1:8000
curl -i --json '{"room":"atlas","title":"Planning","starts":"2030-01-31T09:00:00Z","ends":"2030-01-31T10:00:00Z"}' \
     -H "X-API-Key: demo-key" "$B/bookings"            # 201; send it again: 409
curl -s -H "X-API-Key: demo-key" "$B/bookings?limit=5"
curl -i -X DELETE -H "X-API-Key: demo-key" "$B/bookings/1"
```

Or open `http://127.0.0.1:8000/docs` and use *Try it out*.

## Step 9: from laptop to cloud

```mermaid
flowchart LR
  subgraph L["Today: your laptop"]
    U1[Uvicorn] --> S1[(SQLite file)]
  end
  subgraph P["Production"]
    direction LR
    LB["Load balancer<br/>HTTPS"] --> W1[App, AZ a]
    LB --> W2[App, AZ b]
    W1 --> R[(RDS PostgreSQL<br/>Multi-AZ)]
    W2 --> R
    SM[Secrets Manager] -.-> W1
    SM -.-> W2
    W1 -.-> CW[Logs and alarms]
    W2 -.-> CW
  end
  L ==> P
```

| Change | Why | Read |
|--------|-----|------|
| SQLite → PostgreSQL | several servers need one shared database | [RDS](cloud/rds.md) |
| `fastapi dev` → a service with workers | restarts after crashes, uses all cores | [ASGI & Uvicorn](fastapi/asgi-uvicorn.md) · [systemd](linux/jobs-signals.md#worked-example-a-systemd-service) |
| HTTPS in front | keys must not travel in plain text | [EC2 example](cloud/ec2.md#worked-example-from-nothing-to-a-public-api) |
| Database reachable only from the app | limits the damage of a mistake | [Security groups](cloud/vpc-security-groups.md) |
| Rate limits | someone will try to guess keys | [Rate limiting](design/rate-limiting.md) |

## Make it yours

Each of these takes you a step further, roughly from easy to hard:

1. `GET /bookings/{id}`, with 404 for other people's bookings.
2. `PATCH /bookings/{id}` to change the title or time. The overlap check must ignore the booking itself.
3. `GET /rooms/{room}/free?date=…` to list the free gaps in a day.
4. An email confirmation that doesn't slow down the response. What if the email fails?
5. Weekly bookings. What should happen when week 3 clashes?
6. Move it to PostgreSQL with the exclusion constraint, and make all the tests pass again.

## The complete code

??? example "main.py"

    ```python
    --8<-- "examples/booking_api/main.py"
    ```

??? example "test_main.py"

    ```python
    --8<-- "examples/booking_api/test_main.py"
    ```

## Related
[FastAPI](fastapi/fastapi.md) · [CRUD & partial updates](design/crud-partial-updates.md) · [Idempotency](web/idempotency.md) · [Dependency injection](fastapi/dependency-injection.md) · [Exercises](exercises.md)

## Sources
- [SQLite: Transactions](https://www.sqlite.org/lang_transaction.html) (`BEGIN IMMEDIATE`)
- PostgreSQL docs, [Exclusion constraints](https://www.postgresql.org/docs/current/ddl-constraints.html#DDL-CONSTRAINTS-EXCLUSION)
- FastAPI, [Testing](https://fastapi.tiangolo.com/tutorial/testing/)
