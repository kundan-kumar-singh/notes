# ASGI & Uvicorn: the Server Under FastAPI

!!! abstract "Definition"
    - **ASGI** (Asynchronous Server Gateway Interface) is the **standard way a Python web server talks to an async web app**.
    - **Uvicorn** is a **web server that speaks ASGI**: it accepts connections, parses HTTP and calls your app.
    - **FastAPI** is the app it calls. It needs a server such as Uvicorn to be reachable.

A Python web app has **two layers**:

```
client ──HTTP──▶ [ web server: Uvicorn ] ──ASGI call──▶ [ framework/app: FastAPI ] ──▶ your function
                  sockets, HTTP parsing,                 routing, validation,
                  connections, workers                   serialization, docs
```

!!! tip "In plain words"
    Uvicorn is the waiter: it deals with the customers and carries messages. FastAPI is the kitchen manager: it reads the order, rejects impossible ones and passes the rest to the right cook. Your function is the cook. ASGI is the format of the order slip.

```mermaid
sequenceDiagram
  participant C as Client
  participant U as Uvicorn
  participant F as FastAPI
  participant Y as Your function
  C->>U: raw HTTP bytes over TCP
  Note over U: parse into a scope dict
  U->>F: app(scope, receive, send)
  Note over F: find the route, validate input
  F->>Y: get_concert(42)
  Y-->>F: dict or model
  Note over F: filter, turn into JSON
  F-->>U: response.start, response.body
  U-->>C: HTTP response bytes
```

