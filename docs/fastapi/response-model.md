# Response Model (Output Validation & Filtering)

!!! abstract "Definition"
    A **response model** is a **Pydantic model describing what an endpoint returns**. FastAPI uses it to check, filter and document the output.

    - Fields that aren't in the model are **removed**, which keeps secrets from leaking.
    - If your data doesn't fit the model, the client gets `500`, because it's a server bug.

??? quote "Official wording"
    "You can declare the type used for the response by annotating the *path operation function* **return
    type**. … FastAPI will use this return type to: **Validate** the returned data … Add a **JSON Schema** for the
    response … **Serialize** the returned data to JSON … But most importantly: It will **limit and filter** the output
    data to what is defined in the return type. This is particularly important for **security**."
    ([FastAPI: Response Model](https://fastapi.tiangolo.com/tutorial/response-model/))

[Data validation](data-validation.md) protects your server from bad input. The response model protects your clients and
your data from **bad or over-sharing output**.

## The problem it solves

Stored records often hold fields clients must never see: password hashes, internal notes, cost prices.

```python
concerts = {
    42: {"id": 42, "artist": "Blue Lanterns", "price": 3500, "seats_left": 180,
         "artist_fee": 900_000},        # what the band is paid: nobody else's business
}
```

```mermaid
flowchart LR
  D["Stored record<br/>id, artist, price,<br/>seats_left, artist_fee"] --> F{{"ConcertOut<br/>acts as a filter"}}
  F --> J["Sent to client<br/>id, artist, price, seats_left"]
  F -. dropped .-> X["artist_fee"]
```

This is safer than removing secrets by hand. With `del record["internal_notes"]`, the next secret column someone adds is exposed by default. With an output model, it's hidden by default.

## Two ways to declare it

```python
from pydantic import BaseModel

class ConcertOut(BaseModel):
    id: int
    artist: str
    price: int
    seats_left: int        # artist_fee deliberately absent

# A) response_model= on the decorator: use when you return a dict / DB object
@app.get("/concerts/{concert_id}", response_model=ConcertOut)
def get_concert(concert_id: int):
    return concerts[concert_id]                # the full dict, filtered by FastAPI

# B) return type annotation: use when you return the model itself
@app.get("/v2/concerts/{concert_id}")
def get_concert_v2(concert_id: int) -> ConcertOut:
    return ConcertOut(**concerts[concert_id])
```

> "If you declare both a return type and a `response_model`, the `response_model` will take priority." (FastAPI docs)

Response for both: `{"id": 42, "artist": "Blue Lanterns", "price": 3500, "seats_left": 180}`

## What happens on the way out

1. Your function returns a value (dict, model, ORM object, list…).
2. FastAPI validates it against the response model.
   **If it doesn't fit (say a required field is missing), that's a bug in *your* code**, and the client gets a **500**
   rather than malformed data.
3. Fields not declared in the model are **dropped**.
4. The result is serialized to JSON.

The direction of the error is the easiest way to remember this:

```mermaid
flowchart LR
  C[Client] -- "bad input: 422<br/>the client's mistake" --> S[Your API]
  S -- "bad output: 500<br/>your mistake" --> C
```

If you see `ResponseValidationError` in the log, compare the returned data with the model. Usually a field is `None` where the model says `str`, or an old record lacks a newer field.

## Lists

```python
@app.get("/concerts", response_model=list[ConcertOut])
def list_concerts():
    return list(concerts.values())
```

### Wrap lists so they can grow

A bare JSON array has no room for anything else. Returning an object lets you add paging details later without breaking clients:

```python
class ConcertPage(BaseModel):
    items: list[ConcertOut]
    total: int
    next_offset: int | None = None

@app.get("/concerts")
def list_concerts(offset: int = 0, limit: int = 10) -> ConcertPage: ...
```

## Fine-tuning

| Decorator parameter | Effect |
|---------------------|--------|
| `response_model_exclude_unset=True` | omit fields that were never set (only defaults) |
| `response_model_exclude_none=True` | omit `None` fields |
| `response_model_include={"id", "status"}` / `response_model_exclude={...}` | quick ad-hoc filtering (prefer separate models) |
| `response_model=None` | turn off response-model generation |

### Different views for different people

An admin may see more than a customer. Don't make every field optional and hope the right ones are filled in. Use two models, and choose explicitly:

```python
class ConcertForPromoter(ConcertOut):
    artist_fee: int | None = None

@app.get("/concerts/{concert_id}")
def get_concert(concert_id: int) -> ConcertOut: ...

@app.get("/promoter/concerts/{concert_id}", dependencies=[Depends(require_promoter)])
def get_concert_for_promoter(concert_id: int) -> ConcertForPromoter: ...
```

### Returning other things

| To return | Use | Content type |
|-----------|-----|--------------|
| nothing (204) | `status_code=204` and no return value | — |
| JSON you built yourself | `JSONResponse(content, status_code=…)` | `application/json` |
| a web page | `HTMLResponse("<h1>Hi</h1>")` | `text/html` |
| plain text | `PlainTextResponse("ok")` | `text/plain` |
| a file | `FileResponse("report.pdf")` | guessed from the name |
| a large or live stream | `StreamingResponse(generator())` | you set it |
| a redirect | `RedirectResponse("/new-url")`, which sends 307 by default | — |
| anything else | `Response(data, media_type="application/xml")` | you set it |

These bypass the response model, so **nothing is filtered or checked**. The same goes for returning a `JSONResponse` yourself.

## Model design

Keep separate models for input and output: `ConcertCreate`, `ConcertUpdate`, `ConcertOut`
([Pydantic → one model per role](pydantic.md#8-model-design-one-model-per-role)). The classic example from the FastAPI docs is
`UserIn` (with a password) versus `UserOut` (without it).

## Test that secrets stay secret

A two-line test protects you from a future change to the model:

```python
def test_artist_fee_is_never_returned():
    assert "artist_fee" not in client.get("/concerts/42").json()
```

## Check yourself

??? question "You return a dict containing `password_hash`, with `response_model=UserOut` that lacks it. Does the client see it?"
    No, FastAPI drops it. Without a response model, the whole dict would be sent.

??? question "A handler works locally but returns 500 for some old records. The log says `ResponseValidationError: status Field required`. Whose fault is it?"
    The server's. Those stored records have no `status`, but the response model promises one. Fix the data, or make the field optional and document it.

## Related
[Pydantic](pydantic.md) · [Data validation](data-validation.md) · [OpenAPI & Swagger](openapi-swagger.md) · [CRUD & partial updates](../design/crud-partial-updates.md)

## Sources
- FastAPI, [Response Model – Return Type](https://fastapi.tiangolo.com/tutorial/response-model/) · [Extra Models](https://fastapi.tiangolo.com/tutorial/extra-models/)
- Pydantic, [Serialization](https://pydantic.dev/docs/validation/latest/concepts/serialization/)
