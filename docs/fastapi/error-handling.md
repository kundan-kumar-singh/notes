# Error Handling

!!! abstract "Definition"
    **Error handling** in an API means **turning every failure into a clear HTTP response**: the right status code plus a body that says what went wrong.

    - In FastAPI you **`raise HTTPException(status_code, detail)`**.
    - **4xx:** the caller can fix it. **5xx:** you have to.

An API reports failure with an **[HTTP status code](../web/status-codes.md)** (4xx = the client's fault, 5xx = yours)
and a **body that explains the problem**.

!!! tip "In plain words"
    A good error answers three questions for the caller: *What happened? Is it my fault? What should I do now?* A bad one says "Something went wrong".

```mermaid
flowchart TD
  X[Something goes wrong] --> Q{Who can fix it?}
  Q -- "the caller" --> C["4xx: say what to change<br/>log at info level"]
  Q -- "you" --> S["5xx: say little<br/>log everything, alert"]
  Q -- "another service" --> U["502, 503 or 504:<br/>say try again later"]
```

## `HTTPException`

> "To return HTTP responses with errors to the client you use `HTTPException`. … Because it's a Python exception, you
> don't `return` it, you `raise` it." ([FastAPI: Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/))

```python
from fastapi import HTTPException, status

@app.get("/concerts/{concert_id}")
def get_concert(concert_id: int):
    concert = concerts.get(concert_id)              # dict.get → None instead of KeyError
    if concert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Concert not found")
    return concert
```

Response: `404` with `{"detail": "Concert not found"}`.

- **`raise`** stops the function immediately, even from inside a helper or a [dependency](dependency-injection.md).
- `detail` can be any JSON-serialisable value (a string, dict or list).
- `headers={...}` adds response headers. For example, a 401 should carry `WWW-Authenticate` ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) requires it).

Because it's an exception, it passes through every function above it, wherever it was raised:

```mermaid
flowchart BT
  A["load_order(): raise HTTPException 404"] --> B["close_order(): not caught"] --> C["path operation: not caught"] --> D["FastAPI's handler:<br/>404 + JSON body"]
```

## Choosing the code

| Situation | Code |
|-----------|------|
| the request can't be understood | 400 |
| missing or invalid credentials | 401 (+ `WWW-Authenticate`) |
| authenticated but not allowed | 403 |
| ID not found | 404 |
| wrong method for this path | 405 (+ `Allow`) |
| duplicate / state conflict | 409 |
| it existed, but was permanently removed | 410 |
| the record changed since the client read it (`If-Match`) | 412 |
| the upload is too large | 413 |
| unsupported file or body format | 415 |
| input breaks a business rule that Pydantic can't express | 422 (or 400) |
| too many requests | 429 (+ `Retry-After`) |
| an unexpected bug | 500: don't raise it, let it happen and log it |
| another service gave a bad answer | 502 |
| temporarily overloaded, or the database is down | 503 (+ `Retry-After`) |
| another service took too long | 504 |

Details: [Status codes](../web/status-codes.md) · [Authentication vs authorization](../design/authentication-authorization.md).

## Errors FastAPI raises for you

| Cause | Code |
|-------|------|
| invalid path/query/header/body | 422 `RequestValidationError` ([Data validation](data-validation.md)) |
| unknown route | 404 |
| wrong method on a known path | 405 |
| return value doesn't match the response model | 500 `ResponseValidationError` |
| any uncaught exception in your code | 500 (details only in the server log) |

Everything not turned into an HTTP error becomes a plain 500. The client sees `Internal Server Error` and nothing else, and the full traceback goes to your log. That's deliberate: a traceback reveals file paths, library versions and sometimes data.

## Custom exception handlers

Define a domain exception once and map it to HTTP in one place:

```python
from fastapi import Request
from fastapi.responses import JSONResponse

class SeatTaken(Exception):
    def __init__(self, seat: str):
        self.seat = seat

@app.exception_handler(SeatTaken)
async def handle_seat_taken(request: Request, exc: SeatTaken):
    return JSONResponse(status_code=409, content={"detail": f"Seat {exc.seat} has just been sold"})
```