Splitting the job in two means you can change the server without touching your app, and test the app without any server (FastAPI's `TestClient` calls it directly).

## WSGI → ASGI

- **WSGI** ([PEP 3333](https://peps.python.org/pep-3333/), 2003/2010) is the classic interface between Python web servers and
  *synchronous* apps (Flask, Django): one callable that takes a request and returns a response.
- **ASGI** (Asynchronous Server Gateway Interface) is its async successor:

??? quote "Official wording"
    "ASGI is a spiritual successor to WSGI … ASGI is structured as a single, asynchronous callable. It
    takes a `scope`, which is a `dict` containing details about the specific connection, `send`, an asynchronous callable,
    that lets the application send event messages to the client, and `receive`, an asynchronous callable which lets the
    application receive event messages from the client." ([ASGI docs: Introduction](https://asgi.readthedocs.io/en/latest/introduction.html))

```python
async def app(scope, receive, send):      # the whole ASGI contract
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-type", b"text/plain")]})
    await send({"type": "http.response.body", "body": b"hello"})
```

Why it was needed: WSGI's "single, synchronous callable … doesn't allow for long-lived connections, like you get
with long-poll HTTP or WebSocket connections." ASGI supports HTTP, WebSockets and lifespan events, and lets one
process handle many concurrent requests with `async`/`await`.

A FastAPI `app` object **is** an ASGI application.

| | WSGI | ASGI |
|-|------|------|
| Style | synchronous: one request per thread | asynchronous: many requests per thread |
| WebSockets | no | yes |
| Frameworks | Flask, Django (classic) | FastAPI, Starlette, Django (async) |
| Servers | Gunicorn, uWSGI, Waitress | Uvicorn, Hypercorn, Granian, Daphne |

ASGI has three `scope["type"]` values: **`http`** (one request), **`websocket`** (one open connection) and **`lifespan`** (startup and shutdown).

### One waiter, many tables

Most API time is spent **waiting** for a database or another service. A synchronous worker stands still during that wait. An async one serves someone else:

<figure class="chart" markdown="0">
<svg viewBox="0 0 720 274" role="img" aria-label="Three requests take 12 seconds with a sync worker and 6 seconds with an async worker">
<text x="0" y="26" text-anchor="start" class="h">One sync worker</text>
<text x="0" y="54" text-anchor="start">request A</text>
<line x1="190" x2="706" y1="63" y2="63" class="grid"/>
<rect x="190.0" y="36" width="41.0" height="24" rx="3" class="a"/>
<text x="210.5" y="53" text-anchor="middle" class="on at">work</text>
<rect x="233.0" y="36" width="127.0" height="24" rx="3" class="w"/>
<text x="296.5" y="53" text-anchor="middle" class="on wt">waiting</text>
<text x="0" y="85" text-anchor="start">request B</text>
<line x1="190" x2="706" y1="94" y2="94" class="grid"/>
<rect x="362.0" y="67" width="41.0" height="24" rx="3" class="a"/>
<text x="382.5" y="84" text-anchor="middle" class="on at">work</text>
<rect x="405.0" y="67" width="127.0" height="24" rx="3" class="w"/>
<text x="468.5" y="84" text-anchor="middle" class="on wt">waiting</text>
<text x="0" y="116" text-anchor="start">request C</text>
<line x1="190" x2="706" y1="125" y2="125" class="grid"/>
<rect x="534.0" y="98" width="41.0" height="24" rx="3" class="a"/>
<text x="554.5" y="115" text-anchor="middle" class="on at">work</text>
<rect x="577.0" y="98" width="127.0" height="24" rx="3" class="w"/>
<text x="640.5" y="115" text-anchor="middle" class="on wt">waiting</text>
<text x="0" y="145" text-anchor="start" class="h">One async worker</text>
<text x="0" y="173" text-anchor="start">request A</text>
<line x1="190" x2="706" y1="182" y2="182" class="grid"/>
<rect x="190.0" y="155" width="41.0" height="24" rx="3" class="a"/>
<text x="210.5" y="172" text-anchor="middle" class="on at">work</text>
<rect x="233.0" y="155" width="127.0" height="24" rx="3" class="w"/>
<text x="296.5" y="172" text-anchor="middle" class="on wt">waiting</text>
<text x="0" y="204" text-anchor="start">request B</text>
<line x1="190" x2="706" y1="213" y2="213" class="grid"/>
<rect x="233.0" y="186" width="41.0" height="24" rx="3" class="a"/>
<text x="253.5" y="203" text-anchor="middle" class="on at">work</text>
<rect x="276.0" y="186" width="127.0" height="24" rx="3" class="w"/>
<text x="339.5" y="203" text-anchor="middle" class="on wt">waiting</text>
<text x="0" y="235" text-anchor="start">request C</text>
<line x1="190" x2="706" y1="244" y2="244" class="grid"/>
<rect x="276.0" y="217" width="41.0" height="24" rx="3" class="a"/>
<text x="296.5" y="234" text-anchor="middle" class="on at">work</text>
<rect x="319.0" y="217" width="127.0" height="24" rx="3" class="w"/>
<text x="382.5" y="234" text-anchor="middle" class="on wt">waiting</text>
<text x="190.0" y="266" text-anchor="middle" class="s">0</text>
<text x="233.0" y="266" text-anchor="middle" class="s">1</text>
<text x="276.0" y="266" text-anchor="middle" class="s">2</text>
<text x="319.0" y="266" text-anchor="middle" class="s">3</text>
<text x="362.0" y="266" text-anchor="middle" class="s">4</text>
<text x="405.0" y="266" text-anchor="middle" class="s">5</text>
<text x="448.0" y="266" text-anchor="middle" class="s">6</text>
<text x="491.0" y="266" text-anchor="middle" class="s">7</text>
<text x="534.0" y="266" text-anchor="middle" class="s">8</text>
<text x="577.0" y="266" text-anchor="middle" class="s">9</text>
<text x="620.0" y="266" text-anchor="middle" class="s">10</text>
<text x="663.0" y="266" text-anchor="middle" class="s">11</text>
<text x="706.0" y="266" text-anchor="middle" class="s">12</text>
<text x="0" y="266" text-anchor="start" class="s">time (seconds)</text>
</svg>
<figcaption>Three requests, each with 1 s of work and 3 s of waiting for a database.</figcaption>
</figure>

Same work, about 12 seconds against about 6. Async doesn't make any single request faster. It stops waiting time from being wasted.

## Uvicorn

??? quote "Official wording"
    "Uvicorn is an ASGI web server implementation for Python." It "currently supports HTTP/1.1, HTTP/2
    and WebSockets." ([Uvicorn](https://uvicorn.dev))

Uvicorn opens the socket on a [host and port](../web/client-server-localhost.md), parses raw [HTTP](../web/http.md),
calls your ASGI app, and writes the response back. Alternatives: Hypercorn, Granian, Daphne.

## Running it

| Command | Reload | Listens on | Use |
|---------|--------|------------|-----|
| `fastapi dev main.py` | **on** | `127.0.0.1:8000` | development |
| `fastapi run main.py` | off | `0.0.0.0:8000` | production / containers |
| `uvicorn main:app --reload` | on | `127.0.0.1:8000` | the same thing, called directly (`module:variable`) |
| `uvicorn main:app --workers 4` | off | | several processes for more throughput |

The `fastapi` CLI is a thin wrapper that starts Uvicorn ([FastAPI CLI](https://fastapi.tiangolo.com/fastapi-cli/)).
Auto-reload "is resource-intensive and could be less stable … You should only use it for development."

**Consequence of reload:** every save restarts the process, so **in-memory data (a dict used as a fake database) is lost**.

| Uvicorn option | Meaning |
|----------------|---------|
| `--host`, `--port` | where to listen |
| `--reload` | restart when code changes; development only |
| `--workers 4` | number of processes; can't be combined with `--reload` |
| `--log-level info` | how much to log |
| `--proxy-headers`, `--forwarded-allow-ips` | trust `X-Forwarded-*` from these proxies |
| `--root-path /api` | the app sits behind a proxy under this path |
| `--limit-concurrency 100` | answer 503 above this many connections or tasks |
| `--timeout-keep-alive 5` | seconds before closing an idle connection |

### Workers in production

One Uvicorn process uses about one CPU core for Python code. To use more cores, run more processes:

```mermaid
flowchart LR
  C[Clients] --> N["nginx or load balancer<br/>HTTPS ends here"]
  N --> M[Uvicorn main process]
  M --> W1["Worker 1<br/>own memory"]
  M --> W2["Worker 2<br/>own memory"]
  M --> W3["Worker 3<br/>own memory"]
  W1 --> DB[(Shared database or Redis)]
  W2 --> DB
  W3 --> DB
```

- Start with **one worker per core**, then measure. In Kubernetes and similar platforms, run one worker per container and let the platform add containers.
- **Workers share nothing.** A cache, counter or login kept in a Python variable exists separately in each one.
- Each worker opens its own database connections. Four workers with a pool of 10 can use 40, so check the database's limit.

### Startup and shutdown

Use a `lifespan` function to open things once per worker (models, connection pools) and close them cleanly:

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
import httpx

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=10)   # before the first request
    yield
    await app.state.http.aclose()                    # when the server is stopping

app = FastAPI(lifespan=lifespan)

@app.get("/status")
async def status(request: Request):
    r = await request.app.state.http.get("https://example.com")
    return {"upstream": r.status_code}
```

## Sync vs async path operations

```python
@app.get("/a")
def a(): ...          # plain def: FastAPI runs it in a thread pool, so blocking I/O is OK here

@app.get("/b")
async def b(): ...    # async def: runs on the event loop, so only await non-blocking I/O inside
```

Rule of thumb from the [FastAPI docs on async](https://fastapi.tiangolo.com/async/): use `async def` only if you `await`
async libraries inside. Otherwise use `def`. A blocking call inside `async def` stalls *every* request.

```mermaid
flowchart TD
  A{Does the function<br/>wait for something?} -- "no, it's quick" --> D["def or async def<br/>both fine"]
  A -- yes --> B{Is the library async?<br/>do you await it?}
  B -- "yes: httpx.AsyncClient, asyncpg" --> AS[async def + await]
  B -- "no: requests, boto3, psycopg2" --> DF["def<br/>runs in a thread"]
  A -- "no, heavy calculation" --> PP["a process pool or<br/>a background worker"]
```

**The mistake that takes a site down:**

```python
@app.get("/bad")
async def bad():
    time.sleep(5)          # freezes this worker: nobody is served for 5 s

@app.get("/good")
def good():
    time.sleep(5)          # runs in a thread: others are still served
```

It works perfectly when you test alone. It only hurts once several people arrive together.

## Check yourself

??? question "Your endpoint is `async def` and calls `requests.get(...)`. What happens under load?"
    Each call blocks the event loop, so requests are handled one at a time. Change it to plain `def`, or keep `async def` and `await` an async client.

??? question "Data stored in a dict disappears whenever you save the file. Why?"
    `--reload` restarts the process, and memory goes with it. Use a database, even SQLite, for anything you want to keep.

## Related
[FastAPI](fastapi.md) · [Client, server & localhost](../web/client-server-localhost.md) · [HTTP](../web/http.md) · [Background tasks](../design/background-tasks.md) · [asyncio](../concurrency/asyncio.md) · [Running blocking code](../concurrency/asyncio-executors.md) · [Signals & graceful shutdown](../linux/jobs-signals.md) · [Processes & ports](../linux/processes.md)

## Sources
- [ASGI specification: Introduction](https://asgi.readthedocs.io/en/latest/introduction.html)
- [Uvicorn documentation](https://uvicorn.dev)
- [PEP 3333: WSGI](https://peps.python.org/pep-3333/)
- FastAPI, [CLI](https://fastapi.tiangolo.com/fastapi-cli/) · [Concurrency and async/await](https://fastapi.tiangolo.com/async/)
