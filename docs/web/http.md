# HTTP (Hypertext Transfer Protocol)

!!! abstract "Definition"
    **HTTP** is the **request/response protocol of the web**: a client sends a message naming a method and a resource, and the server answers with a status code and, usually, content.

    - **Stateless:** each request must carry everything the server needs to understand it.
    - **A request** = method + target + headers + optional body. **A response** = status code + headers + optional body.
    - **HTTPS** is HTTP inside an encrypted TLS connection.

??? quote "Official wording"
    "The Hypertext Transfer Protocol (HTTP) is a family of stateless, application-level,
    request/response protocols that share a generic interface, extensible semantics, and self-descriptive messages to
    enable flexible interaction with network-based hypertext information systems." ([RFC 9110 §1](https://www.rfc-editor.org/rfc/rfc9110.html))

Unpacking the definition:

| Term | Meaning |
|------|---------|
| **request/response** | the [client](client-server-localhost.md) sends one request and the server sends back one (final) response |
| **stateless** | each request is understood on its own; the server is not required to remember earlier requests. Sessions and logins are built *on top* (cookies, [tokens](../design/authentication-authorization.md)). |
| **application-level** | it runs on top of transport protocols (TCP for HTTP/1.1 and HTTP/2, QUIC for HTTP/3) |
| **generic interface** | the same small set of [methods](http-methods.md) works on any resource |
| **self-descriptive messages** | each message carries the metadata needed to interpret it ([headers](headers.md) such as `Content-Type`) |

## What happens when you open a URL

One line in the browser sets off several separate steps. Knowing the order tells you where to look when something fails.

```mermaid
sequenceDiagram
  participant C as Client
  participant D as DNS
  participant S as Server
  C->>D: 1. what is the IP of api.example.com?
  D-->>C: 203.0.113.10
  C->>S: 2. TCP handshake (SYN)
  S-->>C: SYN-ACK
  C->>S: ACK
  C->>S: 3. TLS handshake (HTTPS only)
  S-->>C: certificate, keys agreed
  C->>S: 4. GET /concerts/42
  Note over S: route, validate, run code
  S-->>C: 5. 200 OK + JSON
  Note over C,S: 6. connection kept open for the next request
```

Steps 1 to 3 cost several network round trips before any useful work happens. That's why clients **reuse connections** (*keep-alive*). In
Python, using one `httpx.Client()` or `requests.Session()` for many calls is noticeably faster than calling `httpx.get()` each time.

## Stateless, and how logins still work

Stateless means the server treats every request as if it had never met you. So how does a site remember that you're logged in? **You remind it every time.**

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: POST /login (email, password)
  S-->>C: 200 + Set-Cookie: session=abc123
  C->>S: GET /my-tickets + Cookie: session=abc123
  Note over S: looks up abc123, finds Asha
  S-->>C: 200 Asha's tickets
  C->>S: GET /my-tickets (no cookie)
  S-->>C: 401 who are you?
```

This looks like extra work, but it's what makes scaling simple. Because no server holds private knowledge about you, a load balancer
can send each request to *any* server, and one can crash or be replaced without anyone losing their place. The rule for your own APIs:
**don't keep user state in a Python variable.** Put it in a database or cache that all your servers share.

## Versions

| Version | Year | Runs over | Spec | What it added |
|---------|------|-----------|------|---------------|
| HTTP/0.9 | 1991 | TCP | — | only `GET`, only HTML, no headers |
| HTTP/1.0 | 1996 | TCP | RFC 1945 | headers, status codes, `POST` |
| HTTP/1.1 | 1997 | TCP | RFC 9112 | reused connections, `Host`; text-based and still very common for APIs |
| HTTP/2 | 2015 | TCP | RFC 9113 | binary framing, many requests at once on one connection |
| HTTP/3 | 2022 | QUIC (UDP) | RFC 9114 | no stalling when one packet is lost; faster start |
| **Semantics** (all versions) | 2022 | | **RFC 9110** | methods, status codes and headers are defined here once |

**HTTPS** is HTTP sent over a TLS-encrypted connection (default port 443).

```mermaid
flowchart TB
  subgraph h1["HTTP/1.1"]
    direction LR
    a1[Request A] --> a2[Response A] --> a3[Request B] --> a4[Response B]
  end
  subgraph h2["HTTP/2 and HTTP/3: many at once on one connection"]
    direction LR
    b1[Request A] --> b3[Response A]
    b2[Request B] --> b4[Response B]
  end
  h1 ~~~ h2
