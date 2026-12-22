# URL / URI

!!! abstract "Definition"
    A **URL** (Uniform Resource Locator) is the **address of a resource and how to reach it**: `scheme://host:port/path?query#fragment`.

    - **Path** says *which* resource. **Query** says *how to filter or shape* it. **Fragment** stays in the browser.
    - **Everything in it is text.** Special characters must be percent-encoded.

??? quote "Official wording"
    "The generic URI syntax consists of a hierarchical sequence of components referred to as the
    scheme, authority, path, query, and fragment." ([RFC 3986 §3](https://www.rfc-editor.org/rfc/rfc3986.html))

A **URI** (Uniform Resource Identifier) identifies a [resource](http.md#resources). A **URL** (Uniform Resource
Locator) is a URI that also tells you *how to reach it* (e.g. via `http`). For web APIs the two words are used interchangeably.

!!! tip "In plain words"
    A URL is a full set of directions: how to travel (scheme), which building and door (authority), which shelf inside (path), and what to pick from that shelf (query).

| Term | Definition | Example |
|------|------------|---------|
| **URI** | any identifier for a resource | both of the examples below |
| **URL** | a URI that also says *where and how* to get it | `https://example.com/book/1` |
| **URN** | a URI that only *names* it, permanently | `urn:isbn:9780141036144` |
| **Origin** | scheme + host + port; browsers use it for security rules | `https://example.com:443` |
| **Slug** | a readable part of a path | `/posts/how-dns-works` |
| **Absolute / relative** | complete, or relative to the current page | `https://…/a` / `../a` |

## Anatomy

```
  http://127.0.0.1:8000/venues/12/concerts?genre=jazz&limit=2#top
  \__/   \____________/\_________________/ \________________/ \_/
 scheme    authority          path               query     fragment
          (host:port)
```

| Component | RFC 3986 says | In an API |
|-----------|---------------|-----------|
| **scheme** | how to interpret the rest | `http` / `https` |
| **authority** | `host[:port]` | which [machine and program](client-server-localhost.md) |
| **path** | "data, usually organized in hierarchical form … terminated by the first question mark ("?") or number sign ("#")" (§3.3) | which resource → [path parameters](../fastapi/path-parameters.md) |
| **query** | "non-hierarchical data that, along with data in the path component, serves to identify a resource … indicated by the first question mark ("?") character" (§3.4) | filters, sorting, paging → [query parameters](../fastapi/query-parameters.md) |
| **fragment** | a secondary resource inside the result | **never sent to the server** (browser-only) |

```mermaid
flowchart LR
  U["http://127.0.0.1:8000/venues/12/concerts?genre=jazz#top"]
  U --> S["scheme http<br/>which protocol to speak"]
  U --> H["host and port<br/>where to connect"]
  U --> P["path<br/>which function runs"]
  U --> Q["query<br/>arguments for that function"]
  U --> F["fragment<br/>stays in the browser"]
  H --> N[Used by the network]
  S --> N
  P --> A[Used by your app]
  Q --> A
```

If the port is missing, the scheme decides it: 80 for `http`, 443 for `https`.

A URL can also contain `user:password@` before the host. Don't use it: the password ends up in logs, and browsers may block or hide it.

### The query string format

RFC 3986 only says the query is the text after `?`. The **`key=value&key2=value2`** convention comes from HTML
forms (`application/x-www-form-urlencoded`), and every web framework follows it. A key can repeat: `?tag=a&tag=b`.

## Percent-encoding

Characters with special meaning (`? & = # / space`) must be **percent-encoded** when used as data: a space becomes `%20`
(or `+` in query strings), `&` becomes `%26`. Frameworks decode these for you.

| Character | Encoded | Its special meaning |
|:---------:|:-------:|---------------------|
| space | `%20` (or `+` in a query) | not allowed at all |
| `/` | `%2F` | separates path segments |
| `?` | `%3F` | starts the query |
| `&` | `%26` | separates parameters |
| `=` | `%3D` | separates name and value |
| `#` | `%23` | starts the fragment |
| `+` | `%2B` | means a space in a query |
| `%` | `%25` | starts an encoded character |
| `@` / `:` | `%40` / `%3A` | user info / port |
| `é` | `%C3%A9` | not ASCII: each UTF-8 byte is encoded |

