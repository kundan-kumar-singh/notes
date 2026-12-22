# Rate Limiting

!!! abstract "Definition"
    **Rate limiting** is restricting how many requests a client may make in a period of time. Requests over the limit are refused, normally with **`429 Too Many Requests`**.

    - **Three things to define:** *who* is counted (the key), *how many per how long* (the limit), and *how it's counted* (the algorithm).
    - **Purpose:** protect capacity, slow down attacks, share fairly and control cost.

??? quote "Official wording"
    "In computing, especially in networking, rate limiting means controlling how many operations can be
    performed in a given amount of time, usually to avoid overloading the system and causing performance degradation.
    … Rate limiting is typically synonymous with throttling." ([MDN Glossary: Rate limit](https://developer.mozilla.org/en-US/docs/Glossary/Rate_limit))

!!! tip "In plain words"
    A club with a doorman: only so many people a minute get in. Without one, a single coach party fills the place and the regulars can't get a drink.

## Why
- **Protect capacity:** one client must not starve the rest. A single server can't absorb unlimited bursts.
- **Security:** slows brute-force login attempts, scraping and DoS.
- **Fairness and cost:** enforce plan quotas (free = 60 req/min).

## The HTTP contract

> "The 429 status code indicates that the user has sent too many requests in a given amount of time ('rate limiting').
> The response representations SHOULD include details explaining the condition, and MAY include a `Retry-After` header
> indicating how long to wait before making a new request." ([RFC 6585 §4](https://www.rfc-editor.org/rfc/rfc6585.html))

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 30
RateLimit-Policy: "default";q=100;w=60
```

Many APIs also send remaining-quota headers. An [IETF draft](https://www.ietf.org/archive/id/draft-ietf-httpapi-ratelimit-headers-10.html)
standardises `RateLimit` / `RateLimit-Policy`. Older APIs use `X-RateLimit-Limit` / `X-RateLimit-Remaining`.

RFC 6585 deliberately "does not define how the origin server identifies the user, nor how it counts requests".
You choose the **key** and the **algorithm**.

```mermaid
sequenceDiagram
  participant C as Client
  participant L as Rate limiter
  participant A as API
  C->>L: request 1 to 100
  L->>A: pass
  A-->>C: 200, remaining: 0
  C->>L: request 101
  L-->>C: 429, Retry-After: 30
  Note over C: wait 30 s
  C->>L: request 102
  L->>A: pass
  A-->>C: 200
```

### Status codes and headers

| Code | Meaning in this context |
|------|-------------------------|
| **429** Too Many Requests | *this client* is over its limit |
| **503** Service Unavailable | the *whole service* is overloaded, whoever is asking |
| **403** Forbidden | some APIs use it for limits or blocked clients; prefer 429 |
| **402** Payment Required | some APIs use it when a paid quota has run out |

| Header | Meaning |
|--------|---------|
| `Retry-After: 30` | wait 30 seconds (it can also be a date) |
| `RateLimit-Policy` | the rule: quota `q` per window `w` in seconds |
| `RateLimit` | the current state: `r` remaining, `t` seconds until reset |
| `X-RateLimit-Limit` / `-Remaining` / `-Reset` | the older, unofficial versions. `Reset` may be a time or a number of seconds, so read the API's documentation |

### Kinds of limit

| Kind | Example | Protects against |
|------|---------|------------------|
| **Rate** | 100 requests a minute | bursts and abuse |
| **Quota** | 50,000 requests a month | exceeding the paid plan |
| **Concurrency** | 5 requests in progress at once | slow, expensive calls piling up |
| **Size or cost** | 1 million LLM tokens a minute | a few very large requests |

**Similar words:** *throttling* slows or refuses excess requests from a client. *Load shedding* drops work from anyone when the server is overloaded. *Backpressure* tells the sender to slow down. A *circuit breaker* stops **you** from calling a service that keeps failing.

## Key: whom are you counting?
- the **authenticated user or API key** (best, which needs [authentication](authentication-authorization.md));
- the **client IP** (for anonymous traffic; unreliable behind NAT and proxies);
- per endpoint (stricter limits on `/login` or expensive endpoints).

## Algorithms

| Algorithm | How it works | Trade-off |
|-----------|--------------|-----------|
| **Fixed window** | count per calendar window (e.g. per minute), reset at the boundary | simple; allows 2× bursts at window edges |
| **Sliding window log** | store request timestamps, count the last N seconds | accurate; more memory |
| **Sliding window counter** | weighted mix of the current and previous windows | good approximation, cheap |
| **Token bucket** | a bucket refills at rate *r* up to capacity *b*; each request takes a token | allows controlled bursts; very common |
| **Leaky bucket** | requests drain from a queue at a constant rate | smooths traffic into a steady rate |

With several server instances, counters must live in shared storage (usually **Redis**), not in process memory.

### The fixed-window problem

The limit is 100 a minute. A client sends 100 requests at 12:00:59 and 100 more at 12:01:00:

```text
window 12:00 ............................ | window 12:01 .................
                        100 requests ■■■■ | ■■■■ 100 requests
                                    :59     :00
