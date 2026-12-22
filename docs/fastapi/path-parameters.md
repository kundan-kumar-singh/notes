# Path Parameters

!!! abstract "Definition"
    A **path parameter** is a **variable part of the URL path**, written in braces, that identifies one specific resource: `/concerts/{concert_id}`.

    - **Always required.** Without it, it's a different URL.
    - The name in `{…}` must match the function's parameter name.
    - Its type hint converts and checks it; a bad value gives `422`.

Use one to **identify a specific resource** (see [REST](../web/rest.md) and [URL → path vs query](../web/url.md#path-vs-query-a-design-rule)).

```mermaid
flowchart TD
  U["GET /concerts/42"] --> M["matches<br/>/concerts/{concert_id}"]
  M --> S["'42'<br/>text"]
  S -- "int" --> I["42<br/>number"]
  I -- "gt=0" --> F["get_concert(42)"]
  S -. "'abc'" .-> E[422]
  I -. "0" .-> E
```

## Declaring

```python
@app.get("/concerts/{concert_id}")
def get_concert(concert_id: int):      # same name as in {…}
    ...
```

A path parameter is **always required**. `/concerts/` is a different URL and does not match this route.

## Type conversion

URLs are text, so without a type hint the function receives `"42"` (a `str`). With `: int`, FastAPI provides:

- **"Data conversion"**: "converting the string that comes from an HTTP request into Python data" → `42`
- **"Data validation"**: `/concerts/abc` returns 422:

```json
{"detail": [{"type": "int_parsing", "loc": ["path", "concert_id"],
             "msg": "Input should be a valid integer, unable to parse string as an integer", "input": "abc"}]}
```

A classic bug: no type hint, then `concerts.get("42")` on a dict with `int` keys always returns `None`, so every lookup gives 404.

## Numeric validation with `Path`

```python
from typing import Annotated
from fastapi import Path

@app.get("/concerts/{concert_id}")
def get_concert(
    concert_id: Annotated[int, Path(gt=0, title="Concert ID", description="The number in the poster's QR code link")],
): ...
```

| Argument | Meaning |
|----------|---------|
| `gt` / `ge` | greater than / greater than or equal |
| `lt` / `le` | less than / less than or equal |
| `min_length`, `max_length`, `pattern` | for `str` path parameters |
| `title`, `description`, `examples` | shown in [`/docs`](openapi-swagger.md) |

`Path(...)` goes inside [`Annotated`](../python/annotated-literal.md). The request is rejected **before your function runs**
(see [Data validation](data-validation.md)). Checking at the boundary avoids pointless work and keeps handler code
focused on valid input.

**Should a wrong ID be 422 or 404?** With `gt=0`, asking for concert `-5` gives 422: "that can't be an ID". Without the rule it gives 404: "no
such concert". Both are defensible. Put a rule in `Path` only if it's truly permanent. `lt=10000` looks harmless until concert 10,000 is announced.

## Fixed values: `Enum` or `Literal`

```python
from enum import Enum

class Genre(str, Enum):
    rock = "rock"
    jazz = "jazz"

@app.get("/concerts/genre/{genre}")
def by_genre(genre: Genre): ...         # /docs shows a dropdown; other values → 422
```

### Types you can use

| Type hint | Accepts | Rejects (422) |
|-----------|---------|---------------|
| `str` | any text without `/` | — |
| `int` | `42`, `-5` | `abc`, `1.5` |
| `float` | `1.5`, `3` | `abc` |
| `bool` | `true`, `1`, `yes`, `on` and their opposites | `maybe` |
| `UUID` | `8e03978e-40d5-43e8-bc93-6894a57f9324` | `123` |
| `date`, `datetime` | `2026-01-31`, `2026-01-31T09:30:00Z` | `31/01/2026` |
| `Enum`, `Literal[…]` | only the listed values | anything else |
| `{name:path}` with `str` | text **including** `/` | — |

## Order matters

Routes are matched **in declaration order**:

```python
@app.get("/concerts/tonight")              # declare fixed paths FIRST
def tonight(): ...

@app.get("/concerts/{concert_id}")         # otherwise "tonight" would be parsed as an id (→ 422)
def get_concert(concert_id: int): ...
```

```mermaid
flowchart TD
  R["GET /concerts/tonight"] --> A{"1. /concerts/{id}"}
  A -- "matches! 'tonight' is any text" --> B["int('tonight') fails"] --> C[422]
  A -. "the correct route is never tried" .-> D["2. /concerts/tonight"]
```

FastAPI picks the first route whose **shape** matches, and only then checks types. It doesn't go back and try the next one.

## Paths containing slashes

`/files/{file_path:path}` makes the parameter capture the rest of the path, including `/`.

!!! warning "Never open a path from a user as it is"
    A client can ask for `/files/../../etc/passwd`, percent-encoded to get past simple filters. Resolve the path, then confirm it's still inside your folder:

    ```python
    from pathlib import Path as FilePath
    BASE = FilePath("/srv/files").resolve()

    @app.get("/files/{file_path:path}")
    def read_file(file_path: str):
        target = (BASE / file_path).resolve()
        if not target.is_relative_to(BASE) or not target.is_file():
            raise HTTPException(404, "File not found")
        return FileResponse(target)
    ```

## Several path parameters

```python
@app.get("/customers/{customer_id}/tickets/{ticket_id}")
def get_ticket(customer_id: int, ticket_id: int): ...
```

Check that the two belong together. If ticket 9001 belongs to customer 8, then `/customers/7/tickets/9001` should be 404. Skipping
that check is a common security hole, because it lets people open (and use) other customers' tickets by changing one number:

```python
ticket = tickets.get(ticket_id)
if ticket is None or ticket["customer_id"] != customer_id:
    raise HTTPException(404, "Ticket not found")
```

### Numbers or UUIDs?

| | `42` | `8e03978e-40d5-43e8-…` |
|-|--------|------------------------|
| Easy to read out loud | yes | no |
| Reveals how many records you have | yes | no |
| Guessable | yes | practically not |
| Can be created without asking the database | no | yes |

Declare UUIDs with `ticket_id: UUID` and FastAPI validates the format. Hard-to-guess IDs are **not** a replacement for permission checks.

## Check yourself

??? question "`/users/me` returns 422 saying the ID must be an integer. What happened?"
    `/users/{user_id}` is declared first and swallowed `me`. Declare `/users/me` above it.

??? question "Can a path parameter have a default value?"
    No. If the segment is missing, it's a different URL. For an optional value, use a query parameter or a second route.

## Related
[URL](../web/url.md) · [Query parameters](query-parameters.md) · [Type hints](../python/type-hints.md) · [Annotated](../python/annotated-literal.md) · [Data validation](data-validation.md)

## Sources
- FastAPI, [Path Parameters](https://fastapi.tiangolo.com/tutorial/path-params/) · [Path Parameters and Numeric Validations](https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/)
- [RFC 3986 §3.3 (path)](https://www.rfc-editor.org/rfc/rfc3986.html)
