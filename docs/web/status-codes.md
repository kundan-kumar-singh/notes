# HTTP Status Codes

!!! abstract "Definition"
    An **HTTP status code** is a **three-digit number that tells the client the result of its request**. The first digit gives the class:

    - **1xx** wait · **2xx** success · **3xx** go elsewhere · **4xx** the client's mistake · **5xx** the server's failure.
    - Programs act on the **code**; people read the body.

??? quote "Official wording"
    "The status code of a response is a three-digit integer code that describes the result of the
    request and the semantics of the response, including whether the request was successful and what content is
    enclosed (if any). All valid status codes are within the range of 100 to 599, inclusive." ([RFC 9110 §15](https://www.rfc-editor.org/rfc/rfc9110.html))

!!! tip "In plain words"
    The status code is the answer before the answer. A program reads those three digits first and decides what to do next: carry on, fix the request, log in, wait or give up.

## The five classes

The first digit is the class; "a client MUST understand the class of any status code … and treat an unrecognized
status code as being equivalent to the x00 status code of that class" (§15).

| Class | Meaning (RFC 9110) |
|-------|--------------------|
| **1xx** Informational | the request was received, processing continues |
| **2xx** Successful | the request was successfully received, understood and accepted |
| **3xx** Redirection | further action is needed to complete the request |
| **4xx** Client error | the request contains bad syntax or cannot be fulfilled (**the caller's fault**) |
| **5xx** Server error | the server failed to fulfil an apparently valid request (**your fault**) |

The class tells the client **who has to act**:

```mermaid
flowchart TD
  R[Response arrives] --> C{First digit?}
  C -- 2xx --> OK[Use the result]
  C -- 3xx --> RD[Follow the Location header]
  C -- 4xx --> CL{Which one?}
  C -- 5xx --> SV[Server's problem:<br/>wait, then retry if safe]
  CL -- 401 --> LG[Log in again, then retry]
  CL -- 429 --> WT[Wait for Retry-After, then retry]
  CL -- "400, 403, 404, 409, 422" --> FX[Don't retry unchanged:<br/>fix the request]
```

## The codes every API developer uses

| Code | Name | RFC 9110 definition (abridged) | Use it when… |
|------|------|--------------------------------|--------------|
| **200** | OK | "the request has succeeded" | GET / PUT / PATCH succeeded and you return data |
| **201** | Created | "the request has been fulfilled and has resulted in one or more new resources being created", identified by a `Location` header | POST created something |
| **204** | No Content | "successfully fulfilled the request and … there is no additional content to send" | DELETE succeeded; an update with nothing to return |
| **400** | Bad Request | the server "cannot or will not process the request due to something that is perceived to be a client error" | malformed request (e.g. broken JSON) |
| **401** | Unauthorized | "lacks valid authentication credentials"; the server "MUST send a `WWW-Authenticate` header" | no token or a bad token. *Who are you?* |
| **403** | Forbidden | "the server understood the request but refuses to fulfill it" | valid identity, but not allowed. *I know you, and no.* |
| **404** | Not Found | "did not find a current representation for the target resource or is not willing to disclose that one exists" | unknown ID or route |
| **405** | Method Not Allowed | method not supported for this resource | `DELETE` on a read-only route |
| **409** | Conflict | "could not be completed due to a conflict with the current state of the target resource" | duplicate email, version conflict |
| **422** | Unprocessable Content | syntax is correct, but the server "was unable to process the contained instructions" | **FastAPI's validation error** (wrong type, failed constraint) |
| **429** | Too Many Requests | "the user has sent too many requests in a given amount of time" ([RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)) | [rate limiting](../design/rate-limiting.md) |
| **500** | Internal Server Error | "encountered an unexpected condition" | an unhandled exception in your code |
| **503** | Service Unavailable | temporarily overloaded or in maintenance | the database is down, or the app is starting up |

> **Naming note:** 422 was "Unprocessable Entity" in RFC 4918 (WebDAV). RFC 9110 renamed it **"Unprocessable Content"**
> and made it a general HTTP status. FastAPI's docs and `/docs` page still often say "Validation Error".

### Choosing a code in your own handler

Checks usually run in this order, and the first failure decides the response:

```mermaid
flowchart TD
  A[Request] --> B{"1. Can it be routed?"}
  B -- "no such path" --> E404a[404]
  B -- "wrong method" --> E405[405]
  B -- yes --> C{"2. May this caller call?"}
  C -- "no valid credentials" --> E401[401]
  C -- "too many calls" --> E429[429]
  C -- yes --> F{"3. Is the input valid?"}
  F -- no --> E422[422]
  F -- yes --> G{"4. Does it fit the stored data?"}
  G -- "not there" --> E404b[404]
  G -- "not theirs" --> E403[403 or 404]
  G -- "clash" --> E409[409]
  G -- yes --> K[200, 201 or 204]
```

The exact order varies between frameworks and designs, but the questions stay the same.

### 401 vs 403

A frequent mix-up. **401 = authentication** (credentials missing or invalid; retrying with
credentials may help). **403 = authorization** (credentials are fine but insufficient; the RFC says don't retry with the same
credentials). See [Authentication vs authorization](../design/authentication-authorization.md).

**When 404 is better than 403.** If someone requests an invoice that belongs to another company, `403` confirms that the invoice exists.
Returning `404` reveals nothing. GitHub does this for private repositories.

### 400 vs 422

400 is for a request the server can't even parse (malformed JSON). 422 is for one that parses but breaks the rules
(`"genre": 4` when only `rock|jazz|classical` is allowed). FastAPI returns 422 for both by default, because its
`RequestValidationError` covers JSON-decode errors too.

### The "gateway" family: 502, 503, 504

These usually come from a proxy or load balancer in front of your app, not from your code:

| Code | The proxy is saying | Usual cause |
|------|---------------------|-------------|
| **502** Bad Gateway | "The app gave me a broken answer, or none" | the app crashed or isn't running |
| **503** Service Unavailable | "Nothing is ready to take this" | starting up, overloaded, in maintenance |
| **504** Gateway Timeout | "The app took too long" | slow query, stuck external call |

### Two more worth knowing

- **202 Accepted**: "I've taken the job, but it isn't done." Use it for slow work, and return somewhere to check progress ([Background tasks](../design/background-tasks.md)).
- **304 Not Modified**: "Your cached copy is still good." It has no body, which saves bandwidth.

## Complete reference

Every code in the [official IANA registry](https://www.iana.org/assignments/http-status-codes/http-status-codes.xhtml), and when it appears. **Bold** marks the ones worth memorising.

### 1xx: informational

| Code | Name | When it's used |
|------|------|----------------|
| 100 | Continue | "headers look fine, send the body" (large uploads) |
| 101 | Switching Protocols | the connection becomes a WebSocket |
| 102 | Processing | WebDAV: still working (rarely used) |
| 103 | Early Hints | lets a browser start loading files before the page is ready |

### 2xx: success

| Code | Name | When it's used |
|------|------|----------------|
| **200** | OK | it worked, and here's the result |
| **201** | Created | a new resource exists; `Location` says where |
| **202** | Accepted | the job was taken but isn't finished |
| 203 | Non-Authoritative Information | a proxy changed the response on the way |
| **204** | No Content | it worked, and there's nothing to return |
| 205 | Reset Content | clear the form (rare) |
| **206** | Partial Content | part of a file: video seeking, resumed downloads |
| 207 | Multi-Status | several results in one body; used by WebDAV and some bulk APIs |
| 208 | Already Reported | WebDAV only |
| 226 | IM Used | the response is a difference from an older version (rare) |

### 3xx: redirection

| Code | Name | When it's used |
|------|------|----------------|
| 300 | Multiple Choices | several versions are available (rare) |
| **301** | Moved Permanently | new address for good; clients may change POST to GET |
| **302** | Found | temporary address; clients may change POST to GET |
| **303** | See Other | "now `GET` this other page", as after submitting a form |
| **304** | Not Modified | your cached copy is still valid |
| 305, 306 | Use Proxy, (unused) | obsolete |
| **307** | Temporary Redirect | temporary, and the method and body **must be kept** |
| **308** | Permanent Redirect | permanent, and the method and body **must be kept** |

| | Method may become GET | Method is kept |
|-|:---------------------:|:--------------:|
| **Permanent** | 301 | **308** |
| **Temporary** | 302 (303 always does) | **307** |

For an API, use 307 or 308. With 301 or 302, a redirected `POST` can arrive as a `GET` with no body.

### 4xx: client errors

| Code | Name | When it's used |
|------|------|----------------|
| **400** | Bad Request | malformed request, such as broken JSON |
| **401** | Unauthorized | not logged in, or the token is invalid |
| 402 | Payment Required | reserved; some APIs use it for unpaid accounts |
| **403** | Forbidden | logged in, but not allowed |
| **404** | Not Found | no such resource, or you won't say |
| **405** | Method Not Allowed | wrong method for this URL; must send `Allow` |
| 406 | Not Acceptable | can't produce the format asked for in `Accept` |
| 407 | Proxy Authentication Required | the proxy wants credentials |
| 408 | Request Timeout | the client was too slow to send its request |
| **409** | Conflict | clashes with the current state: duplicate, already closed |
| **410** | Gone | it existed and was removed for good |
| 411 | Length Required | `Content-Length` is missing |
| **412** | Precondition Failed | `If-Match` didn't match: someone else changed it |
| **413** | Content Too Large | the body is over the limit |
| 414 | URI Too Long | the URL is over the limit |
| **415** | Unsupported Media Type | wrong `Content-Type` |
| 416 | Range Not Satisfiable | asked for a part of the file that doesn't exist |
| 417 | Expectation Failed | the `Expect` header can't be met |
| 418 | (Unused) | "I'm a teapot", an April Fools' joke |
| 421 | Misdirected Request | sent to a server that doesn't serve this host |
| **422** | Unprocessable Content | readable, but the values are invalid |
| 423 | Locked | WebDAV: the resource is locked |
| 424 | Failed Dependency | WebDAV: an earlier step failed |
| 425 | Too Early | the server won't risk a request that might be replayed |
| 426 | Upgrade Required | use a newer protocol |
| 428 | Precondition Required | you must send `If-Match`, to prevent lost updates |
| **429** | Too Many Requests | rate limit reached |
| 431 | Request Header Fields Too Large | often oversized cookies |
| 451 | Unavailable For Legal Reasons | blocked by law or court order |

### 5xx: server errors

| Code | Name | When it's used |
|------|------|----------------|
| **500** | Internal Server Error | an unhandled bug |
| 501 | Not Implemented | the server doesn't support this method at all |
| **502** | Bad Gateway | the proxy got an invalid answer from the app |
| **503** | Service Unavailable | overloaded or in maintenance; may send `Retry-After` |
| **504** | Gateway Timeout | the app didn't answer the proxy in time |
| 505 | HTTP Version Not Supported | the protocol version isn't supported |
| 506 | Variant Also Negotiates | a server configuration error (rare) |
| 507 | Insufficient Storage | WebDAV: no space left |
| 508 | Loop Detected | WebDAV: endless loop |
| 510 | Not Extended | obsolete |
| 511 | Network Authentication Required | a Wi-Fi login page is in the way |

### Unofficial codes you may meet

| Code | Used by | Meaning |
|------|---------|---------|
| 419 | Laravel | the page's CSRF token expired |
| 440 | Microsoft IIS | the login session expired |
| 444 | nginx | closed the connection without answering |
| 499 | nginx (in its log) | the **client** gave up before the answer was ready |
| 520–526 | Cloudflare | problems between Cloudflare and your server; 522 is a connection timeout |

You'll see these in logs. Don't return them from your own API.

### Which can be retried?

| Codes | Retry? |
|-------|--------|
| 408, 429, 502, 503, 504 | yes, after waiting; for `POST`, only with an [idempotency key](idempotency.md) |
| 500 | perhaps once; it's usually a bug that will happen again |
| 401 | once, after getting a new token |
| 409, 412 | only after reading the latest state |
| every other 4xx | no: the same request will fail again |

## Status codes in FastAPI

```python
from fastapi import FastAPI, HTTPException, status

@app.post("/concerts", status_code=status.HTTP_201_CREATED)      # default success code
def create(...): ...

raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Concert not found")
```

- Default success codes are 200, so set `status_code=` on the decorator for 201 or 204 ([FastAPI: Response Status Code](https://fastapi.tiangolo.com/tutorial/response-status-code/)).
- `fastapi.status` has named constants, which avoid magic numbers.
- Raising errors: see [Error handling](../fastapi/error-handling.md).

## Retrying properly

If a thousand clients all retry a struggling server at the same moment, they keep it down. Wait longer each time (**exponential backoff**) and add some randomness (**jitter**):

```python
import random, time
import httpx

RETRYABLE = {429, 502, 503, 504}

def get_with_retry(url: str, attempts: int = 4) -> httpx.Response:
    for n in range(attempts):
        r = httpx.get(url, timeout=5)
        if r.status_code not in RETRYABLE or n == attempts - 1:
            return r                              # success, or an error that waiting won't fix
        retry_after = r.headers.get("Retry-After", "")
        wait = float(retry_after) if retry_after.isdigit() else random.uniform(0, 2 ** n)
        time.sleep(wait)
```

This is safe for `GET`. Retrying a `POST` needs an [idempotency key](idempotency.md).

## Check yourself

??? question "A client sends a valid token but tries to refund someone else's purchase. Which code?"
    403: identity is known, permission is missing. Use 404 instead if the purchase's existence should stay private.

??? question "Your API returns 500 when a user types letters in a number field. What's wrong?"
    Bad input is the caller's error, so it should be 422 or 400. A 500 means your code let the bad value through and crashed. It also pages the on-call engineer for something they can't fix.

??? question "Users see 502 but your app log is empty. Where next?"
    The proxy's log, then check whether the app process is running and listening on the address the proxy expects. The request probably never reached your code.

## Related
[HTTP methods](http-methods.md) · [Error handling](../fastapi/error-handling.md) · [Data validation](../fastapi/data-validation.md) · [Authentication vs authorization](../design/authentication-authorization.md)

## Sources
- [RFC 9110 §15](https://www.rfc-editor.org/rfc/rfc9110.html) (all codes above except 429)
- [RFC 6585 §4](https://www.rfc-editor.org/rfc/rfc6585.html) (429)
- MDN, [HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status) · [422](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/422) · [401](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/401) · [403](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/403)
