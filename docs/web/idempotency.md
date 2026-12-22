# Idempotency

!!! abstract "Definition"
    An operation is **idempotent** if **doing it many times leaves the server in the same state as doing it once**.

    - **Idempotent:** `GET`, `HEAD`, `OPTIONS`, `TRACE`, `QUERY`, `PUT`, `DELETE`. **Not guaranteed:** `POST`, `PATCH`, `CONNECT`.
    - **It's about the effect, not the response.** A second `DELETE` may return 404 and still be idempotent.
    - **To make `POST` safe to retry,** the client sends a unique `Idempotency-Key`.

??? quote "Official wording"
    **General.** "An idempotent operation is one that can be applied multiple times without changing the
    result beyond the initial application." ([IETF draft: The Idempotency-Key HTTP Header Field](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/))

??? quote "Official wording"
    **HTTP.** "A request method is considered 'idempotent' if the intended effect on the server of multiple
    identical requests with that method is the same as the effect for a single such request." ([RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html))

Maths analogy: `abs(abs(x)) == abs(x)`. Setting a light switch to *on* is idempotent. *Toggling* it is not.

!!! tip "In plain words"
    Pressing a lift button five times still brings one lift: idempotent. Pressing "buy" five times and getting five parcels is what we want to prevent.

| Similar word | Meaning | Example |
|--------------|---------|---------|
| **Safe** | changes nothing at all | `GET` |
| **Idempotent** | repeating changes nothing *more* | `PUT`, `DELETE` |
| **Deterministic** | the same input gives the same output | `sorted(x)` |
| **Atomic** | happens completely or not at all | a database transaction |

## Which methods are idempotent?

| Idempotent | Not idempotent |
|------------|----------------|
| GET, HEAD, OPTIONS, TRACE, QUERY, **PUT**, **DELETE** | **POST**, **PATCH** (in general), CONNECT |

- `PUT /concerts/42 {full body}` ×3 → the resource ends in the same state. ✔
- `DELETE /concerts/42` ×3 → it's gone. (The 2nd and 3rd calls may return 404, but the *effect* on the server is the same.) ✔
- `POST /purchases {…}` ×3 → **three** purchases, and three payments. ✘
- `PATCH {"price": 4000}` is idempotent in effect, but `PATCH {"op": "increment", "count": 1}` is not. RFC 5789 says PATCH "can be issued in such a way as to be idempotent".

> Idempotency is about the **effect on server state**, not the response. Logging and metrics don't count (RFC 9110 §9.2.2).

## Why it matters: retries

Networks fail. A client sends a POST, the connection drops, and the client can't tell whether the server processed it.

> "Idempotent methods are distinguished because the request can be repeated automatically if a communication failure
> occurs … A client SHOULD NOT automatically retry a request with a non-idempotent method unless it has some means to
> know that the request semantics are actually idempotent." (RFC 9110 §9.2.2)

For payments, orders and tickets, a duplicate is a real bug: the fan pays twice and holds four seats instead of two.

A timeout has **three possible explanations**, and the client can't tell them apart:

```mermaid
flowchart LR
  C[Client sees a timeout] --> A["Request never arrived<br/>nothing happened"]
  C --> B["Server crashed halfway<br/>partly done"]
  C --> D["Response got lost<br/>fully done"]
  A --> R{Retry?}
  B --> R
  D --> R
  R -- "without a key" --> X[Possible duplicate]
  R -- "with a key" --> Y[Safe in all three cases]
```

If the client doesn't retry, sales get lost. If it does, the fan may pay twice. An idempotency key removes the dilemma.

## Making POST safe to retry: the `Idempotency-Key` pattern

