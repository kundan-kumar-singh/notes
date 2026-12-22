# HTTP Methods (Verbs)

!!! abstract "Definition"
    An **HTTP method** is the verb of a request: it says **what the client wants done** to the resource named by the URL.

    - **The five you'll use daily:** `GET` read · `POST` create or process · `PUT` replace · `PATCH` change part · `DELETE` remove.
    - **Safe** = only reads. **Idempotent** = repeating it has the same effect as doing it once.

??? quote "Official wording"
    "The request method token is the primary source of request semantics; it indicates the purpose for
    which the client has made this request and what is expected by the client as a successful result." ([RFC 9110 §9.1](https://www.rfc-editor.org/rfc/rfc9110.html))

The method says **what to do**; the [URL](url.md) says **to which resource**.

!!! tip "In plain words"
    The URL is the noun and the method is the verb. "Concert 42" is a thing; *read it*, *replace it*, *change one field* and *delete it* are what you can do to it.

## All the methods

| Method | RFC definition (abridged) | Typical API meaning | Request body | Typical success |
|--------|---------------------------|---------------------|--------------|-----------------|
| **GET** | "requests transfer of a current selected representation for the target resource" (§9.3.1) | read one item or a list | no (undefined semantics) | 200 |
| **POST** | "requests that the target resource process the representation enclosed in the request according to the resource's own specific semantics" (§9.3.3) | create a new item in a collection; trigger an action | yes | **201** + `Location` |
| **PUT** | "requests that the state of the target resource be created or replaced with the state defined by the representation enclosed" (§9.3.4) | replace the whole item | yes (complete) | 200 / 204, or 201 if created |
| **PATCH** | "requests that a set of changes described in the request entity be applied to the resource" ([RFC 5789 §2](https://www.rfc-editor.org/rfc/rfc5789.html)) | partial update | yes (only the changes) | 200 / 204 |
| **DELETE** | "requests that the origin server remove the association between the target resource and its current functionality" (§9.3.5) | delete the item | no | 204 (or 200) |
| HEAD | like GET but without the body | check existence / headers | no | 200 |
| OPTIONS | describe the communication options | CORS preflight | no | 204 / 200 |
| QUERY | like GET, but the question is in the body ([RFC 10008](https://www.rfc-editor.org/rfc/rfc10008.html)) | a search too big for a URL; new, so check support | yes | 200 |
| CONNECT | open a tunnel through a proxy | used for HTTPS through a proxy; not in APIs | no | 200 |
| TRACE | echo the request back, for diagnosis | usually switched off for security | no | 200 |

### Which method should I use?

```mermaid
flowchart TD
  A{Does it change<br/>anything?} -- no --> GET[GET]
  A -- yes --> B{Remove it?}
  B -- yes --> DEL[DELETE]
  B -- no --> C{Does it<br/>already exist?}
  C -- "no, server picks the ID" --> POST[POST to the collection]
  C -- "no, client picks the ID" --> PUT1[PUT to the item URL]
  C -- yes --> D{Sending the<br/>whole thing?}
  D -- yes --> PUT[PUT]
  D -- "no, some fields" --> PATCH[PATCH]
```

### PUT vs PATCH

> "In a PUT request, the enclosed entity is considered to be a modified version of the resource stored on the origin
> server, and the client is requesting that the stored version be replaced. With PATCH, however, the enclosed entity
> contains a set of instructions describing how a resource … should be modified." ([RFC 5789](https://www.rfc-editor.org/rfc/rfc5789.html))

With PUT, a field you leave out is reset. With PATCH, a field you leave out stays unchanged. Implementing PATCH
correctly in FastAPI needs `exclude_unset` (see [CRUD & partial updates](../design/crud-partial-updates.md)).

**Side by side.** The stored concert is `{"artist": "Blue Lanterns", "price": 3500, "support_act": "Paper Moon"}`, and the client sends only `{"price": 4000}`:

| Method | Stored afterwards |
|--------|-------------------|
| `PATCH` | `{"artist": "Blue Lanterns", "price": 4000, "support_act": "Paper Moon"}` |
| `PUT` | either `422`, because required fields are missing, or an item whose other fields are **reset** to their defaults |

That's the classic data-loss bug: a client sends a partial body with `PUT`, and the notes silently disappear.

## Two properties: safe and idempotent

> **Safe:** "Request methods are considered 'safe' if their defined semantics are essentially read-only; i.e., the
> client does not request, and does not expect, any state change on the origin server." (§9.2.1)

> **Idempotent:** "A request method is considered 'idempotent' if the intended effect on the server of multiple
> identical requests with that method is the same as the effect for a single such request." (§9.2.2)

| Method | Safe | Idempotent | Cacheable |
|--------|:----:|:----------:|:---------:|
| GET | ✔ | ✔ | ✔ |
| HEAD | ✔ | ✔ | ✔ |
| OPTIONS | ✔ | ✔ | ✘ |
| QUERY | ✔ | ✔ | ✔ |
| TRACE | ✔ | ✔ | ✘ |
| PUT | ✘ | ✔ | ✘ |
| DELETE | ✘ | ✔ | ✘ |
| POST | ✘ | ✘ | only with explicit freshness info |
| PATCH | ✘ | ✘ (can be designed to be) | ✘ |
| CONNECT | ✘ | ✘ | ✘ |

Why it matters: "Idempotent methods are distinguished because the request can be repeated automatically if a
communication failure occurs" (§9.2.2). Clients, proxies and retry libraries **may safely retry GET/PUT/DELETE but
not POST**. Making POST retry-safe is the subject of [Idempotency](idempotency.md).

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  Note over C,S: PUT: the retry is harmless
  C->>S: PUT /concerts/42 (price 4000)
  S--xC: response lost
  C->>S: PUT /concerts/42 (price 4000)
  S-->>C: 200, still one concert at 4000
  Note over C,S: POST: the retry buys twice
  C->>S: POST /purchases
  S--xC: response lost (8812 was created and paid)
  C->>S: POST /purchases
  S-->>C: 201, now 8812 and 8813 exist, both paid
```

**Safe is a promise you have to keep.** Nothing stops you writing a `GET` that deletes data. But browsers prefetch links, search engines
crawl them and chat apps open them for previews. A `GET /purchases/8812/refund` link will eventually be "clicked" by a robot.

## Method + URL = operation

| Operation | Request |
|-----------|---------|
| list | `GET /concerts` |
| read one | `GET /concerts/42` |
| create | `POST /concerts` |
| replace | `PUT /concerts/42` |
| partial update | `PATCH /concerts/42` |
| delete | `DELETE /concerts/42` |

These are the **CRUD** operations (Create, Read, Update, Delete) mapped onto HTTP. See [REST](rest.md) and [CRUD & partial updates](../design/crud-partial-updates.md).

**When the method itself is the problem:** `405 Method Not Allowed` means this resource doesn't support it, and the response must list the ones that work in an `Allow` header. `501 Not Implemented` means the server doesn't know the method at all.

### Actions that don't fit CRUD

What about *approve*, *cancel* or *send a reminder*? Two accepted approaches:

- **Change the state:** `PATCH /concerts/42` with `{"status": "on_sale"}`. Best when the action really is just a field changing.
- **Name the action:** `POST /concerts/42/cancel`. Best when it triggers other work, such as refunds and emails, or has its own inputs and permissions.

## In FastAPI
One decorator per method: `@app.get`, `@app.post`, `@app.put`, `@app.patch`, `@app.delete`.
See [FastAPI → path operations](../fastapi/fastapi.md#path-operations).

## Check yourself

??? question "`DELETE /concerts/42` returns 204, and the same call again returns 404. Is DELETE still idempotent?"
    Yes. Idempotent describes the effect on the server, and the concert is gone after one call or ten. The response is allowed to differ.

??? question "Why is `PATCH {\"stock\": 5}` idempotent but `PATCH {\"op\": \"increment\"}` not?"
    The first sets a final value, so repeating it changes nothing. The second depends on the current value, so every repeat moves it again.

??? question "A search needs a 20 KB filter. Is `POST /search` acceptable even though nothing is created?"
    Yes. POST means "process this according to the resource's own rules", which includes searching. You lose automatic caching and retries, so use it only when the filter won't fit in a URL. The newer `QUERY` method was made for exactly this and keeps both, but many frameworks and proxies don't support it yet.

## Related
[REST](rest.md) · [Idempotency](idempotency.md) · [Status codes](status-codes.md) · [CRUD & partial updates](../design/crud-partial-updates.md)

## Sources
- [RFC 9110 §9](https://www.rfc-editor.org/rfc/rfc9110.html) (methods, safe, idempotent)
- [RFC 5789: PATCH Method for HTTP](https://www.rfc-editor.org/rfc/rfc5789.html)
- MDN, [HTTP request methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods) · [Safe](https://developer.mozilla.org/en-US/docs/Glossary/Safe/HTTP) · [PATCH](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods/PATCH)
