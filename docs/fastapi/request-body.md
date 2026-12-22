# Request Body

!!! abstract "Definition"
    The **request body** is the **data a client sends inside the HTTP message**, usually as JSON, to create or change something.

    - In FastAPI, a parameter whose type is a **Pydantic model** is read from the body.
    - Used with `POST`, `PUT` and `PATCH`. Don't send one with `GET`.

??? quote "Official wording"
    "When you need to send data from a client (let's say, a browser) to your API, you send it as a
    **request body**. … To declare a request body, you use Pydantic models with all their power and benefits."
    ([FastAPI: Request Body](https://fastapi.tiangolo.com/tutorial/body/))

The body carries **the data itself**: what to create or what to change. It travels after the [headers](../web/headers.md),
normally as [JSON](../web/json.md) with `Content-Type: application/json`.

> "To send data, you should use one of: `POST` (the most common), `PUT`, `DELETE` or `PATCH`. Sending a body with a
> `GET` request has an undefined behavior in the specifications." (FastAPI docs)

```mermaid
flowchart LR
  B["bytes<br/>{'artist': 'Blue Lanterns', ...}"] --> J{Valid JSON?}
  J -- no --> E["422<br/>json_invalid"]
  J -- yes --> S{Matches<br/>the model?}
  S -- no --> E2["422<br/>one entry per problem"]
  S -- yes --> O["ConcertCreate object<br/>passed to your function"]
```

## Declaring a body

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

class ConcertCreate(BaseModel):
    artist: str = Field(min_length=2, max_length=100)
    starts_at: datetime
    price: int = Field(ge=0)                              # in cents
    genre: Literal["rock", "jazz", "classical"] = "rock"

@app.post("/concerts", status_code=201)
def create_concert(concert: ConcertCreate):      # a Pydantic model type → read from the body
    ...
```

> "With just that Python type declaration, FastAPI will:
>
> - Read the body of the request as JSON.
> - Convert the corresponding types (if needed).
> - Validate the data. If the data is invalid, it will return a nice and clear error, indicating exactly where and what was the incorrect data.
> - Give you the received data in the parameter `item`.
> - Generate JSON Schema definitions for your model.
> - Those schemas will be part of the generated OpenAPI schema." (FastAPI docs)

By the first line of your function, `concert` is a **validated `ConcertCreate` instance**, not a raw dict.
Invalid input never reaches your code ([Data validation](data-validation.md)).

### Accept only what the client may decide

Compare what a client *should* send with what you *store*:

| Field | Client sends it? | Who sets it |
|-------|:----------------:|-------------|
| `artist`, `starts_at`, `price`, `genre` | ✔ | the client |
| `id` | ✘ | the database |
| `status` | ✘ | your code (`"draft"` until tickets go on sale) |
| `seats_left` | ✘ | your code, from the size of the venue |
| `created_by` | ✘ | the login, never the body |

If your input model includes `created_by`, anyone can create records in someone else's name. This class of bug is called **mass assignment**, and it's why the input model should be separate from the stored one.

## What the client sends

```bash
curl -X POST "http://127.0.0.1:8000/concerts" \
     -H "Content-Type: application/json" \
     -d '{"artist": "Blue Lanterns", "starts_at": "2027-09-12T19:30", "price": 3500, "genre": "jazz"}'
```

| Body | Result |
|------|--------|
| `{"artist": "Blue Lanterns", "starts_at": "2027-09-12T19:30", "price": 3500}` | 201; `genre` defaults to `"rock"` |
| the same with `"genre": "polka"` | 422 `literal_error` |
| the same with `"price": -5` | 422 `greater_than_equal` |
| the same without `starts_at` | 422 `missing` |
| `not json` | 422 `json_invalid` |

A 422 lists **every** problem at once, so the client can fix them together:

```json
{"detail": [
  {"type": "missing", "loc": ["body", "starts_at"], "msg": "Field required", "input": {"artist": "Blue Lanterns", "price": -5}},
  {"type": "greater_than_equal", "loc": ["body", "price"], "msg": "Input should be greater than or equal to 0",
   "input": -5, "ctx": {"ge": 0}}
]}
```

`loc` is the path to the field, which a frontend can use to highlight the right input box.

### Body problems and their codes

| Problem | Best code | What FastAPI does by itself |
|---------|:---------:|------------------------------|
| Broken JSON | 400 | 422 `json_invalid` |
| Missing or invalid field | 422 | 422 |
| Wrong `Content-Type` | 415 | 422 |
| Body too large | 413 | no limit: set one in nginx, or check it yourself |
| Valid, but clashes with stored data | 409 | nothing: raise it in your code |

## Body + path + query in one function

```python
@app.patch("/concerts/{concert_id}")
def update(concert_id: int, patch: ConcertUpdate, email_buyers: bool = False): ...
#          path             body                  query
```

## Using the data

```python
concert.starts_at                # attribute access, with autocomplete: a real datetime
concert.model_dump()             # → dict
concert.model_dump(exclude_unset=True)   # → only fields the client sent (for PATCH)
```

See [Pydantic](pydantic.md) for `model_dump` and [CRUD & partial updates](../design/crud-partial-updates.md) for create/update patterns.

## Nested data and lists

Models can contain other models. Validation goes all the way down, and `loc` tells you exactly where it failed:

```python
class Seat(BaseModel):
    row: str = Field(pattern="^[A-Z]$")
    number: int = Field(gt=0)

class PurchaseCreate(BaseModel):
    concert_id: int
    seats: list[Seat] = Field(min_length=1, max_length=6)
    gift_message: str | None = None
```

```mermaid
classDiagram
  class PurchaseCreate {
    int concert_id
    list~Seat~ seats
    str gift_message
  }
  class Seat {
    str row
    int number
  }
  PurchaseCreate "1" *-- "1..6" Seat
```

Sending `"number": 0` in the second seat gives `"loc": ["body", "seats", 1, "number"]`. `max_length=6` does two jobs: it's the "six tickets per person" rule, and it stops a request with a million items. Always limit lists.

## Variants
- **Several body models**: `def f(item: Item, user: User)` expects `{"item": {...}, "user": {...}}`.
- **A single value in the body**: `importance: Annotated[int, Body()]`.
- **Embed a single model under a key**: `Body(embed=True)`.
- **Form data / files** (HTML forms, uploads): `Form()`, `File()`, `UploadFile` (needs `python-multipart`).

| `Content-Type` | Declare with | Looks like |
|----------------|--------------|------------|
| `application/json` | a Pydantic model, `Body()` | `{"a": 1}` |
| `application/x-www-form-urlencoded` | `Form()` | `a=1&b=2` |
| `multipart/form-data` | `UploadFile`, `File()`, `Form()` | parts split by a boundary line |
| anything else (XML, binary) | `await request.body()` | raw bytes |

A request has **one** body format, so you can't mix a JSON model with `Form()` or `File()` in one endpoint.

### Uploading a file

```python
from fastapi import HTTPException, UploadFile

MAX = 5 * 1024 * 1024

@app.post("/photos", status_code=201)
async def upload_photo(photo: UploadFile):
    if photo.content_type not in {"image/jpeg", "image/png"}:
        raise HTTPException(415, "Only JPEG and PNG are accepted")
    data = await photo.read(MAX + 1)            # never read an unlimited amount
    if len(data) > MAX:
        raise HTTPException(413, "The file is larger than 5 MB")
    return {"size": len(data)}
```

`content_type` and `filename` come from the client and can be false. Create your own filename, and check the file's contents if it matters.

## Check yourself

??? question "A client sends `{\"row\": \"F\", \"number\": 12, \"colour\": \"red\"}` as a `Seat`. What happens to `colour`?"
    By default it's silently dropped. With `extra="forbid"` in the model's config, the request gets a 422. Forbidding helps clients notice typos.

??? question "Why do you get 422 when you send `artist=Blue+Lanterns&price=3500` as the body?"
    That's form encoding, not JSON. Send JSON with the right `Content-Type`, or declare the fields with `Form()`.

## Related
[JSON](../web/json.md) · [Pydantic](pydantic.md) · [Data validation](data-validation.md) · [CRUD & partial updates](../design/crud-partial-updates.md) · [HTTP methods](../web/http-methods.md)

## Sources
- FastAPI, [Request Body](https://fastapi.tiangolo.com/tutorial/body/) · [Body – Fields](https://fastapi.tiangolo.com/tutorial/body-fields/)
- [RFC 9110 §9.3.3 POST](https://www.rfc-editor.org/rfc/rfc9110.html)
