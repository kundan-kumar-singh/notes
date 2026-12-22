# CRUD over HTTP & Partial Updates

!!! abstract "Definition"
    **CRUD** is the four basic operations on stored data: **C**reate, **R**ead, **U**pdate, **D**elete. Over HTTP they map to `POST`, `GET`, `PUT`/`PATCH` and `DELETE`.

    - **`PUT`** replaces the whole record: fields you leave out are reset.
    - **`PATCH`** changes only the fields you send: fields you leave out stay as they are.

In a [RESTful](../web/rest.md) API, the four operations map onto [HTTP methods](../web/http-methods.md):

| CRUD | HTTP | Path | Success | Body in → out |
|------|------|------|---------|---------------|
| Create | `POST` | `/concerts` | **201 Created** (+ `Location`) | `ConcertCreate` → `ConcertOut` |
| Read (list) | `GET` | `/concerts` | 200 | query params → `list[ConcertOut]` |
| Read (one) | `GET` | `/concerts/{id}` | 200 / 404 | — → `ConcertOut` |
| Update (replace) | `PUT` | `/concerts/{id}` | 200 | full model → `ConcertOut` |
| Update (partial) | `PATCH` | `/concerts/{id}` | 200 | `ConcertUpdate` (all optional) → `ConcertOut` |
| Delete | `DELETE` | `/concerts/{id}` | **204 No Content** / 404 | — → nothing |

```mermaid
flowchart LR
  C[Client] -- "ConcertCreate<br/>artist, starts_at, price" --> API
  C -- "ConcertUpdate<br/>only the changes" --> API
  API -- "ConcertOut<br/>public fields" --> C
  API <-- "full record<br/>+ internal fields" --> DB[(Database)]
```

### Every status code a CRUD API returns

| Operation | Success | Likely failures |
|-----------|---------|-----------------|
| Create | `201` + `Location`; `202` if it's finished later | `409` duplicate, `422` invalid fields |
| Read one | `200`; `304` if the client's cached copy is current | `404` no such record |
| Read list | `200`, with `[]` when nothing matches | `422` bad filter or page size |
| Replace | `200` or `204`; `201` if PUT created it | `404`, `409`, `412` version mismatch, `422` |
| Partial update | `200` or `204` | `404`, `409` not allowed in this state, `412`, `415` wrong patch format, `422` |
| Delete | `204`; `200` with a body; `202` if queued | `404`, `409` other records depend on it |
| **Any of them** | | `400` broken JSON, `401` not logged in, `403` not allowed, `405` method not offered, `429` too many, `500` bug |

## One model per role

```python
Status = Literal["draft", "on_sale", "sold_out", "cancelled"]

class ConcertCreate(BaseModel):              # what a client MUST send to create
    artist: str = Field(min_length=2, max_length=100)
    starts_at: datetime
    price: int = Field(ge=0)                 # in cents

class ConcertUpdate(BaseModel):              # what a client MAY change (all optional)
    starts_at: datetime | None = None
    price: int | None = Field(default=None, ge=0)
    status: Status | None = None

class ConcertOut(BaseModel):                 # what a client MAY see
    id: int
    artist: str
    starts_at: datetime
    price: int
    status: Status
```

Reusing the create model for updates fails: a PATCH of `{"price": 4000}` would return **422 "field required"** for
`artist` and `starts_at`. The update model also **limits what can be changed**: `id` and `artist` aren't in it, because people bought tickets to see *that* band.

## Create (POST)

```python
@app.post("/concerts", status_code=201, response_model=ConcertOut)
def create_concert(concert: ConcertCreate, response: Response):
    new_id = next_id()                                        # in real life the DB assigns it
    record = {"id": new_id, "status": "draft", **concert.model_dump()}
    concerts[new_id] = record
    response.headers["Location"] = f"/concerts/{new_id}"      # RFC 9110 §9.3.3 SHOULD
    return record
```

The server sets `id` and `status`, and `**` merges the validated client fields ([Unpacking](../python/unpacking-comprehensions.md)).
POST is **not idempotent**: sending it twice creates two records. See [Idempotency](../web/idempotency.md).

