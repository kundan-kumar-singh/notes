"""Run with:  pytest -q"""
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

import main

ASHA = {"X-API-Key": "key-a"}
BEN = {"X-API-Key": "key-b"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", str(tmp_path / "test.db"))     # a fresh database for each test
    monkeypatch.setenv("API_KEYS", "key-a:asha,key-b:ben")
    with TestClient(main.app) as c:                                     # 'with' runs the lifespan code
        yield c


def booking(start="09:00", end="10:00", **extra):
    return {"room": "atlas", "title": "Planning", "starts": f"2030-01-31T{start}:00Z",
            "ends": f"2030-01-31T{end}:00Z", **extra}


def test_create_returns_201_location_and_no_private_fields(client):
    r = client.post("/bookings", json=booking(), headers=ASHA)
    assert r.status_code == 201
    assert r.headers["location"] == f"/bookings/{r.json()['id']}"
    assert "owner" not in r.json()


def test_key_is_required(client):
    assert client.post("/bookings", json=booking()).status_code == 401


@pytest.mark.parametrize("start,end,expected", [
    ("09:30", "10:30", 409),        # overlaps the end
    ("08:00", "11:00", 409),        # surrounds it
    ("10:00", "11:00", 201),        # starts exactly when the other ends
])
def test_overlaps(client, start, end, expected):
    client.post("/bookings", json=booking(), headers=ASHA)
    assert client.post("/bookings", json=booking(start, end), headers=BEN).status_code == expected


def test_same_moment_in_another_time_zone_is_a_clash(client):
    client.post("/bookings", json=booking(), headers=ASHA)
    body = booking() | {"starts": "2030-01-31T14:30:00+05:30", "ends": "2030-01-31T15:30:00+05:30"}
    assert client.post("/bookings", json=body, headers=BEN).status_code == 409


@pytest.mark.parametrize("bad", [
    {"ends": "2030-01-31T08:00:00Z"}, {"room": "garage"}, {"title": "  "},
    {"starts": "2030-01-31T09:00:00"}, {"owner": "ben"},
])
def test_bad_input_is_422(client, bad):
    assert client.post("/bookings", json=booking() | bad, headers=ASHA).status_code == 422


def test_retry_with_the_same_key_books_once(client):
    headers = ASHA | {"Idempotency-Key": "k1"}
    first = client.post("/bookings", json=booking(), headers=headers)
    again = client.post("/bookings", json=booking(), headers=headers)
    assert first.json() == again.json()
    assert len(client.get("/bookings", headers=ASHA).json()["items"]) == 1
    assert client.post("/bookings", json=booking(title="Other"), headers=headers).status_code == 422


def test_ten_people_at_once_only_one_wins(client):
    with ThreadPoolExecutor(10) as pool:
        codes = list(pool.map(lambda _: client.post("/bookings", json=booking(), headers=ASHA).status_code, range(10)))
    assert sorted(codes) == [201] + [409] * 9


def test_cancel_frees_the_room_but_only_for_the_owner(client):
    url = client.post("/bookings", json=booking(), headers=ASHA).headers["location"]
    assert client.delete(url, headers=BEN).status_code == 404
    assert client.delete(url, headers=ASHA).status_code == 204
    assert client.post("/bookings", json=booking(), headers=BEN).status_code == 201


def test_paging_visits_everything_once(client):
    for h in range(9, 14):
        client.post("/bookings", json=booking(f"{h:02}:00", f"{h + 1:02}:00"), headers=ASHA)
    seen, after = [], 0
    while after is not None:
        page = client.get("/bookings", params={"after": after, "limit": 2}, headers=ASHA).json()
        seen += [b["id"] for b in page["items"]]
        after = page["next_after"]
    assert len(seen) == len(set(seen)) == 5