**Never need encoding:** letters, digits and `-` `.` `_` `~`.

### Why encoding matters: a bug you can't see

Suppose a user searches for `R&B nights`, and the code builds the URL by joining strings:

```text
/search?q=R&B nights&limit=5       what the code built
         q = "R"                   what the server reads
         "B nights" = ""           an extra, meaningless parameter
         limit = "5"
```

Nothing crashes. The search quietly looks for `R`. Let a library encode it for you:

```python
from urllib.parse import urlencode, quote

urlencode({"q": "R&B nights", "limit": 5})  # 'q=R%26B+nights&limit=5'
quote("reports/2026 Q1", safe="")           # 'reports%2F2026%20Q1'  (one path segment)

# HTTP clients do it for you:
# httpx.get(url, params={"q": "R&B nights", "limit": 5})
```

**Rule: never build a query string by joining text.** Besides bugs, it lets a user's input add parameters you didn't intend.

## Everything in a URL is text

A URL is a string. When `/concerts/42` arrives, `42` is the **string** `"42"`. Converting it to the
integer `42` is the framework's job ([Data validation](../fastapi/data-validation.md)) or yours.

## Path vs query: a design rule

| Use the **path** when… | Use the **query** when… |
|------------------------|-------------------------|
| you identify *one specific* resource or a fixed hierarchy | you *filter, sort, search or page* a collection |
| the value is required | the value is optional or has a default |
| `/concerts/42` | `/concerts?genre=jazz&limit=10` |

See [REST](rest.md#resource-naming-conventions) for naming conventions.

## Shell pitfall: `&` and `?`

In bash, zsh and Windows `cmd`, **`&` means "run in background / run another command"**, and `?` is a glob character.
**Always quote URLs that contain a query string**:
`curl "http://127.0.0.1:8000/concerts?genre=jazz&limit=2"`. See [curl](../tools/curl.md#quoting-across-shells).

### Decide with three questions

```mermaid
flowchart TD
  A{Does the value name<br/>one specific thing?} -- yes --> P["Path<br/>/concerts/42"]
  A -- no --> B{Is it secret, or about<br/>the caller?}
  B -- yes --> H["Header<br/>Authorization: ..."]
  B -- no --> C{Does it narrow, sort<br/>or page a list?}
  C -- yes --> Q["Query<br/>?genre=jazz"]
  C -- "no, it is new data" --> D["Body<br/>JSON"]
```

## Common mistakes

- **Secrets in the URL.** URLs are saved in browser history, server logs and analytics. Put tokens in a [header](headers.md).
- **Trailing slashes.** `/concerts` and `/concerts/` are different URLs. Frameworks often redirect one to the other, which adds a round trip and confuses some clients.
- **Assuming case doesn't matter.** Scheme and host ignore case; the path usually doesn't. `/Concerts` may be a 404.
- **Very long query strings.** Many servers and proxies cap URLs at around 8 KB. For large filters, send a body with `POST /concerts/search`.

## Check yourself

??? question "In `https://api.example.com/v1/items?page=2#reviews`, what does the server receive?"
    The path `/v1/items` and the query `page=2`, sent to `api.example.com` on port 443. It never sees `#reviews`.

??? question "A user's name is `a&admin=true`. How could that cause harm in a badly built URL?"
    Joined in unencoded, `?name=a&admin=true` becomes two parameters. If the server honours `admin`, the user has just granted it to themselves. Encoding keeps it as one value: `name=a%26admin%3Dtrue`.

## Related
[HTTP](http.md) · [Path parameters](../fastapi/path-parameters.md) · [Query parameters](../fastapi/query-parameters.md) · [REST](rest.md) · [curl](../tools/curl.md)

## Sources
- [RFC 3986: URI Generic Syntax](https://www.rfc-editor.org/rfc/rfc3986.html), §3, §3.3, §3.4, §2.1 (percent-encoding)
- MDN, [What is a URL?](https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/What_is_a_URL)