**What to send back.** Returning the whole new record saves the client a second request and shows values it couldn't know, such as the `id` and the `"draft"` status.

## Replace (PUT) vs partial update (PATCH)

FastAPI's docs warn about PUT: if the body omits a stored field, "the input model would take the default value … And
the data would be saved with that 'new'" value ([Body – Updates](https://fastapi.tiangolo.com/tutorial/body-updates/)).
PUT means "here is the **whole** new state". PATCH means "here are **only the changes**".

### The PATCH recipe

> "Retrieve the stored data. Put that data in a Pydantic model. Generate a `dict` without default values from the
> input model (using `exclude_unset`). … Create a copy of the stored model, updating its attributes with the received
> partial updates (using the `update` parameter)." (FastAPI docs, *Partial updates recap*)

```python
@app.patch("/concerts/{concert_id}", response_model=ConcertOut)
def update_concert(concert_id: int, patch: ConcertUpdate):
    stored = concerts.get(concert_id)
    if stored is None:
        raise HTTPException(404, "Concert not found")
    changes = patch.model_dump(exclude_unset=True)    # only fields the client sent
    stored.update(changes)
    return stored
```

Why `exclude_unset` matters:

| Client sends | `model_dump()` | `model_dump(exclude_unset=True)` |
|--------------|----------------|----------------------------------|
| `{"price": 4000}` | `{"starts_at": None, "price": 4000, "status": None}` ✘ the concert loses its date | `{"price": 4000}` ✔ |