Popularised by payment APIs such as [Stripe](https://docs.stripe.com/api/idempotent_requests), and being standardised by the IETF:

1. The **client** generates a unique key (a UUID v4) per logical operation and sends it in a header:
   `Idempotency-Key: 8e03978e-40d5-43e8-bc93-6894a57f9324`
2. The **server** looks the key up:
   - **not seen** → process the request, then store `key → (request fingerprint, response)` with an expiry (e.g. 24 h);
   - **seen, same payload** → return the **stored response** without processing again;
   - **seen, different payload** → reject (the draft suggests 422);
   - **seen, still processing** → reject with 409 Conflict.
3. On a timeout, the client retries **with the same key**.

```python
from typing import Annotated
from fastapi import FastAPI, Header

app = FastAPI()
processed: dict[str, dict] = {}       # production: Redis/DB with TTL, plus a lock

@app.post("/purchases", status_code=201)
def buy(purchase: PurchaseCreate,
        idempotency_key: Annotated[str | None, Header()] = None):
    if idempotency_key and idempotency_key in processed:
        return processed[idempotency_key]          # replay: no second payment
    record = charge_and_save(purchase)             # the real work
    if idempotency_key:
        processed[idempotency_key] = record
    return record
```

(`Header()` reads the `idempotency-key` header; see [Header parameters](../fastapi/header-parameters.md).)

```mermaid
sequenceDiagram
  participant C as Client
  participant S as API
  participant K as Key store
  C->>S: POST /payments, Idempotency-Key k1
  S->>K: claim k1 (only if new)
  K-->>S: claimed
  Note over S: charge the card once
  S->>K: save k1 with its response
  S--xC: response lost
  C->>S: same request, same key k1
  S->>K: claim k1
  K-->>S: already exists
  S-->>C: the saved response, no second charge
```

**What the server answers** ([IETF draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)):

| Situation | Status |
|-----------|:------:|
| New key | the normal result, such as 201 |
| Key already completed, same body | the **stored** result, 201 again |
| Key is required but missing | 400 |
| Same key, **different** body | 422 |
| Same key, first request **still running** | 409 |

### The race the simple version misses

The code above checks for the key, does the work, then stores the key. If two copies of the request arrive **at the same moment**, both find nothing stored and both do the work.

| Time | Request A | Request B |
|------|-----------|-----------|
| 1 | key seen? no | |
| 2 | | key seen? no |
| 3 | charges the card: purchase 8812 | |
| 4 | | charges it again: purchase 8813 ✘ |

The fix is to **claim the key first, in one step that can only succeed once**. A database unique constraint does this:

```sql
CREATE TABLE idempotency_keys (
  key          TEXT PRIMARY KEY,
  request_hash TEXT NOT NULL,
  response     JSONB,                       -- NULL while the work is in progress
  created_at   TIMESTAMPTZ DEFAULT now()
);

-- Claims the key, or returns no row if someone already has it
INSERT INTO idempotency_keys (key, request_hash)
VALUES ('k1', 'hash-of-body')
ON CONFLICT (key) DO NOTHING
RETURNING key;
```

Do the claim, the real work and saving the response in **one database transaction** when you can. If the work fails, the claim rolls back too, so a retry can start again.

### Details that trip people up

- **Create the key once per user action**, not once per attempt. A new key on every retry defeats the purpose.
- **Limit keys to one user.** Store `(user_id, key)`, so one customer can never receive another's saved response.
- **Decide which failures to remember.** Don't save a temporary 503, or every retry will replay the failure.

## Other ways to deduplicate
- A **natural unique key** in the database (unique `(concert_id, row, seat_number)`: a seat can be sold once), returning 409 Conflict on duplicates.
- Make the operation **idempotent by design**: let the client choose the ID and use `PUT /purchases/{client_generated_id}`.

## Beyond HTTP

The same problem appears wherever something can run twice: message queues usually deliver *at least* once, scheduled jobs get re-run, and people
double-click deploy buttons. The same fixes apply:

| Fragile | Safe to repeat |
|---------|----------------|
| `INSERT …` | `INSERT … ON CONFLICT DO UPDATE` |
| `balance = balance + 10` | record transaction `tx-77` once, then add up all transactions |
| `mkdir logs` | `mkdir -p logs` |
| `echo "x" >> config` | write the whole file each time |

## Check yourself

??? question "Is `DELETE /queue/first-item` idempotent?"
    No. Each call removes a different item, so three calls remove three. `DELETE /queue/items/42` is idempotent because it names one item.

??? question "The client retries with the same key but a different amount. Why reject it instead of replaying?"
    It's almost certainly a bug in the client. Replaying would tell it that the *new* amount was charged when it wasn't, so an error is safer.

## Related
[HTTP methods](http-methods.md) · [Status codes](status-codes.md) · [Headers](headers.md) · [CRUD & partial updates](../design/crud-partial-updates.md)

## Sources
- [RFC 9110 §9.2.2 Idempotent Methods](https://www.rfc-editor.org/rfc/rfc9110.html)
- [RFC 5789 §2 (PATCH)](https://www.rfc-editor.org/rfc/rfc5789.html)
- IETF HTTPAPI WG, [The Idempotency-Key HTTP Header Field (draft)](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- Stripe API, [Idempotent requests](https://docs.stripe.com/api/idempotent_requests) · MDN, [Idempotent](https://developer.mozilla.org/en-US/docs/Glossary/Idempotent)
