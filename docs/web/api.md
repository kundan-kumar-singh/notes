# API (Application Programming Interface)

!!! abstract "Definition"
    An **API** (Application Programming Interface) is a **contract that lets one program use another**: which requests are allowed, what must be sent, and what comes back.

    - A **web API** is one you call over HTTP: a method + a URL + headers + an optional body → a status code + headers + a body.
    - **It hides the inside.** The provider can change its code or database as long as the contract stays the same.

??? quote "Official wording"
    "An API (Application Programming Interface) is a set of features and rules that exist inside a
    software program (the application) enabling interaction with it through software, as opposed to a human user
    interface. The API can be seen as a simple contract (the interface) between the application offering it and other
    items, such as third-party software or hardware." ([MDN Glossary: API](https://developer.mozilla.org/en-US/docs/Glossary/API))

!!! tip "In plain words"
    A restaurant menu is an API. It lists what you can order and what you'll get. You never walk into the kitchen, and
    the kitchen can change its ovens, staff or recipes without telling you, as long as the menu stays true.

```mermaid
flowchart LR
  subgraph Consumers
    W[Web page]
    M[Mobile app]
    P[Partner's backend]
  end
  subgraph Provider
    API{{"API: the contract"}}
    L[Business logic]
    DB[(Database)]
  end
  W --> API
  M --> API
  P --> API
  API --> L --> DB
```

Three very different consumers share one contract. None of them knows, or needs to know, that a database exists.

## The idea

An API is a **contract between two programs**. One program (the *provider*) promises: *"If you ask me in this exact
form, I will answer in this exact form."* The other program (the *consumer*) doesn't need to know how the provider
works inside. It only needs to know the contract.

| Interface | Used by | Example |
|-----------|---------|---------|
| User interface (UI) | humans | a web page with buttons |
| **API** | programs | `GET /concerts/42` → JSON |

### Why the contract matters more than the code

Hiding the inside behind a contract gives you three practical benefits:

- **Freedom to change.** You can swap MySQL for PostgreSQL, or rewrite the service in Go, and no consumer notices.
- **Parallel work.** Once the contract is agreed, the frontend team can build against a fake version while the backend is still being written.
- **Control.** Everyone goes through one door, so checks such as login, limits and logging live in one place. Nobody touches the database directly.

The cost is that the contract becomes a **promise**. Once other people depend on it, some changes will break them:

| Change to the API | Breaks existing consumers? | Why |
|-------------------|:--------------------------:|-----|
| Add an optional request field | No | old requests are still valid |
| Add a field to the response | Usually no | well-written clients ignore fields they don't know |
| Add a **required** request field | **Yes** | old requests now fail validation |
| Rename or remove a response field | **Yes** | clients reading the old name get nothing |
| Change a type (`"id": 7` → `"id": "7"`) | **Yes** | typed clients fail to parse it |
| Change a status code (200 → 202) | Often | clients may check for the exact code |

When you must make a breaking change, publish it as a new version (`/v2/…`), keep the old one running, and announce when it will be switched off.

## Kinds of API

| Kind | What the contract is made of | Example |
|------|------------------------------|---------|
| **Library / language API** | functions, classes and types you call in-process | Python's `json.loads()` |
| **Operating-system API** | system calls | `open()`, `read()` on Linux |
| **Web API** | messages sent over a network, almost always [HTTP](http.md) | `https://api.github.com/users/octocat` |

When people say "build an API" in backend work, they mean a **web API**: a program running on a [server](client-server-localhost.md)
that accepts [HTTP requests](http.md) at [URLs](url.md) and returns data, usually [JSON](json.md).

## Web API styles

| Style | Core idea | Data format | Best for |
|-------|-----------|-------------|----------|
| **REST** | resources at URLs, used through standard HTTP methods | usually JSON | public and general-purpose APIs ([REST](rest.md)) |
| **GraphQL** | one endpoint; the client asks for exactly the fields it wants | JSON | many screens needing different data |
| **gRPC** | call remote functions defined in a `.proto` file, over HTTP/2 | Protocol Buffers (binary) | fast service-to-service calls |
| **SOAP** | formal XML messages with a WSDL contract | XML | banks, insurers, older enterprise systems |
| **JSON-RPC** | call a named method: `{"method": "add", "params": [1, 2]}` | JSON | simple tools; the Model Context Protocol uses it |
| **WebSocket** | one open connection, both sides send at any time | anything | chat, games, live collaboration |
| **Server-Sent Events (SSE)** | the server streams text events over one response | text | live updates, LLM answers appearing word by word |
| **Webhook** | the provider calls *your* URL when something happens | usually JSON | payment and delivery notifications |

### Who may use it?

