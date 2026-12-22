# REST (Representational State Transfer)

!!! abstract "Definition"
    **REST** (Representational State Transfer) is a **style of designing APIs around resources**: each thing has its own URL, and clients act on it with the standard HTTP methods.

    - **Six constraints:** client–server, stateless, cacheable, uniform interface, layered system, code on demand (optional).
    - **In practice:** nouns in URLs, methods as verbs, correct status codes, JSON representations.

??? quote "Official wording"
    REST is "an architectural style for distributed hypermedia systems" defined by Roy Fielding in his
    2000 doctoral dissertation as "a hybrid style derived from several of the network-based architectural styles …
    combined with additional constraints that define a uniform connector interface." ([Fielding, ch. 5](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm))

REST is **not a protocol or a library**. It is a set of **constraints**. An API that follows them is called *RESTful*.
Fielding was also a principal author of the HTTP/1.1 specification, so HTTP was designed with REST in mind.

!!! tip "In plain words"
    REST says: give every *thing* its own address, and use the same small set of verbs on all of them. Learn how one resource works and you can guess how the rest do.

```mermaid
flowchart LR
  C[Client] -- "GET /concerts/42" --> S[Server]
  S -- "representation: JSON" --> C
  S --- R[("Resource<br/>concert 42<br/>rows in 3 tables")]
```

The client never holds the resource itself, only a **representation** of it. The same concert could be JSON for an app, a calendar file for your
phone or HTML for a browser, while the stored data stays the same.

| Term | Definition | Example |
|------|------------|---------|
| **Resource** | anything worth naming | a concert |
| **Collection** | a resource that contains others | `/concerts` |
| **Item** | one member of a collection | `/concerts/42` |
| **Sub-resource** | something that belongs to an item | `/concerts/42/seats` |
| **Representation** | the resource written out in some format | its JSON |
| **RESTful** | following the REST constraints | |

## The six constraints (Fielding §5.1)

| # | Constraint | What it means | What you gain |
|---|------------|---------------|---------------|
| 1 | **Client–server** | UI concerns are separated from data-storage concerns | each side can evolve independently |
| 2 | **Stateless** | "each request from client to server must contain all of the information necessary to understand the request, and cannot take advantage of any stored context on the server" | visibility, reliability, scalability (any server can handle any request) |
| 3 | **Cache** | responses must be labelled cacheable or non-cacheable | fewer round-trips |
| 4 | **Uniform interface** | "the central feature that distinguishes the REST architectural style": the same interface for every resource | simplicity, decoupling |
| 5 | **Layered system** | each component sees only the next layer (proxies, gateways, load balancers) | scalability, security boundaries |
| 6 | **Code-on-demand** (optional) | the server may send executable code (e.g. JavaScript) | extensibility |

**Statelessness and layering in practice.** Because each request stands alone, any copy of the server can answer it, and the client can't tell how many there are:

```mermaid
flowchart LR
  C[Client] --> LB[Load balancer]
  LB -- request 1 --> A[Server A]
  LB -- request 2 --> B[Server B]
  LB -- request 3 --> D[Server C]
  A --> DB[(Shared database)]
  B --> DB
  D --> DB
```

### The uniform interface, in four parts

"REST is defined by four interface constraints: **identification of resources; manipulation of resources through
representations; self-descriptive messages; and, hypermedia as the engine of application state**."

1. **Identification of resources:** every resource has an identifier, a [URI](url.md).
2. **Manipulation through representations:** clients don't touch the resource directly. They exchange
   *representations* of it (e.g. a JSON document). "A representation is a sequence of bytes, plus representation metadata to describe those bytes."
3. **Self-descriptive messages:** each message carries what's needed to process it ([method](http-methods.md), [`Content-Type`](headers.md), [status code](status-codes.md)).
4. **HATEOAS** (hypermedia as the engine of application state): responses contain links to the next possible actions.
   Most real-world "REST" APIs skip this one.

### What is a resource?

> "Any information that can be named can be a resource: a document or image, a temporal service (e.g. 'today's weather
> in Los Angeles'), a collection of other resources, a non-virtual object (e.g. a person), and so on." (Fielding §5.2.1.1)

A concert is a resource. So is *the collection of all concerts*.

## REST in practice: the Richardson Maturity Model

