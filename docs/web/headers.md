# HTTP Headers (Fields)

!!! abstract "Definition"
    An **HTTP header** is a **`Name: value` pair that describes a message or tells the receiver how to handle it**: format, credentials, caching, tracing.

    - Headers are **metadata**; the data itself goes in the body.
    - Names ignore upper and lower case.

??? quote "Official wording"
    "HTTP uses 'fields' to provide data in the form of extensible name/value pairs with a registered key
    namespace. Fields are sent and received within the header and trailer sections of messages." ([RFC 9110 §5](https://www.rfc-editor.org/rfc/rfc9110.html))

Headers are **metadata about the message**: what format the body is in, who is calling, what they accept, how to
cache the result. They aren't part of the [URL](url.md) or the [body](json.md), so you don't see them in the
address bar. Use `curl -v` or the browser DevTools Network tab to see them.

!!! tip "In plain words"
    If the body is the letter, headers are what's written on the envelope: who it's from, what language it's in, how it should be handled. The postal system reads the envelope without opening the letter.

```mermaid
sequenceDiagram
  participant C as Client
  participant P as Proxy
  participant A as Your API
  C->>P: Accept, Authorization, Content-Type
  P->>A: the same + X-Forwarded-For, X-Request-ID
  Note over A: reads the envelope, then the body
  A-->>P: Content-Type, Cache-Control
  P-->>C: passed on
```

Because headers are separate from the body, proxies can route, cache or reject a request without understanding your JSON.

## Rules

- **Names are case-insensitive** (§5.1): `Content-Type`, `content-type` and `CONTENT-TYPE` are the same header.
  HTTP/2 and HTTP/3 send all names in lowercase.
