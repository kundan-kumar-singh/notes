# Pagination

!!! abstract "Definition"
    **Pagination** is returning a large collection in **bounded pages**, one per request, together with what the client needs to fetch the next page.

    - **Offset:** "skip 40, give me 10". Simple, but slow on deep pages and unstable while data changes.
    - **Cursor (keyset):** "give me 10 *after this item*". Fast and stable, but can't jump to page N.
    - **Always:** a maximum page size and a unique, fixed sort order.

??? quote "Official wording"
    Pagination is returning a large result set **in pages**, one bounded chunk per request, with enough
    information for the client to fetch the next chunk.

Why: returning 1,000,000 rows in one response is slow for the database, the network and the client, and an unbounded
list endpoint is an easy denial-of-service vector. **Every list endpoint should have a maximum page size.**

!!! tip "In plain words"
    Offset paging is "start from the 41st book on the shelf": you count 40 books each time, and lose your place if someone adds one at the front. Cursor paging is leaving a bookmark.

## All the styles at a glance

| Style | Request | SQL behind it | Used for |
|-------|---------|---------------|----------|
| **Offset / limit** | `?offset=40&limit=10` | `LIMIT 10 OFFSET 40` | small or internal lists |
| **Page number** | `?page=5&size=10` | the same: offset = (5 − 1) × 10 | "page 5 of 12" screens |
| **Keyset** (seek) | `?after_id=1050&limit=10` | `WHERE id > 1050 LIMIT 10` | large tables |
| **Cursor** | `?cursor=MTA1MA&limit=10` | usually keyset, with the position hidden | public APIs, feeds |
| **Time-based** | `?since=2026-01-31T09:30:00Z` | `WHERE updated_at > …` | syncing changes |
| **Page token** | `?pageToken=…` | whatever the provider chooses | Google and AWS APIs |

## Strategy 1: offset / limit

```
GET /concerts?offset=20&limit=10         → rows 20..29
```

- **`limit`** = **how many** items to return (a count, *not* an end index)
- **`offset`** = **how many items to skip** (the start position)
- slice: `items[offset : offset + limit]` · SQL: `SELECT … ORDER BY id LIMIT 10 OFFSET 20`

| Page | offset | limit | slice |
|------|--------|-------|-------|
| 1 | 0 | 10 | `[0:10]` |
| 2 | 10 | 10 | `[10:20]` |
| n | (n−1)·10 | 10 | |

A variant is **page / size** (`?page=3&size=10`, where offset = (page−1)·size).

**Pros:** simple; can jump to any page; easy to show "page 3 of 12".
**Cons:**