| Audience | Meaning | Example |
|----------|---------|---------|
| **Public (open)** | anyone can sign up | GitHub's API |
| **Partner** | only chosen companies | a courier's API for large shops |
| **Internal (private)** | only your own teams | the billing service |

### Choosing a style

```mermaid
flowchart TD
  Q1{Does the server need to<br/>push data without being asked?}
  Q1 -- "yes, to another server" --> WH[Webhook]
  Q1 -- "yes, one way to a browser" --> SSE[Server-Sent Events]
  Q1 -- "yes, both directions" --> WS[WebSocket]
  Q1 -- no --> Q2{Who calls it?}
  Q2 -- "your own services,<br/>speed matters" --> G[gRPC]
  Q2 -- "many different clients, each<br/>wanting different fields" --> GQ[GraphQL]
  Q2 -- "anyone else" --> R[REST: the safe default]
```

**Webhooks** are worth understanding early because they flip the direction. Instead of your program asking "has the payment
gone through yet?" every few seconds (*polling*), you give the provider a URL and *they* call *you* when it happens.

## What a good web API contract specifies

1. **Where**: the URL of each operation ([URL](url.md), [path](../fastapi/path-parameters.md) and [query](../fastapi/query-parameters.md) parameters)
2. **What action**: the [HTTP method](http-methods.md)
3. **What input**: [headers](headers.md) and the [request body](../fastapi/request-body.md) schema
4. **What output**: the response body schema ([response model](../fastapi/response-model.md)) and the [status codes](status-codes.md)
5. **Rules**: [authentication](../design/authentication-authorization.md), [rate limits](../design/rate-limiting.md), [pagination](../design/pagination.md)

A machine-readable version of this contract is an **[OpenAPI](../fastapi/openapi-swagger.md)** document. FastAPI generates it for you.

### A contract, written out

Here is one operation described completely enough for a stranger to use it:

| Part | Value |
|------|-------|
| Where | `/purchases` |
| Action | `POST` |
| Headers | `Content-Type: application/json`, `Authorization: Bearer <token>` |
| Body | `concert_id` (whole number, required), `seats` (1 to 6 seats, required), `gift_message` (text, optional) |
| Success | `201`, with the new purchase as JSON and a `Location` header |
| Failures | `401` no valid token · `409` a seat has just been sold · `422` a field is missing or wrong · `429` too many requests |

If any row is missing, the consumer has to guess. **Failures are the row people most often forget**, and they are the part a client
developer needs most, because each one requires different handling: log in again, pick another seat, fix the input, or wait and retry.

### Words you'll meet

| Term | Definition |
|------|------------|
| **Endpoint** | one method + path: `GET /concerts/42` |
| **Payload** | the data in the body |
| **Client / consumer** | the program that calls |
| **Provider** | the program that answers |
| **SDK** | a library that wraps an API for one language (`boto3` for AWS) |
| **API gateway** | one entrance in front of several services: login, limits, routing |
| **Sandbox** | a test copy with fake data |
| **SLA** | the promised availability, such as 99.9% |
| **Versioning** | running `/v1` and `/v2` side by side so that old clients keep working |

## Framework ≠ API

**[FastAPI](../fastapi/fastapi.md) is not an API. It is a framework for *building* APIs.** Likewise Django, Flask,
Express and Spring Boot. The API is the contract your code exposes.

## Common mistakes

- **Exposing your database as your API.** If the JSON mirrors your tables exactly, every schema change breaks clients. Design the response for the reader ([response model](../fastapi/response-model.md)).
- **Returning 200 for everything**, with `{"error": "…"}` in the body. Tools, caches and monitoring look at the [status code](status-codes.md), so they'll all report success.
- **Changing a live contract silently.** You can't see who is depending on it.

## Check yourself

??? question "Your team renames `starts_at` to `startsAt` in responses. No server code fails. Is this safe?"
    No. The server is fine, but every app reading `starts_at` now shows concerts without a time. It's a breaking change: return both names for a while, or release a new version.

??? question "Is Python's `len()` part of an API?"
    Yes, a *language* API. It has a contract (give it something with a length, get an integer) and hides how the length is found. It just isn't a *web* API, because no network is involved.

??? question "When would a webhook be better than a normal request?"
    When you're waiting for something that happens at an unknown time, such as a payment settling. Polling wastes requests and still reacts late; a webhook arrives once, when it matters.

## Related
[HTTP](http.md) · [REST](rest.md) · [FastAPI](../fastapi/fastapi.md) · [OpenAPI & Swagger](../fastapi/openapi-swagger.md)

## Sources
- MDN, [API glossary entry](https://developer.mozilla.org/en-US/docs/Glossary/API)
- [OpenAPI Specification](https://swagger.io/specification/): the "interface to HTTP APIs" standard
