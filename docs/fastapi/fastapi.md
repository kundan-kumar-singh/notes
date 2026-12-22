# FastAPI

!!! abstract "Definition"
    **FastAPI** is a **Python framework for building web APIs from type hints**: you write a typed function, and it handles parsing, validation, JSON conversion and documentation.

    - Built on **Starlette** (web) and **Pydantic** (data); run by an ASGI server such as **Uvicorn**.
    - An endpoint = a **path** + an **HTTP method** + a **function**.

??? quote "Official wording"
    "FastAPI is a modern, fast (high-performance), web framework for building APIs with Python based on
    standard Python type hints." ([FastAPI docs](https://fastapi.tiangolo.com/))

It is built on two libraries:

- **[Starlette](https://starlette.dev/)** for the web parts: routing, requests/responses, middleware and the ASGI app.
- **[Pydantic](pydantic.md)** for the data parts: parsing, validation, serialization and JSON Schema.

```mermaid
flowchart TB
  Y["Your code: functions, type hints, models"] --> F
  subgraph F["FastAPI"]
    S["Starlette<br/>routes, requests, responses, WebSockets"]
    P["Pydantic<br/>parsing, validation, JSON"]
    D["OpenAPI<br/>automatic docs"]
  end
  F -- ASGI --> U["Uvicorn<br/>network and HTTP"]
```

FastAPI itself is a fairly thin layer. Its job is to read your function signatures and wire these libraries together.

## The core idea: one declaration, many jobs

You declare parameters with ordinary [type hints](../python/type-hints.md). From that single declaration FastAPI does:

| Job | Example |
|-----|---------|
| **Parsing / conversion** | `"42"` from the URL → `int` `42` |
| **Validation** | `"abc"` or `0` → automatic [422](../web/status-codes.md) with a precise error ([Data validation](data-validation.md)) |
| **Editor support** | autocomplete on `concert.starts_at` |
| **Serialization** | your return value → JSON ([Response model](response-model.md)) |
| **Documentation** | an [OpenAPI](openapi-swagger.md) schema plus interactive `/docs` |

### With and without the framework

What that declaration saves you, for a single integer in the URL:

```python
# By hand
def get_concert(raw_id: str):
    try:
        concert_id = int(raw_id)
    except ValueError:
        return 422, {"detail": "id must be an integer"}
    if concert_id <= 0:
        return 422, {"detail": "id must be greater than 0"}
    ...                         # and write the documentation separately

# FastAPI
def get_concert(concert_id: Annotated[int, Path(gt=0)]): ...
```

## Path operations

FastAPI's term for an endpoint is a **path operation**: a [path](../web/url.md) plus an [HTTP method](../web/http-methods.md).

```python
from fastapi import FastAPI

app = FastAPI(title="Box Office API")        # the ASGI application

@app.get("/")                                # path operation decorator
def root():                                  # path operation function
    return {"message": "Box Office API is running"}   # dict → JSON automatically
```

| Piece | Name in the docs |
|-------|------------------|
| `"/"` | path |
| `get` | operation (HTTP method) |
| `@app.get("/")` | path operation **[decorator](../python/decorators.md)** |
| `def root()` | path operation **function** |

Decorators exist for every method: `@app.get`, `@app.post`, `@app.put`, `@app.patch`, `@app.delete`, `@app.options`, `@app.head`.

A request to a path you didn't define gets `404 {"detail": "Not Found"}`. Defining `/` gives visitors a friendly landing response.

## The life of a request

```mermaid
flowchart TD
  R[Request] --> MW[Middleware: logging, CORS]
  MW --> RT{Route found?}
  RT -- no --> E1[404 or 405]
  RT -- yes --> DP["Run dependencies and<br/>validate every input"]
  DP -- invalid input --> E2[422]
  DP -- "a dependency raises" --> E3[401, 403, ...]
  DP -- ok --> FN[Your function]
  FN -- "raises HTTPException" --> E4[that status]
  FN -- crashes --> E5[500]
  FN -- returns --> RM["Response model:<br/>check, filter, JSON"]
  RM -- "doesn't fit" --> E5
  RM -- ok --> OK[200 or 201]
```

When something goes wrong, the status code tells you which box to look at. A 422 means your function **never ran**, so a `print` inside it shows nothing.

## Where does each parameter come from?

FastAPI decides from the function signature ([FastAPI: Request Body](https://fastapi.tiangolo.com/tutorial/body/)):

> - "If the parameter is also declared in the **path**, it will be used as a path parameter.
> - If the parameter is of a **singular type** (like `int`, `float`, `str`, `bool`, etc) it will be interpreted as a **query** parameter.
> - If the parameter is declared to be of the type of a **Pydantic model**, it will be interpreted as a request **body**."

Anything else needs an explicit marker: `Header()`, `Cookie()`, `Body()`, `Form()`, `File()`, `Depends()`.

| Source | Page |
|--------|------|
| path | [Path parameters](path-parameters.md) |
| query string | [Query parameters](query-parameters.md) |
| JSON body | [Request body](request-body.md) |
| headers | [Header parameters](header-parameters.md) |
| other functions | [Dependency injection](dependency-injection.md) |

All of them can appear in one function:

```python
@app.patch("/concerts/{concert_id}")
def update_concert(
    concert_id: int,                                 # name is in the path   → path
    changes: ConcertUpdate,                          # a Pydantic model      → body
    email_buyers: bool = False,                      # simple type           → query
    user_agent: Annotated[str | None, Header()] = None,   # marked           → header
    db: Annotated[Session, Depends(get_db)] = None,       # marked           → dependency
): ...
```

### Every parameter source

| Marker | Reads from | Used automatically when |
|--------|-----------|--------------------------|
| `Path()` | the URL path | the name appears in `{…}` |
| `Query()` | after the `?` | it's a simple type |
| `Body()` | the JSON body | it's a Pydantic model |
| `Header()` | a request header | never; must be marked |
| `Cookie()` | a cookie | never |
| `Form()` | an HTML form field | never |
| `File()` / `UploadFile` | an uploaded file | the type is `UploadFile` |
| `Depends()` | another function's result | never |
| `Security()` | like `Depends()`, plus OAuth scopes | never |

Some types are supplied by FastAPI itself, with no marker: `Request`, `Response`, `BackgroundTasks` and `WebSocket`.

### What FastAPI answers without your help

| Request | Answer |
|---------|:------:|
| Your function returns normally | 200 |
| Unknown path | 404 |
| Known path, wrong method (including `HEAD` or `OPTIONS` if you didn't declare them) | 405 + `Allow` |
| Invalid path, query, header, cookie or body | 422 |
| `HTTPBearer`, `OAuth2PasswordBearer` or `APIKeyHeader` finds no credentials (recent versions; some older ones sent 403) | 401 |
| Your code crashes, or the response doesn't fit the response model | 500 |

## A complete minimal app

```python
from typing import Annotated
from fastapi import FastAPI, HTTPException, Path

app = FastAPI(title="Box Office API")
concerts = {42: {"id": 42, "artist": "Blue Lanterns", "venue": "Harbour Hall", "seats_left": 180}}

@app.get("/concerts/{concert_id}")
def get_concert(concert_id: Annotated[int, Path(gt=0)]):
    if (concert := concerts.get(concert_id)) is None:
        raise HTTPException(status_code=404, detail="Concert not found")
    return concert
```

Run with `fastapi dev main.py` ([ASGI & Uvicorn](asgi-uvicorn.md)) and open `http://127.0.0.1:8000/docs` ([OpenAPI & Swagger](openapi-swagger.md)).

Try these and predict each answer first:

| Request | Response |
|---------|----------|
| `GET /concerts/42` | 200 and the concert |
| `GET /concerts/43` | 404 `Concert not found` (your code) |
| `GET /concerts/0` | 422, breaks `gt=0` (your code never ran) |
| `GET /concerts/abc` | 422, not an integer |
| `DELETE /concerts/42` | 405, the path exists but not for DELETE |
| `GET /concert/42` | 404 `Not Found` (no such route) |

The two 404s mean different things. Your own `detail` text is what tells them apart.

## Organising a bigger app

Split endpoints into modules with `APIRouter` and include them in the main app (`app.include_router(router, prefix="/concerts")`).
See [Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/) and [Dependency injection → modular code](dependency-injection.md#where-dependencies-live-in-a-real-project).

A layout that works well for small and medium services:

```text
app/
├── main.py              creates the app, includes routers, sets up middleware
├── config.py            settings read from environment variables
├── deps.py              shared dependencies: database session, current user
├── routers/
│   ├── concerts.py      HTTP only: parameters, status codes
│   └── purchases.py
├── services/
│   └── ticketing.py     business rules, no FastAPI imports
├── models.py            database tables
└── schemas.py           Pydantic models for input and output
tests/
└── test_ticketing.py
```

```mermaid
flowchart LR
  R["Router<br/>speaks HTTP"] --> S["Service<br/>decides the rules"] --> D["Database layer<br/>stores and loads"]
```

The benefit of the service layer is that a rule such as "at most six tickets per person" can be tested, or reused from a script, without going through HTTP.

## Testing

```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_missing_concert_is_404():
    r = client.get("/concerts/9999")
    assert r.status_code == 404
    assert r.json() == {"detail": "Concert not found"}

def test_bad_id_is_422():
    assert client.get("/concerts/abc").status_code == 422
```

No server is needed. Run it with `pytest`. Test the failures as well as the success, because that's where contracts usually break.

## When FastAPI is, and isn't, the right choice

| Good fit | Consider something else |
|----------|-------------------------|
| JSON APIs, microservices, serving ML models | a content site with admin pages and forms: **Django** includes them |
| Many calls to slow services or LLMs | heavy CPU work inside requests: use a worker queue |
| You want validation and docs for free | a tiny internal script: you may not need an API |

## Check yourself

??? question "You add a `print()` at the top of a handler. The client gets 422 and nothing prints. Why?"
    Validation failed, so the function was never called. Read the `detail` list in the response; `loc` names the field.

??? question "`def buy(purchase: PurchaseCreate, gift: bool = False)`: where does each value come from?"
    `purchase` is a Pydantic model, so it comes from the JSON body. `gift` is a simple type that isn't in the path, so it's a query parameter: `?gift=true`.

## Related
[ASGI & Uvicorn](asgi-uvicorn.md) · [Path parameters](path-parameters.md) · [Pydantic](pydantic.md) · [OpenAPI & Swagger](openapi-swagger.md) · [API](../web/api.md)

## Sources
- [FastAPI documentation](https://fastapi.tiangolo.com/) · [Features](https://fastapi.tiangolo.com/features/) · [First Steps](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [Starlette](https://starlette.dev/)