A common way to rate how RESTful an HTTP API is ([Fowler](https://martinfowler.com/articles/richardsonMaturityModel.html)):

| Level | Description | Example |
|-------|-------------|---------|
| 0 | one URL, one method, actions in the body (RPC over HTTP) | `POST /api` `{"action": "getConcert", "id": 42}` |
| 1 | **resources**: separate URLs per resource | `POST /concerts/42` |
| 2 | **HTTP verbs + status codes** used properly | `GET /concerts/42` → 200 / 404 |
| 3 | **hypermedia controls** (HATEOAS) | response includes `"links": {"buy": "/concerts/42/purchases"}` |

Most production APIs are **level 2**.

## Resource naming conventions

These are community conventions, not part of Fielding's definition:

- **Nouns, not verbs.** The method is the verb. Use `POST /concerts`, not `POST /create-concert`.
  RFC 9110 §3.1 makes the same point: HTTP separates "resource identification from request semantics".
- **Plural collections:** `/concerts`, then `/concerts/{id}` for one item.
- **Hierarchy for ownership:** `/venues/{venue_id}/concerts`.
- **Lowercase, hyphen-separated:** `/gift-cards`, not `/giftCards` or `/gift_cards`.
- **Query string for filtering, sorting and paging:** `/concerts?genre=jazz&limit=10` ([URL](url.md#path-vs-query-a-design-rule)).
- **Versioning:** `/v1/concerts`, or a header.

| Goal | RESTful | Not RESTful |
|------|---------|-------------|
| read | `GET /concerts/42` | `GET /getConcert?id=42` |
| put tickets on sale | `PATCH /concerts/42` `{"status": "on_sale"}` | `POST /startSale/42` |
| delete | `DELETE /concerts/42` | `GET /concerts/42/delete` (unsafe GET!) |

### Ways to version an API

| Way | Example | For | Against |
|-----|---------|-----|---------|
| **In the path** | `/v2/concerts` | obvious, easy to test; the most common | the URL changes |
| **Query** | `?version=2` | easy to add | easy to forget |
| **Custom header** | `X-API-Version: 2` | clean URLs | invisible in a browser |
| **Media type** | `Accept: application/vnd.example.v2+json` | the purest REST | awkward for clients |
| **Date** | `Stripe-Version: 2024-06-20` | small, regular changes | more work for the provider |

## Worked example: designing a small API

The need: *"Customers place orders containing products. Staff ship orders. Customers can review products."*

**Step 1: find the nouns.** Customers, orders, products, reviews. Those are the resources. *Place*, *ship* and *review* are verbs, so they become methods or state changes.

**Step 2: work out how they relate.**

```mermaid
erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ORDER_ITEM : contains
  PRODUCT ||--o{ ORDER_ITEM : "appears in"
  PRODUCT ||--o{ REVIEW : receives
  CUSTOMER ||--o{ REVIEW : writes
```

**Step 3: give each one an address.**

| Need | Request | Success | Likely failures |
|------|---------|---------|-----------------|
| Browse products | `GET /products?category=books&limit=20` | 200 | 422 bad filter |
| Place an order | `POST /orders` | 201 + `Location: /orders/501` | 409 out of stock, 422 |
| See my order | `GET /orders/501` | 200 | 404 |
| My order history | `GET /customers/7/orders` | 200, `[]` if none | 403 someone else's |
| Ship an order | `POST /orders/501/shipments` | 201 | 409 already shipped |
| Review a product | `POST /products/88/reviews` | 201 | 409 already reviewed |

**Step 4: check the edges.** An empty list is `200 []`, not 404, because the collection exists even with nothing in it. Shipping became its own
resource because a shipment has data of its own (carrier, tracking number) and an order might ship in two parcels.

### Don't nest too deeply

`/customers/7/orders/501/items/3/product` forces the client to know the whole chain. Once something has its own ID, give it a short address: `/orders/501`, `/products/88`. One level of nesting is usually enough.

## REST vs GraphQL (preview)

REST exposes **many endpoints with fixed response shapes**. GraphQL exposes **one endpoint**, and the client describes
exactly which fields it wants. REST can over-fetch (too much data) or under-fetch (needing several calls), which
GraphQL avoids. In exchange, GraphQL is harder to cache and secure.

### The same screen, three ways

A screen shows an order, its customer's name and its product titles:

```mermaid
sequenceDiagram
  participant A as App
  participant R as REST API
  participant G as GraphQL API
  Note over A,R: REST, plain: three calls
  A->>R: GET /orders/501
  A->>R: GET /customers/7
  A->>R: GET /products?ids=88,91
  Note over A,R: REST, with an expand option: one call
  A->>R: GET /orders/501?expand=customer,items.product
  Note over A,G: GraphQL: one call, exact fields
  A->>G: POST /graphql (order, customer name, item titles)
```

The middle option shows that REST doesn't have to mean many calls. GraphQL earns its extra complexity when many different clients need many different shapes of the same data.

## Check yourself

??? question "What's wrong with `POST /updateUserEmail`?"
    The verb is in the URL, so every operation needs its own invented name. `PATCH /users/7` with `{"email": "…"}` uses rules the client already knows.

??? question "`GET /customers/7/orders` for a customer with no orders: 404 or 200?"
    200 with an empty list. 404 would mean customer 7 doesn't exist, and the client needs to tell those apart.

??? question "An API uses JSON over HTTP. Does that make it RESTful?"
    No. One `POST /api` endpoint with an `action` field is also JSON over HTTP, and that's level 0. Resources with their own URLs, plus proper methods and status codes, get you to level 2.

## Related
[HTTP](http.md) · [URL](url.md) · [HTTP methods](http-methods.md) · [Status codes](status-codes.md) · [CRUD & partial updates](../design/crud-partial-updates.md) · [S3 (a REST API you'll use daily)](../cloud/s3.md)

## Sources
- R. T. Fielding, [*Architectural Styles and the Design of Network-based Software Architectures*, Chapter 5: REST](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm), UC Irvine, 2000
- M. Fowler, [Richardson Maturity Model](https://martinfowler.com/articles/richardsonMaturityModel.html)
- [RFC 9110 §3.1](https://www.rfc-editor.org/rfc/rfc9110.html)
- [restfulapi.net](https://restfulapi.net/) (practical guide)
