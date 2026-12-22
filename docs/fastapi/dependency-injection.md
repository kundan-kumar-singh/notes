# Dependency Injection (DI)

!!! abstract "Definition"
    **Dependency injection** (DI) means **a function declares what it needs, and something else provides it**, instead of the function creating it itself.

    - In FastAPI you write **`Depends(some_function)`**. FastAPI calls that function for each request and passes in the result.
    - **Used for:** database sessions, the current user, permission checks, shared parameters, settings.
    - **The gain:** no repeated code, and easy replacement in tests.

!!! tip "In plain words"
    A chef doesn't leave the kitchen to buy tomatoes. They write "tomatoes" on a list and someone delivers them. On a practice day, plastic tomatoes can be delivered and the recipe stays the same. Declaring a dependency is writing that list.

## The general concept

??? quote "Official wording"
    **FastAPI.** "'Dependency Injection' means, in programming, that there is a way for your code (in this
    case, your *path operation functions*) to declare things that it requires to work and use: 'dependencies'. And then,
    that system (in this case FastAPI) will take care of doing whatever is needed to provide your code with those needed
    dependencies ('inject' the dependencies)." ([FastAPI: Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/))

> **Origin.** Martin Fowler named the pattern in 2004: "The basic idea of the Dependency Injection is to have a
> separate object, an assembler, that populates a field in the lister class with an appropriate implementation for the
> finder interface." He described three styles: *constructor*, *setter* and *interface* injection.
> ([Fowler, *Inversion of Control Containers and the Dependency Injection pattern*](https://martinfowler.com/articles/injection.html))

The core move is **inversion of control**. A component doesn't **create** what it needs; it **declares** it, and
something outside (the "assembler", "container" or framework) **supplies** it.

```python
# Without DI: the function builds its own dependency (hard-wired, hard to test)
def list_concerts():
    db = PostgresConnection("prod-host")      # tightly coupled
    return db.query(...)

# With DI: the function asks for one; someone else decides which
def list_concerts(db: Database):
    return db.query(...)
```

Benefits: **no repeated setup code**, **one place to change** (swap Postgres for SQLite, or a real DB for a fake),
**testability**, and **separation of concerns**. FastAPI lists the uses as "shared logic", "share database connections"
and "enforce security, authentication, role requirements".

```mermaid
flowchart LR
  subgraph A["Without DI"]
    F1["list_concerts()"] -- "creates" --> P1[(Postgres, always)]
  end
  subgraph B["With DI"]
    F2["list_concerts(db)"]
    P2[(Postgres)] -- "in production" --> F2
    P3[(Fake store)] -- "in tests" --> F2
  end
```

## DI in FastAPI: `Depends`

A **dependency** (also called a "dependable") is "just a function that can take all the same parameters that a *path
operation function* can take". "You can think of it as a *path operation function* without the 'decorator'." (FastAPI docs)

Nothing in the function marks it as a dependency. It **becomes** one when an endpoint refers to it through `Depends(...)`.

### Recipe

```python
from typing import Annotated
from fastapi import Depends

def get_thing() -> Thing:                   # 1. a plain function
    ...

ThingDep = Annotated[Thing, Depends(get_thing)]   # 2. an alias (optional but recommended)

@app.get("/x")
def endpoint(thing: ThingDep):              # 3. declare it as a parameter
    ...
```

Pass the **function itself**, `Depends(get_thing)`, not `Depends(get_thing())`. FastAPI calls it on every request.

### How FastAPI resolves a request

1. Match the route.
2. Find every `Depends(...)` in the signature, **recursively** (a dependency can have its own dependencies: "sub-dependencies").
3. Call each dependency, parsing *its* parameters from the request (path, query, headers, body…).
4. **Cache** each result for the duration of the request, so a dependency used twice runs once (`Depends(fn, use_cache=False)` turns this off).
5. Call your path operation with the results injected.
6. If any dependency **raises** (e.g. `HTTPException`), stop and return that error. The handler never runs.

---

Dependencies form a tree. Here `get_db` is needed in two places, but runs only once for each request:

```mermaid
flowchart BT
  T["get_token()<br/>reads the header"] --> U["get_current_user()"]
  DB["get_db()<br/>runs once, result shared"] --> U
  U --> AD["require_admin()"]
  AD --> E["delete_concert()"]
  DB --> E
```

FastAPI works from the leaves upwards. If `get_token` raises a 401, nothing above it runs.

### All the forms at a glance

| Form | Written as | Used for |
|------|-----------|----------|
| **Function** | `Depends(get_store)` | any shared value |
| **Class** | `Depends(Pagination)` | grouped parameters |
| **With settings** | `Depends(require_role("admin"))` | the same check with different values |
| **With clean-up** | a function using `yield` | sessions, files, locks |
| **Sub-dependency** | a dependency that itself uses `Depends` | token → user → admin check |
| **On one endpoint, no value** | `@app.get(…, dependencies=[Depends(check)])` | checks only |
| **On a router** | `APIRouter(dependencies=[…])` | a whole section, such as `/admin` |
| **On the app** | `FastAPI(dependencies=[…])` | every endpoint |

## 1. Simplest dependency: a shared resource

```python
ConcertStore = dict[int, dict]
concerts: ConcertStore = {...}

def get_store() -> ConcertStore:
    return concerts

StoreDep = Annotated[ConcertStore, Depends(get_store)]

@app.get("/concerts/{concert_id}")
def get_concert(concert_id: int, store: StoreDep):
    if (concert := store.get(concert_id)) is None:
        raise HTTPException(404, "Concert not found")
    return concert
```

Swap `get_store` for a real database session later, and **no endpoint changes**.

## 2. A dependency with its own parameters: pagination

A dependency's parameters are request parameters, so common [query parameters](query-parameters.md) can be declared once:

```python
from fastapi import Query

def pagination(
    offset: Annotated[int, Query(ge=0)] = 0,
    limit:  Annotated[int, Query(gt=0, le=50)] = 10,
) -> dict[str, int]:
    return {"offset": offset, "limit": limit}

PageDep = Annotated[dict[str, int], Depends(pagination)]

@app.get("/concerts")
def list_concerts(store: StoreDep, page: PageDep):
    items = list(store.values())
    return {"total": len(items), "items": items[page["offset"] : page["offset"] + page["limit"]]}
```

`GET /concerts?offset=10&limit=5` now works, with validation and `/docs` entries, and the endpoint declares neither
parameter itself. (Use `ge=0` for offset: `gt=0` would reject an explicit `offset=0`.) More in [Pagination](../design/pagination.md).

A **class** works as well: `Depends(Pagination)` calls `Pagination(offset=…, limit=…)` ([Classes as Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/classes-as-dependencies/)).

## 3. A dependency that rejects requests: header guard

```python
from fastapi import Header

PARTNERS = {"demo-key-radio": {"read"}, "demo-key-promoter": {"read", "delete"}}   # production: store hashes, not keys

def require_delete_key(x_api_key: Annotated[str | None, Header()] = None) -> str:
    if x_api_key not in PARTNERS:                 # missing or unknown
        raise HTTPException(401, "Missing or unknown API key", headers={"WWW-Authenticate": "ApiKey"})
    if "delete" not in PARTNERS[x_api_key]:       # known, but not allowed to do this
        raise HTTPException(403, "This key can't delete concerts")
    return x_api_key

DeleteKeyDep = Annotated[str, Depends(require_delete_key)]

@app.delete("/concerts/{concert_id}", status_code=204)
def delete_concert(concert_id: int, store: StoreDep, key: DeleteKeyDep):
    ...
```

This is the shape of every real auth system in FastAPI ([Authentication vs authorization](../design/authentication-authorization.md)).
If the return value isn't needed, attach the dependency to the decorator instead:
`@app.delete(..., dependencies=[Depends(require_delete_key)])`, or to a whole router or app.

### A dependency that takes settings

What if one endpoint needs role `admin` and another needs `planner`? Write a function that **returns** a dependency:

```python
def require_role(role: str):
    def check(user: Annotated[dict, Depends(get_current_user)]) -> dict:
        if role not in user["roles"]:
            raise HTTPException(403, f"Needs role: {role}")
        return user
    return check

@app.delete("/concerts/{concert_id}", dependencies=[Depends(require_role("admin"))])
def delete_concert(concert_id: int): ...

@app.post("/refunds")
def refund(user: Annotated[dict, Depends(require_role("box_office"))]): ...
```

Here you *do* write the brackets, because `require_role("admin")` returns the function that FastAPI will call.

## 4. Dependencies with `yield`: setup and teardown

```python
def get_db():
    db = SessionLocal()          # setup: runs before the endpoint
    try:
        yield db                 # the injected value
    finally:
        db.close()               # teardown: runs after the response is produced
```

The standard pattern for database sessions, files and locks ([Dependencies with yield](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/)).

```mermaid
sequenceDiagram
  participant F as FastAPI
  participant D as get_db
  participant E as Endpoint
  F->>D: start
  Note over D: open the session
  D-->>F: yield db
  F->>E: endpoint(db)
  alt success
    E-->>F: result
  else error
    E-->>F: exception
    F->>D: exception is raised at the yield
  end
  F->>D: continue after the yield
  Note over D: finally: close the session
```

The `finally` block runs either way. Without it, every failed request leaks a connection, and the app stops working once the pool is empty.
To save on success and undo on failure:

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise                 # always re-raise, or the error is hidden
    finally:
        db.close()
```

## 5. Testing: override dependencies

```python
app.dependency_overrides[get_store] = lambda: {42: {...fake...}}
```

([Testing Dependencies with Overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/))

A complete test with a clean store for each test:

```python
import pytest
from fastapi.testclient import TestClient

@pytest.fixture
def client():
    fake = {42: {"id": 42, "artist": "Test Band", "seats_left": 1}}
    app.dependency_overrides[get_store] = lambda: fake
    yield TestClient(app)
    app.dependency_overrides.clear()          # don't affect other tests

def test_reads_from_the_fake_store(client):
    assert client.get("/concerts/42").json()["artist"] == "Test Band"
```

The key is the **original function**, and the value is what to call instead. The endpoint code doesn't change at all.

## Where dependencies live in a real project

Put shared dependencies in their own module (e.g. `app/deps.py` or `app/db.py`) and import them into routers. To change
the database you then edit one file. The [official full-stack template](https://github.com/fastapi/full-stack-fastapi-template) uses
`backend/app/api/deps.py`.

## Dependency, middleware or plain function?

```mermaid
flowchart TD
  A{Must it run for every<br/>request, even 404s?} -- yes --> M["Middleware<br/>request IDs, timing, CORS"]
  A -- no --> B{Does it need the request,<br/>or setup and cleanup?}
  B -- yes --> D["Dependency<br/>login, database session, paging"]
  B -- no --> P["Plain function<br/>just call it"]
```

Not everything should be a dependency. `booking_fee(price)` needs no request data and no cleanup, so a normal call is clearer.

## Check yourself

??? question "You write `Depends(get_db())` and get an error at startup. Why?"
    The brackets call the function immediately and hand FastAPI its result. FastAPI needs the function itself, so that it can call it for each request.

??? question "Two dependencies both use `Depends(get_db)`. How many sessions does one request open?"
    One. The result is cached for the request, so both share it, and their changes are part of the same transaction.

??? question "Why use dependency overrides instead of mocking with patch?"
    You replace something at its declared connection point rather than by its import path, so moving files doesn't break the tests.

## Related
[Annotated (aliases)](../python/annotated-literal.md#annotated-as-a-reusable-alias) · [Header parameters](header-parameters.md) · [Pagination](../design/pagination.md) · [Authentication vs authorization](../design/authentication-authorization.md) · [Error handling](error-handling.md)

## Sources
- M. Fowler, [Inversion of Control Containers and the Dependency Injection pattern](https://martinfowler.com/articles/injection.html) (2004)
- FastAPI, [Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) · [Classes as Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/classes-as-dependencies/) · [Sub-dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/sub-dependencies/) · [Dependencies with yield](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/) · [Testing Dependencies](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
