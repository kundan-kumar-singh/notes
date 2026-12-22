# Authentication vs Authorization

!!! abstract "Definition"
    - **Authentication** (authn) is verifying **who** a caller is, by checking credentials such as a password, token, key or certificate.
    - **Authorization** (authz) is deciding **what** that verified caller may do, by checking permissions against the requested action and resource.
    - **Order:** authentication first, then authorization.
    - **Failures:** not authenticated → `401`. Authenticated but not permitted → `403`. [Other codes also apply](#every-status-code-involved).
    - **Where:** on the server, on every request, for the specific record being touched.

| | **Authentication (authn)** | **Authorization (authz)** |
|-|----------------------------|---------------------------|
| Question | *Who are you?* | *Are you allowed to do this?* |
| Input | credentials: password, token, API key, certificate | identity + roles/permissions + the resource |
| Failure code | **401 Unauthorized** | **403 Forbidden** |
| Order | first | second |

??? quote "Official wording"
    **401:** "the request has not been applied because it lacks valid authentication credentials for the target resource.
    The server generating a 401 response MUST send a `WWW-Authenticate` header field."
    **403:** "the server understood the request but refuses to fulfill it. … If authentication credentials were provided in
    the request, the server considers them insufficient to grant access." ([RFC 9110 §15.5.2, §15.5.4](https://www.rfc-editor.org/rfc/rfc9110.html))

Despite its name, 401 is about **authentication**.

!!! tip "In plain words"
    At a hotel, reception checks your passport: authentication. Your key card opens your room and the gym but not the manager's office: authorization. Reception doesn't check your passport at every door; the card is enough, and it stops working after checkout.

```mermaid
flowchart LR
  R[Request] --> A{Authentication<br/>who is this?}
  A -- "no valid proof" --> E1[401]
  A -- "it's Asha" --> Z{Authorization<br/>may Asha do this<br/>to this record?}
  Z -- no --> E2[403 or 404]
  Z -- yes --> H[Run the handler]
```

## Every status code involved

`401` and `403` are the two main ones, but a complete login and permission system uses all of these:

| Code | Name | Use it when | What the client should do |
|------|------|-------------|---------------------------|
| **400** | Bad Request | the login or token request itself is malformed (OAuth: `invalid_request`, `invalid_grant`) | fix the request |
| **401** | Unauthorized | no credentials, or they're wrong, expired or revoked | log in again, or refresh the token |
| **403** | Forbidden | identity is known, but the role, scope or policy doesn't allow this | stop; ask for access |
| **404** | Not Found | the record exists, but its existence must stay hidden from this caller | treat as missing |
| **407** | Proxy Authentication Required | a **proxy** in between wants credentials, sent in `Proxy-Authorization` | authenticate to the proxy |
| **429** | Too Many Requests | too many login attempts or requests | wait for `Retry-After` |
| **302 / 303** | Found / See Other | a **website** sends the browser to the login page (APIs should return 401 instead) | follow the redirect |
| **511** | Network Authentication Required | a Wi-Fi login page is blocking the network | sign in to the network |

**Codes you may see that aren't standard:** `419` (Laravel: the page's CSRF token expired), `440` (Microsoft IIS: the session expired) and `498` (some products: invalid token). Don't use them in your own API; use `401`, or `403` for a CSRF failure.

### Exactly which code? Common situations