Details in [Pydantic → exclude_unset](../fastapi/pydantic.md#exclude_unset-precisely).

```mermaid
flowchart LR
  S["Stored<br/>starts_at: 12 Sept, 19:30<br/>price: 3500<br/>status: on_sale"] --> M((merge))
  P["Client sent<br/>price: 4000"] -- "exclude_unset" --> M
  M --> R["Result<br/>starts_at: 12 Sept, 19:30<br/>price: 4000<br/>status: on_sale"]
```

**One gap remains.** The update model allows `None`, so an explicit `{"starts_at": null}` passes validation and wipes a required field. Reject it:

```python
from pydantic import field_validator

class ConcertUpdate(BaseModel):
    starts_at: datetime | None = None
    price: int | None = Field(default=None, ge=0)
    status: Status | None = None

    @field_validator("starts_at", "price", "status")
    @classmethod
    def not_null(cls, v):
        if v is None:                       # runs only for fields the client actually sent
            raise ValueError("cannot be null")
        return v
```

Pydantic doesn't run field validators on defaults, so leaving the field out is still fine.

### Two standard PATCH formats

| | JSON Merge Patch ([RFC 7396](https://www.rfc-editor.org/rfc/rfc7396)) | JSON Patch ([RFC 6902](https://www.rfc-editor.org/rfc/rfc6902)) |
|-|------------------|------------|
| Content type | `application/merge-patch+json` | `application/json-patch+json` |
| Body | `{"price": 4000, "support_act": null}` | `[{"op": "replace", "path": "/price", "value": 4000}]` |
| `null` means | remove the field | an ordinary value |
| Edit one item in a list | no, only replace the whole list | yes: `add`, `remove`, `replace`, `move`, `copy`, `test` |
| Choose it for | nearly every API; the recipe above is close to it | documents and precise list edits |

### Two people editing at once: the lost update

```mermaid
sequenceDiagram
  participant A as Asha
  participant S as Server
  participant B as Ben
  A->>S: GET concert (version 3)
  B->>S: GET concert (version 3)
  A->>S: PATCH, If-Match 3
  S-->>A: 200, now version 4
  B->>S: PATCH, If-Match 3
  S-->>B: 412 Precondition Failed
  Note over B: reload, look at Asha's change, try again
```

Without a version check, Ben silently overwrites Asha's work. Give each record a `version`, and make the database do the check in a single statement:

```sql
UPDATE concerts
SET    price = 4000, version = version + 1
WHERE  id = 42 AND version = 3;
-- 0 rows changed? Someone else got there first.
```

This is called **optimistic locking**: assume clashes are rare, and detect them when they happen. The version can travel in `ETag` and `If-Match` headers (reply 412) or as a field in the body (reply 409).

| | Optimistic locking | Pessimistic locking |
|-|--------------------|---------------------|
| Idea | detect a clash when saving | prevent it by locking first |
| How | `WHERE version = 3` | `SELECT … FOR UPDATE` |
| Others must wait? | no | yes |
| Best when | clashes are rare | clashes are common, and the lock is short |

### Not every change is allowed

A status usually follows a path, and `Literal` alone can't enforce that:

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> on_sale
  on_sale --> sold_out: last seat sold
  sold_out --> on_sale: a ticket is returned
  draft --> cancelled
  on_sale --> cancelled
  sold_out --> cancelled
  cancelled --> [*]
```

```python
ALLOWED = {
    "draft":     {"on_sale", "cancelled"},
    "on_sale":   {"sold_out", "cancelled"},
    "sold_out":  {"on_sale", "cancelled"},
    "cancelled": set(),                      # refunds have gone out, so there's no way back
}

if "status" in changes and changes["status"] != stored["status"] \
        and changes["status"] not in ALLOWED[stored["status"]]:
    raise HTTPException(409, f"Can't go from {stored['status']} to {changes['status']}")
```

## Delete

```python
@app.delete("/concerts/{concert_id}", status_code=204)
def delete_concert(concert_id: int):
    if concerts.pop(concert_id, None) is None:
        raise HTTPException(404, "Concert not found")
```

DELETE is idempotent in effect ([Idempotency](../web/idempotency.md)). Deletion is usually restricted to some users
([Authentication vs authorization](authentication-authorization.md)). Many systems **soft-delete** instead (`deleted_at` timestamp).

| | Hard delete | Soft delete |
|-|-------------|-------------|
| What happens | the row is gone | `deleted_at` is set |
| Undo | from a backup | easy |
| Every query must | — | exclude deleted rows (easy to forget) |
| Privacy law ("erase my data") | satisfies it | usually doesn't, on its own |

## The same thing with a real database

The examples use a dictionary to keep attention on HTTP. With SQLAlchemy, the shape is the same:

```python
@app.patch("/concerts/{concert_id}", response_model=ConcertOut)
def update_concert(concert_id: int, patch: ConcertUpdate, db: Annotated[Session, Depends(get_db)]):
    concert = db.get(Concert, concert_id)
    if concert is None:
        raise HTTPException(404, "Concert not found")
    for field, value in patch.model_dump(exclude_unset=True).items():
        setattr(concert, field, value)
    db.commit()
    db.refresh(concert)
    return concert          # needs from_attributes=True in ConcertOut's config
```

## Checklist for a CRUD resource
- [ ] plural noun URL, no verbs ([REST](../web/rest.md))
- [ ] separate Create / Update / Out models
- [ ] 201 + `Location` on create, 204 on delete, 404 for unknown IDs
- [ ] PATCH uses `exclude_unset=True`
- [ ] list endpoint is paginated ([Pagination](pagination.md))
- [ ] write operations are protected ([Auth](authentication-authorization.md))

## Check yourself

??? question "A PATCH handler uses `exclude_none=True` instead of `exclude_unset=True`. What can the client no longer do?"
    Clear a field on purpose. `{"notes": null}` is dropped along with the fields that weren't sent, so nothing changes.

??? question "PATCH with `{}`: error or success?"
    Either is defensible. Returning 200 with the unchanged record is simplest and harmless. Whatever you choose, document it.

## Related
[HTTP methods](../web/http-methods.md) · [Pydantic](../fastapi/pydantic.md) · [Response model](../fastapi/response-model.md) · [Status codes](../web/status-codes.md) · [Idempotency](../web/idempotency.md)

## Sources
- FastAPI, [Body – Updates](https://fastapi.tiangolo.com/tutorial/body-updates/) · [Response Status Code](https://fastapi.tiangolo.com/tutorial/response-status-code/)
- [RFC 9110 §9.3](https://www.rfc-editor.org/rfc/rfc9110.html) · [RFC 5789 (PATCH)](https://www.rfc-editor.org/rfc/rfc5789.html)
- TestDriven.io, [Developing and Testing an Asynchronous API with FastAPI and Pytest](https://testdriven.io/blog/fastapi-crud/)