Each window is within its limit, yet 200 requests arrived in about a second.
```

### Token bucket, step by step

```mermaid
flowchart LR
  R["Refill: 5 tokens a second"] --> B[("Bucket<br/>holds at most 10")]
  Q[Request] --> T{A token<br/>available?}
  B --> T
  T -- "yes, take one" --> OK[Allowed]
  T -- no --> NO[429]
```

| Time | What happens | Tokens left |
|------|--------------|-------------|
| 0.0 s | the bucket is full | 10 |
| 0.0 s | 10 requests at once: all allowed | 0 |
| 0.1 s | 1 request: refused, only half a token | 0.5 |
| 1.0 s | refilled 5 in total | 5 |
| 1.0 s | 5 requests: allowed | 0 |

The size of the bucket sets the **burst** and the refill rate sets the **average**. Two numbers say it all, which is why it's so widely used:

```python
import time

class TokenBucket:
    def __init__(self, rate: float, capacity: int):
        self.rate, self.capacity = rate, capacity
        self.tokens, self.updated = float(capacity), time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
```

No timer is needed: the refill is worked out when the next request arrives. `time.monotonic()` is used because the normal clock can jump when it's corrected.

## Where to enforce it
1. **At the edge:** API gateway, load balancer, CDN or nginx (`limit_req`). Cheapest, because traffic never reaches Python.
2. **In the app:** e.g. [SlowAPI](https://slowapi.readthedocs.io/) for FastAPI/Starlette:

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/concerts")
@limiter.limit("60/minute")
def list_concerts(request: Request): ...
```

### Several servers: count in one place

With four workers each counting on their own, a limit of 100 is really 400. Redis gives them one shared counter:

```mermaid
flowchart LR
  C[Client] --> LB[Load balancer]
  LB --> A1[API 1]
  LB --> A2[API 2]
  A1 -- "add 1 to key user42:12:05" --> R[(Redis)]
  A2 -- "add 1 to key user42:12:05" --> R
```

```python
def allowed(r, user_id: str, limit: int = 100) -> bool:
    key = f"rate:{user_id}:{int(time.time() // 60)}"
    with r.pipeline(transaction=True) as p:
        count, _ = p.incr(key).expire(key, 120).execute()
    return count <= limit
```

`INCR` is atomic, so two servers can't both read 99 and let two requests through.

**Decide in advance what happens if Redis is down.** *Fail open* (allow everything) keeps the site working. *Fail closed* (refuse) is safer for logins and payments.

## Related scaling tools
- **Queues** (Redis, RabbitMQ, SQS) absorb bursts of *work* (see [Background tasks](background-tasks.md)).
- Horizontal scaling: more workers or instances behind a load balancer; caching; DB connection pooling.

## Client side
Respect `Retry-After`; retry with **exponential backoff + jitter**; retry automatically only for [idempotent](../web/idempotency.md) requests.

## Choosing the numbers

1. Look at real traffic. Find the busiest normal user, and set the limit a few times above that.
2. Give expensive or sensitive endpoints their own limits: 5 a minute for `/login`, 10 for a report, 100 for simple reads.
3. Start by **only logging** who would have been blocked. Turn it on when that list contains no normal users.

## Check yourself

??? question "A whole office is blocked although nobody sent many requests. Why?"
    You count by IP, and they all share one public address. Count by user or API key when they're logged in, and use a generous limit for IPs.

??? question "What's the difference between a rate limit and a concurrency limit?"
    A rate limit counts requests *per period*. A concurrency limit counts requests *running at the same time*. Ten slow reports a minute may satisfy the first and still overload the database if all ten run together.

## Related
[Status codes](../web/status-codes.md) · [Authentication vs authorization](authentication-authorization.md) · [Background tasks](background-tasks.md) · [Idempotency](../web/idempotency.md)

## Sources
- [RFC 6585 §4: 429 Too Many Requests](https://www.rfc-editor.org/rfc/rfc6585.html)
- MDN, [Rate limit](https://developer.mozilla.org/en-US/docs/Glossary/Rate_limit) · [429](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/429)
- IETF, [RateLimit header fields for HTTP (draft)](https://www.ietf.org/archive/id/draft-ietf-httpapi-ratelimit-headers-10.html)
- [SlowAPI documentation](https://slowapi.readthedocs.io/)