| Situation | Code | Detail to send |
|-----------|:----:|----------------|
| No `Authorization` header | 401 | `WWW-Authenticate: Bearer` |
| Wrong username or wrong password | 401 | the **same** message for both, so attackers can't discover accounts |
| Token expired, revoked or badly signed | 401 | `WWW-Authenticate: Bearer error="invalid_token"` |
| Token valid, but lacks the needed scope | 403 | `error="insufficient_scope", scope="purchases:write"` |
| Logged in with a role that isn't allowed | 403 | which permission is missing, if that's safe to say |
| Someone else's private record | 404 | the same body as a real 404 |
| Action needs a fresh login or a second factor | 401 | `error="insufficient_user_authentication"` ([RFC 9470](https://www.rfc-editor.org/rfc/rfc9470.html)) |
| Account suspended | 403 | a neutral message |
| Cross-site request forgery check failed | 403 | ask the user to reload the page |
| Ten failed logins in a minute | 429 | `Retry-After: 60` |

The `error=` values for bearer tokens are defined in [RFC 6750 §3.1](https://www.rfc-editor.org/rfc/rfc6750.html#section-3.1).

## Key terms

| Term | Definition |
|------|------------|
| **Principal** | whoever is making the request: a person, a service or a device |
| **Credential** | the evidence presented: password, token, key, certificate |
| **Factor** | a category of evidence: something you **know** (password), **have** (phone, security key) or **are** (fingerprint) |
| **MFA** | requiring two or more *different* factors. Two passwords aren't MFA |
| **Session** | server-side record that a user is logged in, found through an ID in a cookie |
| **Token** | a string that carries or points to proof of login |
| **Claim** | one statement inside a token, such as `"sub": "user-42"` |
| **Permission** | the right to do one action: `purchases:refund` |
| **Role** | a named bundle of permissions: `manager` |
| **Scope** | the limit on what an *app* may do on a user's behalf: `purchases:read` |
| **Identity provider (IdP)** | the system that performs the login: Google, Okta, Microsoft Entra ID |
| **SSO** (single sign-on) | log in once at the IdP, then use many apps |
| **Least privilege** | give only the access that's needed, and nothing more |

## Where credentials travel: headers

HTTP is [stateless](../web/http.md), so **every request carries its credentials**, in a [header](../web/headers.md). Not
in the URL (it gets logged) and usually not in the body.

```http
Authorization: <scheme> <credentials>
```

| Scheme | Example | Spec |
|--------|---------|------|
| Basic | `Authorization: Basic dXNlcjpwYXNz` (base64 of `user:pass`, HTTPS only!) | RFC 7617 |
| **Bearer** | `Authorization: Bearer eyJhbGciOi…` | [RFC 6750](https://www.rfc-editor.org/rfc/rfc6750.html) |
| API key | `X-API-Key: sk_live_…` (custom header) | convention |

## Authentication methods

| Method | How it proves identity | Good for | Main weakness |
|--------|------------------------|----------|---------------|
| **Password** | the user knows a secret | human logins, with MFA | reused, guessed and phished |
| **HTTP Basic** | username and password on every request, base64-encoded | quick internal tools, over HTTPS only | the password travels every time |
| **API key** | a long random secret per client | server-to-server calls | usually long-lived; identifies an app, not a person |
| **Session cookie** | a random ID that points to server-side state | websites | cross-site request forgery (CSRF) |
| **JWT bearer token** | a signed statement that the server can verify by itself | APIs, mobile apps, microservices | hard to cancel before it expires |
| **Opaque bearer token** | a random string looked up on each use | APIs that need instant cancellation | one lookup per request |
| **OAuth 2.0** | an authorization server issues limited tokens | letting an app act for a user | easy to configure wrongly |
| **OpenID Connect (OIDC)** | OAuth 2.0 plus a signed *ID token* | "Log in with Google", SSO | depends on the identity provider |
| **SAML 2.0** | signed XML statements from the company's IdP | enterprise SSO | complex; made for browsers |
| **Passkey (WebAuthn)** | a private key on the device signs a challenge | replacing passwords | account recovery needs planning |
| **One-time code** | a code from an app (TOTP), or by SMS or email | the second factor | can be phished; SMS is the weakest |
| **Mutual TLS (mTLS)** | both sides present certificates | service-to-service, banking | certificates must be issued and renewed |
| **Signed request (HMAC)** | a shared secret signs each request | webhooks; AWS signs its API calls this way | clocks must agree; fiddly to implement |

**Quick choice:** website → session cookie. Mobile app or public API → OAuth 2.0 / OIDC. Server to server → API key, client credentials or mTLS. Company customers → SSO through OIDC or SAML.

### OAuth 2.0 flows (grant types)

| Flow | Use it for | Status |
|------|------------|--------|
| **Authorization code + PKCE** | any app with a user: web, mobile, single-page | the default choice |
| **Client credentials** | a service acting as itself, with no user | recommended |
| **Device code** | TVs and command-line tools without a handy browser | recommended |
| **Refresh token** | getting a new access token without a new login | recommended, with rotation |
| **Implicit** | formerly single-page apps | don't use ([RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html)) |
| **Password** | formerly the vendor's own apps | don't use (RFC 9700) |

### Sessions or tokens?

```mermaid
sequenceDiagram
  participant B as Client
  participant S as API
  participant D as Session store
  Note over B,D: Session: the server remembers
  B->>S: log in
  S->>D: save session abc = Asha
  S-->>B: cookie abc
  B->>S: request + cookie abc
  S->>D: who is abc?
  D-->>S: Asha
  Note over B,D: Token: the proof travels with the request
  B->>S: log in
  S-->>B: signed token "I am Asha, valid 15 min"
  B->>S: request + token
  Note over S: check the signature, no lookup
```

| | Session cookie | Signed token (JWT) |
|-|----------------|--------------------|
| Lookup on each request | yes | no |
| Log someone out immediately | easy: delete the session | hard: it stays valid until it expires |
| Best for | websites on one domain | mobile apps, service-to-service calls |
| Main risk | cross-site request forgery; use `SameSite` cookies | theft of a long-lived token; keep the lifetime short |

For an ordinary website with one backend, **sessions are simpler and easier to secure**. Don't choose JWT just because it's popular.

### What's inside a JWT

Three parts separated by dots: `header.payload.signature`. The first two are only encoded, **not encrypted**, so anyone holding the token can read them:

```json
{"alg": "HS256", "typ": "JWT"}
{"sub": "user-42", "roles": ["box_office"], "exp": 1767225600}
```

The signature proves that nobody changed them. So never put secrets in a JWT, and always check the signature, the expiry (`exp`) and, where used, who it was meant for (`aud`).

```python
from datetime import datetime, timedelta, timezone
import jwt                                         # package: pyjwt

SECRET = settings.jwt_secret                       # 32+ random bytes, from the environment

def make_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "iat": now, "exp": now + timedelta(minutes=15)},
                      SECRET, algorithm="HS256")

def read_token(token: str) -> str:
    # Always state the accepted algorithms; never trust the one named in the token
    return jwt.decode(token, SECRET, algorithms=["HS256"])["sub"]     # raises if invalid or expired
```

**Short access token plus long refresh token** is the usual compromise. The access token is sent everywhere and lasts minutes. The refresh token is sent only to the login service, lasts days, and can be cancelled.

## Authorization models

| Model | Access is decided by | Example rule | Use it when |
|-------|----------------------|--------------|-------------|
| **RBAC** (role-based) | the user's **role** | box-office staff may refund tickets | jobs map neatly to permissions; start here |
| **ABAC** (attribute-based) | **attributes** of user, resource and context | promoters may change prices *of their own concerts, until tickets go on sale* | rules depend on data |
| **ReBAC** (relationship-based) | **relationships** between things | you may read a file if you can read its folder | sharing, as in Google Drive |
| **ACL** (access control list) | a **list on each resource** | `report.pdf`: Asha read, Ben write | few resources, individual sharing |
| **DAC** (discretionary) | the resource's **owner** | [Linux file permissions](../linux/permissions.md) | owners manage their own things |
| **MAC** (mandatory) | a **central policy** that owners can't change | only "secret" clearance reads secret files | military and other high-security systems |
| **Scopes** | what the **app** was granted | this app may read your calendar, not edit it | third-party apps (OAuth) |

Real systems combine them. A common mix is RBAC for the broad rule plus an **ownership check** for the record: "a user may edit only their own resources".
Forgetting that check causes the #1 entry of the [OWASP API Security Top 10](https://owasp.org/API-Security/), *Broken Object Level Authorization*.

### "Log in with Google" (OAuth 2.0 / OpenID Connect)

Your app never sees the user's Google password:

```mermaid
sequenceDiagram
  participant U as User's browser
  participant A as Your app
  participant G as Google
  U->>A: click "Log in with Google"
  A-->>U: redirect to Google (with state and PKCE challenge)
  U->>G: log in and agree
  G-->>U: redirect back with a one-time code
  U->>A: code
  A->>G: exchange code + PKCE verifier
  G-->>A: ID token (who) + access token (what)
  A-->>U: your own session starts
```

The browser only ever carries a short-lived code, and the tokens go directly between servers. OAuth is about *permission to access*; **OpenID Connect** adds the ID token that says *who* logged in.

### Checking the record, not just the role

The most common serious API flaw is checking that the user is logged in but not that **this record is theirs**:

```python
# ✘ Any logged-in user can read any invoice by changing the number
invoice = db.get(Invoice, invoice_id)

# ✔ The owner is part of the query, so there's nothing to forget
invoice = db.scalar(select(Invoice).where(Invoice.id == invoice_id, Invoice.customer_id == user.customer_id))
if invoice is None:
    raise HTTPException(404, "Invoice not found")
```

## In FastAPI: dependencies

Authentication and authorization checks are [dependencies](../fastapi/dependency-injection.md) that read a header and either
return the caller's identity or `raise HTTPException`:

```python
from fastapi import Cookie, Depends, HTTPException

def current_user(session: Annotated[str | None, Cookie()] = None) -> dict:            # authentication
    user = SESSIONS.get(session)                        # SESSIONS: random session ID → user, filled at login
    if user is None:
        raise HTTPException(401, "Please log in", headers={"WWW-Authenticate": "Cookie"})
    return user

def require_role(role: str):                                                          # authorization
    def checker(user: Annotated[dict, Depends(current_user)]) -> dict:
        if role not in user["roles"]:
            raise HTTPException(403, "Not allowed")
        return user
    return checker

@app.post("/purchases/{id}/refund")
def refund(id: int, user: Annotated[dict, Depends(require_role("box_office"))]): ...
```

FastAPI ships helpers that also document the scheme in [OpenAPI](../fastapi/openapi-swagger.md), which adds an "Authorize" button
to `/docs`: `OAuth2PasswordBearer`, `HTTPBearer`, `HTTPBasic`, `APIKeyHeader` ([FastAPI: Security](https://fastapi.tiangolo.com/tutorial/security/)).

> A plain `X-User-ID: 42` header **identifies** a caller but proves nothing, because anyone can
> type a number. Real systems use a secret (random session ID, API key) or a signed token.

## Storing passwords

Never store the password, and never store a plain fast hash such as SHA-256: a graphics card can try billions of those per second. Use an algorithm
**designed to be slow**, with a random salt for each user. Argon2id is a good default, and bcrypt is acceptable:

```python
from pwdlib import PasswordHash                    # package: pwdlib[argon2]

hasher = PasswordHash.recommended()
stored = hasher.hash("correct horse battery staple")
hasher.verify("correct horse battery staple", stored)     # True
```

Better still, use a login service or an existing library and don't store passwords at all.

## Attacks to defend against

| Attack | What happens | Defence |
|--------|--------------|---------|
| **Brute force** | many passwords tried on one account | rate limits, MFA |
| **Credential stuffing** | passwords leaked elsewhere are tried here | MFA; reject known-leaked passwords |
| **Phishing** | the user types their password into a fake site | passkeys, which only work on the real site |
| **Session fixation** | the attacker sets the session ID before login | issue a new session ID at login |
| **Session or token theft** | a stolen cookie or token is replayed | HTTPS, `HttpOnly` cookies, short lifetimes |
| **CSRF** | another site makes the browser send a logged-in request | `SameSite` cookies, CSRF tokens |
| **Broken object level authorization** | changing an ID in the URL shows someone else's data | check ownership on every query |
| **Privilege escalation** | a normal user reaches an admin function | deny by default; check on the server |

## Common mistakes

- **Hiding a button instead of checking on the server.** Anyone can send the request without your page.
- **Comparing secrets with `==`.** Use `secrets.compare_digest(a, b)`, which takes the same time wherever the difference is.
- **API keys stored as plain text.** Store a hash and show the key once. If the database leaks, the keys are still safe.
- **No limit on login attempts.** Add [rate limiting](rate-limiting.md) per account and per IP.

## Check yourself

??? question "A user's role is changed from admin to viewer, but they can still delete things for ten minutes. Why?"
    Their token still says `admin`, and nobody checks the database until it expires. Use short lifetimes, and look up the current role for dangerous actions.

??? question "Someone decodes your JWT and reads the user's email. Has your security been broken?"
    No, a JWT is readable by design. The signature stops people *changing* it, not reading it. Leave out anything private.

## Related
[Headers](../web/headers.md) · [Header parameters](../fastapi/header-parameters.md) · [Dependency injection](../fastapi/dependency-injection.md) · [Status codes](../web/status-codes.md) · [Rate limiting](rate-limiting.md)

## Sources
- [RFC 9110 §11 (HTTP Authentication), §15.5.2, §15.5.4](https://www.rfc-editor.org/rfc/rfc9110.html) · [RFC 6750 (Bearer tokens)](https://www.rfc-editor.org/rfc/rfc6750.html)
- MDN, [HTTP authentication](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Authentication) · [Authorization header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Authorization)
- FastAPI, [Security](https://fastapi.tiangolo.com/tutorial/security/) · [OWASP API Security Top 10](https://owasp.org/API-Security/)