- **Slow for deep pages.** The database still reads and discards `offset` rows ([Use The Index, Luke: "No Offset"](https://use-the-index-luke.com/no-offset)).
- **Unstable under writes.** If a row is inserted or deleted while the user pages, items get skipped or repeated.
- Always use a deterministic `ORDER BY`, otherwise pages can overlap.

**How an item gets skipped.** The list is ordered by newest first, with three items per page:

```mermaid
sequenceDiagram
  participant C as Client
  participant D as Database
  Note over D: F E D C B A
  C->>D: offset=0, limit=3
  D-->>C: F E D
  Note over D: G is added at the front: G F E D C B A
  C->>D: offset=3, limit=3
  D-->>C: D C B
  Note over C: D appears twice
```

If an item from page 1 is deleted instead, everything moves up and one item is never shown. For an export or a sync job, that means missing data and no error.

## Strategy 2: cursor / keyset

The client sends a pointer to the last item it saw. The server continues *after* it:

```
GET /purchases?limit=10                         → items …, last id = 1050, next_cursor = "1050"
GET /purchases?limit=10&after=1050              → WHERE id > 1050 ORDER BY id LIMIT 10
```

Stripe's API is a well-known example: "cursor-based pagination through the `starting_after` and `ending_before` parameters.
Both parameters accept an existing object ID value" ([Stripe: Pagination](https://docs.stripe.com/api/pagination)).

**Pros:** fast at any depth (uses the index); stable under inserts. **Cons:** no jumping to page N; the cursor must
be built on a unique, ordered key (often opaque/base64-encoded).

| | Offset | Cursor |
|-|--------|--------|
| jump to page N | ✔ | ✘ |
| performance on deep pages | degrades | constant |
| consistency under writes | can skip/duplicate | stable |
| best for | admin tables, small data | feeds, infinite scroll, big tables, public APIs |

```mermaid
flowchart LR
  subgraph O["OFFSET 100000 LIMIT 10"]
    o1["read 100,000 rows"] --> o2["throw them away"] --> o3["return 10"]
  end
  subgraph K["WHERE id > 1050 LIMIT 10"]
    k1["jump there using the index"] --> k2["return 10"]
  end
```

### Cursors when the sort isn't by ID

Sorting by `created_at` alone fails when two rows have the same time: one may be skipped. Add the ID to break ties, and compare the **pair**:

```sql
SELECT id, concert_id, created_at
FROM   purchases
WHERE  (created_at, id) < ('2026-01-31 09:30:00', 1050)
ORDER  BY created_at DESC, id DESC
LIMIT  11;                              -- one more than the page size

CREATE INDEX ON purchases (created_at DESC, id DESC);
```

**The extra row trick:** ask for 11 to show 10. If 11 come back, there's another page. You learn `has_more` without an expensive `COUNT(*)`.

## Response envelope

```json
{
  "items": [ ... ],
  "total": 1234,              // optional; COUNT(*) can be expensive
  "offset": 20, "limit": 10,  // or "next_cursor": "MTA1MA=="
  "has_more": true
}
```

Alternatively, put navigation in a [`Link` header](https://www.rfc-editor.org/rfc/rfc8288.html) (`rel="next"`), as GitHub's API does.

A cursor should look meaningless to the client, so you're free to change what's inside:

```python
import base64, json

def encode_cursor(created_at: str, id: int) -> str:
    return base64.urlsafe_b64encode(json.dumps([created_at, id]).encode()).decode()

def decode_cursor(cursor: str) -> tuple[str, int]:
    try:
        created_at, id = json.loads(base64.urlsafe_b64decode(cursor))
        return str(created_at), int(id)
    except (ValueError, TypeError):
        raise HTTPException(422, "Invalid cursor") from None
```

Encoding isn't protection. The client can decode and change it, so keep applying your permission filters on every page.

**`Link` header values** ([RFC 8288](https://www.rfc-editor.org/rfc/rfc8288.html)): `rel="next"`, `rel="prev"`, `rel="first"` and `rel="last"`. No `next` means you're on the last page.

**Status codes:** a page past the end is `200` with an empty list. A bad `limit` or cursor is `422` (or `400`). An expired cursor is usually `400`, sometimes `410 Gone`.

## How UIs use it

"Next page" buttons and **infinite scroll** both just send **a new request** with the next offset or cursor. The backend
never loads everything at once. **Pagination belongs in the database query**, not in Python slicing after fetching all rows.

## In FastAPI: a reusable dependency

```python
def pagination(offset: Annotated[int, Query(ge=0)] = 0,
               limit:  Annotated[int, Query(gt=0, le=50)] = 10) -> dict[str, int]:
    return {"offset": offset, "limit": limit}

PageDep = Annotated[dict[str, int], Depends(pagination)]
```

See [Dependency injection → pagination](../fastapi/dependency-injection.md#2-a-dependency-with-its-own-parameters-pagination).
The `le=50` cap is the "maximum page size" rule. Third-party package: `fastapi-pagination`.

## Reading every page as a client

```python
def all_purchases(client):
    cursor = None
    while True:
        params = {"limit": 50} | ({"cursor": cursor} if cursor else {})
        page = client.get("/purchases", params=params).raise_for_status().json()
        yield from page["items"]
        cursor = page.get("next_cursor")
        if not cursor:
            return
```

Because it's a generator, it handles a million rows without holding them all in memory.

## Which one?

```mermaid
flowchart TD
  A{Do users need to<br/>jump to page 37?} -- yes --> B{More than about<br/>100,000 rows?}
  B -- no --> O[Offset]
  B -- yes --> F["Offset with a depth limit,<br/>plus good filters"]
  A -- no --> C[Cursor]
```

## Check yourself

??? question "Page 1 loads in 5 ms and page 5,000 takes 4 seconds. Why?"
    The database reads and discards every skipped row. With a cursor, both pages would cost about the same.

??? question "The client asks for `limit=1000`, and your maximum is 50. Error or silently use 50?"
    Both exist in real APIs. An error is clearer. If you reduce it silently, return the limit you actually used, or clients will think a short page is the last one.

## Related
[Query parameters](../fastapi/query-parameters.md) · [Dependency injection](../fastapi/dependency-injection.md) · [Slicing](../python/unpacking-comprehensions.md#3-slicing) · [Rate limiting](rate-limiting.md)

## Sources
- M. Winand, [Use The Index, Luke: "No Offset"](https://use-the-index-luke.com/no-offset)
- Stripe API, [Pagination](https://docs.stripe.com/api/pagination)
- [RFC 8288: Web Linking](https://www.rfc-editor.org/rfc/rfc8288.html)