**Why bother, when `HTTPException` is simpler?** Because business code shouldn't know about HTTP. A service that raises `SeatTaken` can also be used by the box-office till program or a test, where a "409" means nothing.

```mermaid
flowchart LR
  S["Ticketing service<br/>raises SeatTaken"] --> H["One handler<br/>translates it"]
  H --> R["409 + JSON"]
  S2["Till at the box office<br/>calls the same service"] --> L["catches it,<br/>offers another seat"]
```

### Customising validation errors

```python
from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"errors": exc.errors()})
```

## Worked example: one error shape for everything

Clients are easier to write when every error looks the same. This follows RFC 9457:

```python
import logging
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("app")
app = FastAPI()

def problem(status: int, title: str, headers=None, **extra) -> JSONResponse:
    return JSONResponse({"type": "about:blank", "title": title, "status": status, **extra},
                        status_code=status, headers=headers, media_type="application/problem+json")

@app.exception_handler(StarletteHTTPException)          # also covers unknown routes
async def http_error(request: Request, exc: StarletteHTTPException):
    return problem(exc.status_code, str(exc.detail), headers=exc.headers)

@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    errors = [{"field": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in exc.errors()]
    return problem(422, "Some fields are not valid", errors=jsonable_encoder(errors))

@app.exception_handler(Exception)                       # the last resort
async def crashed(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return problem(500, "Something went wrong on our side")
```

Register the handler for **Starlette's** `HTTPException`. FastAPI's own class is a subclass of it, and built-in 404s and 405s use the parent, so handling only FastAPI's version would miss them.

| Problem Details field | Meaning | Example |
|-----------------------|---------|---------|
| `type` | a URL that identifies the kind of error | `https://example.com/errors/out-of-stock` |
| `title` | a short summary, the same every time | `Not enough seats` |
| `status` | the HTTP status code | `409` |
| `detail` | what happened this time | `You asked for 4 seats and 2 are left` |
| `instance` | which occurrence it was | `/purchases/8812` |
| your own fields | anything else useful | `"seats_left": 2` |

## Good practice

- Never leak stack traces or SQL in `detail`. Log them on the server instead.
- Keep one error shape across the API. [RFC 9457 "Problem Details"](https://www.rfc-editor.org/rfc/rfc9457) (`application/problem+json`) is a standard one.
- Check existence before acting, so PATCH and DELETE on a missing ID return 404 rather than 500 (a `KeyError`).

### When another service fails

Your API is often a client too. Turn the other side's failure into an honest answer, and always set a timeout:

```python
try:
    r = httpx.get("https://payments.example.com/charges/ch_81", timeout=3)
    r.raise_for_status()
except httpx.TimeoutException:
    raise HTTPException(504, "The payment service took too long") from None
except httpx.HTTPError as exc:
    log.warning("payment service failed: %s", exc)
    raise HTTPException(502, "The payment service is unavailable") from exc
```

## Common mistakes

- **`except Exception: pass`.** The error disappears and you debug blind. Catch only what you can handle.
- **`return HTTPException(...)`** instead of `raise`. The client gets a 200-style response containing a strange object.
- **Catching `Exception` around code that raises `HTTPException`.** Your careful 404 becomes a 500. Catch specific exceptions, or re-raise.
- **Different messages for "no such user" and "wrong password".** That tells attackers which accounts exist.

## Check yourself

??? question "The database is down. 500 or 503?"
    503 says "temporary, try later", which is more useful to clients and load balancers. An unexpected bug is a 500.

??? question "Why log a 500 with a full traceback, but not a 422?"
    A 500 is your bug and you need the details. A 422 is a normal caller mistake; logging tracebacks for those buries the real problems.

## Related
[Status codes](../web/status-codes.md) · [Data validation](data-validation.md) · [Dependency injection](dependency-injection.md) · [Authentication vs authorization](../design/authentication-authorization.md)

## Sources
- FastAPI, [Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [RFC 9457: Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