- Format: `Name: value`, one per line in HTTP/1.1.
- A header can appear more than once (e.g. `Set-Cookie`).
- Custom headers used to be prefixed with `X-` (`X-Request-ID`). [RFC 6648](https://www.rfc-editor.org/rfc/rfc6648) (2012)
  deprecated the convention for new standard headers, but `X-` names are still common for app-specific headers.

## Headers you'll meet constantly

| Header | Direction | Purpose | Example |
|--------|-----------|---------|---------|
| `Host` | request | which host the request is for (required in HTTP/1.1) | `Host: 127.0.0.1:8000` |
| **`Content-Type`** | both | media type of the body ([§8.3](https://www.rfc-editor.org/rfc/rfc9110.html)) | `application/json` |
| `Content-Length` | both | body size in bytes | `66` |
| `Accept` | request | the formats the client wants back | `application/json` |
| **`Authorization`** | request | credentials ([Authn vs authz](../design/authentication-authorization.md)) | `Bearer eyJhbGciOi…` |
| `WWW-Authenticate` | response | required with 401: how to authenticate | `Bearer` |
| `Location` | response | URL of a newly created resource (201) or a redirect | `/purchases/8812` |
| `Retry-After` | response | when to retry (with 429 or 503) | `60` |
| `Cache-Control` | both | caching rules | `no-store` |
| `User-Agent` | request | client software | `curl/8.7.1` |
| `Idempotency-Key` | request | de-duplicate retried POSTs ([Idempotency](idempotency.md)) | a UUID |

### More headers, by purpose

| Purpose | Request | Response |
|---------|---------|----------|
| **Format** | `Accept`, `Accept-Language`, `Accept-Encoding`, `Content-Type` | `Content-Type`, `Content-Language`, `Content-Encoding` (`gzip`, `br`) |
| **Login** | `Authorization`, `Cookie`, `Proxy-Authorization` | `WWW-Authenticate`, `Set-Cookie` |
| **Caching** | `If-None-Match`, `If-Modified-Since` | `Cache-Control`, `ETag`, `Last-Modified`, `Expires`, `Age`, `Vary` |
| **Safe updates** | `If-Match`, `If-Unmodified-Since` | `ETag` |
| **Partial files** | `Range: bytes=0-999` | `Content-Range`, `Accept-Ranges` |
| **Download** | | `Content-Disposition: attachment; filename="report.pdf"` |
| **CORS** | `Origin`, `Access-Control-Request-Method` | `Access-Control-Allow-Origin`, `-Methods`, `-Headers`, `-Credentials`, `-Max-Age` |
| **Proxies** | `X-Forwarded-For`, `X-Forwarded-Proto`, `Forwarded` | `Via` |
| **Tracing** | `X-Request-ID`, `traceparent` | `X-Request-ID`, `Server-Timing` |
| **Origin of the click** | `Referer`, `User-Agent` | |
| **Other** | `Host`, `Connection` | `Location`, `Allow` (with 405), `Retry-After`, `Link`, `Date` |

### Security headers every website should send

| Header | Protects against |
|--------|------------------|
| `Strict-Transport-Security: max-age=31536000` | being downgraded to unencrypted HTTP |
| `Content-Security-Policy: default-src 'self'` | injected scripts (XSS) |
| `X-Content-Type-Options: nosniff` | the browser guessing a file's type wrongly |
| `Content-Security-Policy: frame-ancestors 'none'` (older: `X-Frame-Options: DENY`) | your page being hidden inside another site (clickjacking) |
| `Referrer-Policy: strict-origin-when-cross-origin` | leaking full URLs to other sites |
| `Permissions-Policy: camera=()` | unwanted use of camera, microphone or location |

### Cookie settings

```http
Set-Cookie: session=8f3a…; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=3600
```

| Setting | Effect |
|---------|--------|
| `HttpOnly` | JavaScript can't read it, so an injected script can't steal it |
| `Secure` | sent only over HTTPS |
| `SameSite=Strict` / `Lax` / `None` | never sent from other sites / only when following a link / always (needs `Secure`) |
| `Max-Age`, `Expires` | when it's deleted; without them, when the browser closes |
| `Path`, `Domain` | which URLs receive it |

### Content-Type

> "The 'Content-Type' header field indicates the media type of the associated representation … The indicated media
> type defines both the data format and how that data is intended to be processed by a recipient." (RFC 9110 §8.3)

A server decides how to parse the body from this header. When you send JSON with curl, add
`-H "Content-Type: application/json"`, or use curl's `--json` shortcut, which sets it for you. See [curl](../tools/curl.md).

| Content type | Used for |
|--------------|----------|
| `application/json` | API data |
| `application/problem+json` | API errors in the RFC 9457 format |
| `application/x-www-form-urlencoded` | simple HTML forms |
| `multipart/form-data` | forms with file uploads |
| `text/html`, `text/css`, `text/javascript` | web pages |
| `text/plain`, `text/csv` | plain text, tables |
| `text/event-stream` | server-sent events |
| `image/png`, `image/jpeg`, `application/pdf` | files |
| `application/octet-stream` | any bytes, type unknown |

### Content negotiation: `Accept` and `Content-Type`

These two are often confused. **`Content-Type` describes what I'm sending. `Accept` describes what I want back.**

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: Content-Type: application/json, Accept: text/csv
  Note over S: parse the body as JSON,<br/>try to answer in CSV
  alt CSV is supported
    S-->>C: 200, Content-Type: text/csv
  else not supported
    S-->>C: 406 Not Acceptable (or JSON anyway)
  end
```

Many APIs only speak JSON and ignore `Accept`. Sending the wrong `Content-Type` matters more: the server may reject your body even though the JSON inside is perfect.

### Caching headers

| Header value | Meaning |
|--------------|---------|
| `Cache-Control: no-store` | never keep a copy (personal or sensitive data) |
| `Cache-Control: no-cache` | you may keep it, but **check with me before each use** |
| `Cache-Control: public, max-age=3600` | anyone, including a CDN, may reuse it for an hour |
| `ETag: "v7"` | a version label for this content |

`no-cache` doesn't mean "don't cache"; that's `no-store`. An `ETag` makes the check cheap:

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: GET /venues/12/seat-map
  S-->>C: 200 + ETag "v7" + 40 KB body
  C->>S: GET /venues/12/seat-map + If-None-Match "v7"
  S-->>C: 304 Not Modified, no body
  Note over C: reuse the saved seat map
```

### CORS: why the browser blocks a call that works in curl

A web page from `https://app.example.com` may not read responses from `https://api.example.com` unless the **API** allows it, using headers.
This protects users: without it, any site you visit could quietly read data from other sites where you're logged in.

```mermaid
sequenceDiagram
  participant B as Browser (page from app.example.com)
  participant A as api.example.com
  B->>A: OPTIONS /purchases (preflight)<br/>Origin: https://app.example.com
  A-->>B: Access-Control-Allow-Origin: https://app.example.com<br/>Access-Control-Allow-Methods: POST
  Note over B: allowed, so send the real request
  B->>A: POST /purchases
  A-->>B: 201 + Access-Control-Allow-Origin
```

Only **browsers** enforce this, so curl and backend code are unaffected. In FastAPI:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.example.com"],   # name your sites; avoid "*" for private APIs
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
```

CORS isn't a login system. It controls which *web pages* may read your API, not which *people*.

## Headers vs query vs body: what goes where?

| Put it in… | When it is… |
|------------|-------------|
| **headers** | about the *request itself*: credentials, formats, tracing IDs, idempotency keys |
| **query** | about *which data*: filters, paging, sorting ([Query parameters](../fastapi/query-parameters.md)) |
| **body** | the *data itself*: what to create or update ([Request body](../fastapi/request-body.md)) |

Secrets belong in headers, not in the query. URLs end up in logs, browser history and `Referer` headers.

## In FastAPI
Read headers with `Header()`. FastAPI maps `x_device_id` to the `x-device-id` header, converting underscores to hyphens.
See [Header parameters](../fastapi/header-parameters.md).

## Check yourself

??? question "Your fetch call fails in the browser with a CORS error, but the same request works in curl. What do you change?"
    The API's settings, not the frontend: allow your page's origin. curl works because CORS is enforced only by browsers.

??? question "You send `{\"a\": 1}` with `Content-Type: text/plain`. What might happen?"
    A strict server refuses to treat it as JSON and returns 415 or 422. The body is right, but the label is wrong.

??? question "Why attach an `X-Request-ID` to every request?"
    One request can pass through a proxy, an API and several services. If they all log the same ID, you can find every line about that one request with a single search.

## Related
[HTTP](http.md) · [Header parameters](../fastapi/header-parameters.md) · [Authentication vs authorization](../design/authentication-authorization.md) · [JSON](json.md)

## Sources
- [RFC 9110 §5 (Fields), §8.3 (Content-Type), §11 (Authentication)](https://www.rfc-editor.org/rfc/rfc9110.html)
- [RFC 6648: Deprecating the "X-" Prefix](https://www.rfc-editor.org/rfc/rfc6648)
- MDN, [HTTP headers](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers) · [Content-Type](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Type) · [Authorization](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Authorization)