```

On an HTTP/1.1 connection, a slow response holds up everything queued behind it, so browsers open several connections. HTTP/2 interleaves
requests on one TCP connection. HTTP/3 goes further: with TCP, one lost packet stalls *every* request on the connection, while QUIC stalls only the one it belonged to.
**Your API code doesn't change between versions.** The server or proxy in front of it handles the difference.

### What HTTPS protects, and what it doesn't

| HTTPS gives you | HTTPS does not |
|-----------------|----------------|
| **Privacy:** others on the network can't read the path, headers or body | hide *which host* you connect to (usually still visible) |
| **Integrity:** nobody can change the message on the way | make the website itself honest |
| **Identity:** the certificate proves you reached that domain | protect data once it's stored or logged on the server |

## Resources

> "The target of an HTTP request is called a 'resource'. HTTP does not limit the nature of a resource; it merely
> defines an interface that might be used to interact with resources. Most resources are identified by a Uniform
> Resource Identifier (URI)." ([RFC 9110 §3.1](https://www.rfc-editor.org/rfc/rfc9110.html))

A design goal of HTTP is to **separate resource identification (the URI) from request semantics (the method)**.
That is the basis of the REST rule "no verbs in the URL" (see [REST](rest.md)).

## Anatomy of a message

RFC 9110 §6 defines a message as: **control data** (method + target, or status code), a **header** table of
name/value [fields](headers.md), optional **content** (the body), and optional trailers.

**Request** (HTTP/1.1 wire format):

```http
POST /concerts?announce=true HTTP/1.1         ← control data: method, request-target, version
Host: 127.0.0.1:8000                          ← header fields
Content-Type: application/json
Content-Length: 75
                                              ← blank line ends the headers
{"artist": "Blue Lanterns", "starts_at": "2027-09-12T19:30", "price": 3500}   ← content (body)
```

**Response:**

```http
HTTP/1.1 201 Created                          ← control data: version, status code, reason phrase
content-type: application/json
content-length: 107

{"id": 42, "status": "draft", "artist": "Blue Lanterns", "starts_at": "2027-09-12T19:30:00", "price": 3500}
```

| Part | Where it lives | Pages |
|------|----------------|-------|
| Method | request line | [HTTP methods](http-methods.md) |
| Target: path + query | request line | [URL](url.md) · [Path params](../fastapi/path-parameters.md) · [Query params](../fastapi/query-parameters.md) |
| Headers | header section | [Headers](headers.md) · [Header params](../fastapi/header-parameters.md) |
| Body | content | [JSON](json.md) · [Request body](../fastapi/request-body.md) |
| Status code | response line | [Status codes](status-codes.md) |

You can see these raw messages yourself with `curl -v` ([curl](../tools/curl.md)).

### The companions of HTTP

| Term | Definition |
|------|------------|
| **TCP** | delivers bytes in order and resends lost ones |
| **TLS** | encrypts the connection and proves the server's identity |
| **Certificate** | a signed file that ties a domain name to a public key |
| **Cookie** | a small value the server sets and the browser sends back each time |
| **Cache** | a stored copy of a response, reused to save time |
| **Keep-alive** | using one connection for several requests |
| **Proxy** | a server acting for the *client* |
| **Reverse proxy** | a server standing in front of *your app* (nginx) |
| **Load balancer** | a reverse proxy that spreads requests over several servers |
| **CDN** | caches around the world that answer from nearby |

## What sits between client and server

In production, a request rarely goes straight to your program:

```mermaid
flowchart TD
  C[Client] --> CDN[CDN<br/>cached files]
  CDN --> LB[Load balancer<br/>picks a server, ends TLS]
  LB --> P[Reverse proxy<br/>size limits, timeouts]
  P --> A1[App worker 1]
  P --> A2[App worker 2]
  A1 --> DB[(Database)]
  A2 --> DB
```

Two consequences you'll run into:

- **The caller's IP looks wrong.** Your app sees the proxy's IP. The original is in the `X-Forwarded-For` header, which you should trust only when your own proxy set it, because a client can send a fake one.
- **Not every error is yours.** A `502` or `504` usually comes from a proxy that couldn't get an answer from your app, so your application log may show nothing.

## Check yourself

??? question "Your app stores logged-in users in a Python dictionary. It works with one worker and randomly logs people out with four. Why?"
    Each worker is a separate process with its own dictionary. A login handled by worker 1 is unknown to workers 2–4. Store sessions somewhere shared, such as Redis or a database, or use signed tokens.

??? question "Why is the second request to the same server usually faster?"
    DNS is cached, and the TCP and TLS handshakes are already done because the connection was kept open.

??? question "Over plain HTTP in a café, what could someone on the same Wi-Fi see?"
    Everything: URL, headers (including tokens and cookies) and body. Over HTTPS they'd see roughly which site you visited and how much data moved.

## Related
[URL](url.md) · [HTTP methods](http-methods.md) · [Status codes](status-codes.md) · [Headers](headers.md) · [REST](rest.md)

## Sources
- [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) (2022), §1, §3.1, §6
- MDN, [An overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview) · [HTTP messages](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Messages) · [HTTP sessions](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Session)
