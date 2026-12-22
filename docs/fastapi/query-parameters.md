# Query Parameters

!!! abstract "Definition"
    A **query parameter** is a **`name=value` pair after the `?` in a URL**, used to filter, sort, search or page a collection.

    - Any simple-typed function parameter that isn't in the path is a query parameter.
    - **No default = required.** With a default, it's optional.

??? quote "Official wording"
    "When you declare other function parameters that are not part of the path parameters, they are
    automatically interpreted as 'query' parameters. The query is the set of key-value pairs that go after the `?` in a
    URL, separated by `&` characters." ([FastAPI: Query Parameters](https://fastapi.tiangolo.com/tutorial/query-params/))

Use them to **filter, sort, search and paginate** a collection ([URL → path vs query](../web/url.md#path-vs-query-a-design-rule)).

```
GET /concerts?genre=jazz&limit=2
              └────────┬───────┘
          genre="jazz", limit="2" → converted to int 2
```

```mermaid
flowchart TD
  Q["?genre=jazz&limit=2"] --> P["split at & and ="]
  P --> S["genre = 'jazz'"] --> S1["str: min_length 3 ✔"] --> F
  P --> L["limit = '2'"] --> L1["int 2, le 50 ✔"] --> F["list_concerts(<br/>genre='jazz', limit=2)"]
```

## Required, optional and defaults

Whether a query parameter is **required** depends only on the **default value**:

| Declaration | Required? | Value when omitted |
|-------------|-----------|--------------------|
| `genre: str` | **yes** (422 if missing) | — |
| `limit: int = 10` | no | `10` |
| `genre: str \| None = None` | no | `None`, so your code must handle it |

> "When you declare a default value for non-path parameters … then it is not required. If you don't want to add a
> specific value but just make it optional, set the default as `None`. But when you want to make a query parameter
> required, you can just not declare any default value." ([FastAPI docs](https://fastapi.tiangolo.com/tutorial/query-params/))

`str | None` is the **type** (None is allowed). `= None` is the **default** (not required). They are independent
ideas. See [Type hints → Optional ≠ default](../python/type-hints.md#optional--has-a-default).

What the client sends decides what you get, and three cases look alike but aren't:

| Request | `genre: str \| None = None` | `limit: int = 10` |
|---------|------------------------------|-------------------|
| `/concerts` | `None` | `10` |
| `/concerts?genre=jazz&limit=5` | `"jazz"` | `5` |
| `/concerts?genre=&limit=` | `""`, empty text and **not** `None` | 422: an empty string isn't a number |
| `/concerts?gerne=jazz` | `None`: the typo is silently ignored | `10` |

The last row is a real nuisance: the client thinks it filtered, and it got everything. The next sections show how to reject unknown names.

## Validation with `Query`

```python
from typing import Annotated
from fastapi import Query

@app.get("/concerts")
def list_concerts(
    genre: Annotated[str | None, Query(min_length=3, max_length=20)] = None,
    limit: Annotated[int, Query(gt=0, le=50)] = 10,
):
    results = list(concerts.values())
    if genre is not None:
        results = [c for c in results if c["genre"] == genre.lower()]
    return {"count": len(results), "items": results[:limit]}
```

| For | Arguments |
|-----|-----------|
| strings | `min_length`, `max_length`, `pattern` (regex) |
| numbers | `gt`, `ge`, `lt`, `le` |
| docs | `title`, `description`, `examples`, `deprecated=True` |
| naming | `alias="item-query"` when the URL key isn't a valid Python name |

| More `Query()` options | Effect |
|------------------------|--------|
| `default_factory=…` | compute the default for each request |
| `multiple_of=5` | the number must be a multiple |
| `strict=True` | no conversion; rarely useful, because URLs are text |
| `include_in_schema=False` | works, but is hidden from `/docs` |
| `openapi_examples={…}` | named examples in `/docs` |

## Type conversion details

- `int`, `float`: parsed from the string.
- `bool`: `1, true, True, on, yes` → `True`; `0, false, off, no` → `False`.
- **Lists** (a key repeated, as in `?tag=a&tag=b`) need an explicit `Query`:

```python
def search(tag: Annotated[list[str] | None, Query()] = None): ...
# /items?tag=a&tag=b  → tag == ["a", "b"]
```

## Grouping parameters into a model

Once a list endpoint has several filters, collect them in one Pydantic model (FastAPI 0.115+):

```python
from typing import Annotated, Literal
from fastapi import Query
from pydantic import BaseModel, Field

class ConcertFilters(BaseModel):
    model_config = {"extra": "forbid"}              # a typo such as ?gerne= is now a 422
    genre: Literal["rock", "jazz", "classical"] | None = None
    city: str | None = None
    max_price: int | None = Field(None, ge=0)
    sort: Literal["starts_at", "price", "-price"] = "starts_at"
    limit: int = Field(10, gt=0, le=50)
    offset: int = Field(0, ge=0)

@app.get("/concerts")
def list_concerts(filters: Annotated[ConcertFilters, Query()]):
    ...
```

The function signature stays short, and the same model can be reused elsewhere.

## Path + query together

```python
@app.get("/venues/{venue_id}/concerts")
def list_at_venue(venue_id: int, genre: str | None = None): ...
# GET /venues/12/concerts?genre=jazz
```

`venue_id` is in the path template, so it's a path parameter. `genre` isn't, so it's a query parameter.

## Common uses

| Purpose | Convention | Page |
|---------|------------|------|
| filtering | `?genre=jazz&max_price=4000` | — |
| pagination | `?offset=20&limit=10` or `?cursor=…` | [Pagination](../design/pagination.md) |
| sorting | `?sort=-price` | — |
| search | `?q=lanterns` | — |

When the same query parameters repeat across many endpoints, move them into a
[dependency](dependency-injection.md#2-a-dependency-with-its-own-parameters-pagination).

### Always put a ceiling on `limit`

Without `le=…`, someone can send `?limit=100000000`. Your database reads everything, memory fills up and every user suffers. An upper bound is one of the cheapest protections you can add.

### Sort only by names you allow

Column names can't be passed as normal SQL parameters, so `f"ORDER BY {sort}"` with raw user input is an SQL injection hole. Use an allow-list:

```python
SORTS = {"starts_at": "starts_at ASC", "price": "price ASC", "-price": "price DESC"}
order_by = SORTS[filters.sort]        # Literal has already rejected anything else
```

## Calling from a shell

Quote the URL, because `&` is special in every shell: `curl "http://127.0.0.1:8000/concerts?genre=jazz&limit=2"`.
See [curl → quoting](../tools/curl.md#quoting-across-shells).

## Check yourself

??? question "`def search(tags: list[str] = [])` doesn't read `?tags=a&tags=b`. Why?"
    A plain list is treated as a request **body**. Mark it: `tags: Annotated[list[str], Query()] = []`.

??? question "What does `?active=yes` become for `active: bool`? And `?active=maybe`?"
    `True`, and a 422 error. FastAPI accepts a fixed list of words for booleans.

??? question "Is `q: str | None` (with no default) optional?"
    No. It's required because there's no default. `| None` describes the type, not whether the client may leave it out.

## Related
[Path parameters](path-parameters.md) · [URL](../web/url.md) · [Pagination](../design/pagination.md) · [Data validation](data-validation.md) · [Dependency injection](dependency-injection.md)

## Sources
- FastAPI, [Query Parameters](https://fastapi.tiangolo.com/tutorial/query-params/) · [Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/)
- [RFC 3986 §3.4 (query)](https://www.rfc-editor.org/rfc/rfc3986.html)
