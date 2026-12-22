# Header Parameters

!!! abstract "Definition"
    A **header parameter** is a **function parameter that FastAPI fills from an HTTP request header**. It must be marked with `Header()`.

    - `x_device_id` reads `X-Device-ID`: underscores become hyphens, and case is ignored.
    - Without the marker, FastAPI looks in the query string.

??? quote "Official wording"
    "You can define Header parameters the same way you define `Query`, `Path` and `Cookie` parameters.
    … To declare headers, you need to use `Header`, because otherwise the parameters would be interpreted as query
    parameters." ([FastAPI: Header Parameters](https://fastapi.tiangolo.com/tutorial/header-params/))

Background on headers themselves: [HTTP headers](../web/headers.md).

## Declaring

```python
from typing import Annotated
from fastapi import Header

@app.get("/whoami")                                       # called by the ticket scanners at the doors
def whoami(
    user_agent: Annotated[str | None, Header()] = None,   # reads "User-Agent"
    x_device_id: Annotated[str | None, Header()] = None,  # reads "X-Device-ID"
):
    return {"user_agent": user_agent, "device": x_device_id}
```

```mermaid
flowchart LR
  H["X-Device-ID: north-gate-3<br/>(in the request)"] -- "lowercase" --> L["x-device-id"]
  P["x_device_id<br/>(in your code)"] -- "_ becomes -" --> L
  L --> V["value: 'north-gate-3'"]
```

If you forget `Header()`, FastAPI looks for `?x_device_id=` in the URL instead. The value is then always `None`, even though the client is sending the header.

## Automatic name conversion

> "Most of the standard headers are separated by a 'hyphen' character … But a variable like `user-agent` is invalid in
> Python. So, by default, `Header` will convert the parameter names characters from underscore (`_`) to hyphen (`-`)
> to extract and document the headers. Also, HTTP headers are case-insensitive, so, you can declare them with standard
> Python style (also known as 'snake_case')." (FastAPI docs)

| Python parameter (snake_case) | HTTP header read |
|-------------------------------|------------------|
| `user_agent` | `user-agent` ≡ `User-Agent` |
| `x_device_id` | `x-device-id` ≡ `X-Device-ID` |
| `idempotency_key` | `Idempotency-Key` |

Turn the conversion off with `Header(convert_underscores=False)`. The docs warn that "some HTTP proxies and servers
disallow the usage of headers with underscores", so it is rarely a good idea.

**Required or optional** works as it does everywhere else: no default means required, and a missing one gives a 422 with `"loc": ["header", "x-device-id"]`.
For login headers you usually want a 401 instead. Make the header optional and raise the 401 yourself, or use FastAPI's security helpers.

## Repeated headers

```python
x_token: Annotated[list[str] | None, Header()] = None   # X-Token: foo / X-Token: bar → ["foo", "bar"]
```

## Cookies work the same way

```python
from fastapi import Cookie, Response

@app.get("/me")
def me(session: Annotated[str | None, Cookie()] = None): ...      # reads the "session" cookie

@app.post("/login")
def login(response: Response):
    response.set_cookie("session", new_session_id(), httponly=True, secure=True, samesite="lax", max_age=3600)
```

| | `Header()` | `Cookie()` |
|-|-----------|------------|
| Reads | any request header | one value inside the `Cookie` header |
| Underscore becomes hyphen | yes | no |
| Sent automatically by browsers | only standard ones | yes, on every request to the site |

## Typical uses

| Header | Page |
|--------|------|
| `Authorization: Bearer …`, API keys | [Authentication vs authorization](../design/authentication-authorization.md) |
| `Idempotency-Key` | [Idempotency](../web/idempotency.md) |
| `X-Request-ID` (tracing) | — |
| `Accept-Language` | — |

Header checks that many endpoints share (such as "must carry a valid API key") belong in a
**[dependency](dependency-injection.md#3-a-dependency-that-rejects-requests-header-guard)**. Then the check is written once and can reject the request before the handler runs.

## Setting response headers

Declare a `Response` parameter and add to it. FastAPI merges your headers into the final response:

```python
from fastapi import Response

@app.post("/purchases", status_code=201)
def buy(purchase: PurchaseCreate, response: Response):
    record = save(purchase)
    response.headers["Location"] = f"/purchases/{record['id']}"
    return record
```

## Worked example: a request ID on everything

This gives every request an ID, returns it to the caller and makes it available to your logs. Because it applies to *all* requests, it's middleware rather than a parameter:

```python
import re, uuid
from fastapi import Request

VALID_ID = re.compile(r"[A-Za-z0-9-]{1,64}")

@app.middleware("http")
async def add_request_id(request: Request, call_next):
    given = request.headers.get("X-Request-ID", "")
    request_id = given if VALID_ID.fullmatch(given) else str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
```

```mermaid
sequenceDiagram
  participant C as Client
  participant M as Middleware
  participant H as Handler
  C->>M: GET /concerts
  Note over M: no ID given, so create 8e03...
  M->>H: request.state.request_id = 8e03...
  Note over H: log lines include 8e03...
  H-->>M: response
  M-->>C: 200 + X-Request-ID 8e03...
```

When a user reports a problem, they quote the ID, and you find every related log line at once. The pattern check matters: a header is user input, and writing it to logs unchecked lets someone forge log lines.

## Sending headers

```bash
curl -H "X-Device-ID: north-gate-3" "http://127.0.0.1:8000/whoami"
```

In [`/docs`](openapi-swagger.md), declared headers appear as input fields under **Try it out**.

!!! warning "A header is a claim, not proof"
    Anyone can send `X-Device-ID: north-gate-3` or `X-Role: admin` with curl. Trust an identity only if it comes with something that can't be forged, such as a signed [token](../design/authentication-authorization.md).

## Check yourself

??? question "Your header parameter is always `None`. Name two likely causes."
    `Header()` is missing, so FastAPI is looking in the query string. Or a proxy is dropping the header, which happens to names containing underscores.

??? question "Where should an API key go: `?api_key=…` or a header?"
    A header. URLs are stored in logs and browser history, and they leak through `Referer`.

## Related
[Headers](../web/headers.md) · [Dependency injection](dependency-injection.md) · [Authentication vs authorization](../design/authentication-authorization.md) · [curl](../tools/curl.md)

## Sources
- FastAPI, [Header Parameters](https://fastapi.tiangolo.com/tutorial/header-params/)
- [RFC 9110 §5.1: field names are case-insensitive](https://www.rfc-editor.org/rfc/rfc9110.html)
