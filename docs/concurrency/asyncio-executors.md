# Running blocking code from asyncio: `to_thread` & `run_in_executor`

!!! abstract "Definition"
    An **executor** lets async code **hand a blocking function to another thread or process and await the result**, so the event loop stays free.

    - **`await asyncio.to_thread(f, x)`**: the simple choice for blocking I/O.
    - **`await loop.run_in_executor(pool, f, x)`**: your own pool. Use a **process** pool for heavy calculation.

??? quote "Official wording: asyncio.to_thread"
    "Asynchronously run function *func* in a separate thread." It "is primarily intended to be
    used for executing I/O-bound functions/methods that would otherwise block the event loop if they were run in the main
    thread." ([Coroutines and Tasks](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread))

??? quote "Official wording: loop.run_in_executor"
    "Arrange for *func* to be called in the specified executor." "The *executor* argument
    should be an `concurrent.futures.Executor` instance. The default executor is used if *executor* is `None`."
    ([Event loop](https://docs.python.org/3/library/asyncio-eventloop.html#asyncio.loop.run_in_executor))

Real programs mix async code with **sync libraries**: `requests`, `boto3`, `psycopg` (sync mode), pandas, or a CPU-heavy
function. These tools hand that work to a pool so that the [event loop](asyncio.md) stays free.

!!! tip "In plain words"
    The waiter can't cook, so they pass the ticket to someone in the kitchen and keep serving. `to_thread` hands it to any free cook. `run_in_executor` lets you choose which kitchen.

```mermaid
sequenceDiagram
  participant C as Your coroutine
  participant L as Event loop
  participant T as Worker thread
  C->>T: to_thread(blocking_io)
  C-->>L: await: carry on without me
  Note over L: serves other tasks
  Note over T: blocked for 1 s,<br/>and nobody minds
  T-->>L: the result is ready
  L->>C: continue with the result
```

## Three levels of control

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

async def main():
    loop = asyncio.get_running_loop()     # the loop that is running this coroutine

    # 1. Simplest: the loop's default thread pool
    r = await asyncio.to_thread(blocking_io, "a")

    # 2. Your own thread pool: you decide the size (e.g. at most 2 calls to a rate-limited API)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = await asyncio.gather(*(loop.run_in_executor(pool, blocking_io, n) for n in "abcd"))

    # 3. CPU-bound: a process pool, so the GIL is not a bottleneck
    with ProcessPoolExecutor() as pool:
        primes = await loop.run_in_executor(pool, count_primes, 0, 100_000)

asyncio.run(main())
```

Output of [`examples/concurrency/c6_asyncio_executors.py`](../examples.md#c6_asyncio_executors):
```
['a done', 'b done', 'c done'] 1.01s                    ← to_thread, 3 in parallel
['a done', 'b done', 'c done', 'd done'] 2.01s (4 jobs, 2 workers)
primes: 17984
```

| Tool | Pool | Control | Keyword args |
|------|------|---------|--------------|
| `asyncio.to_thread(f, *a, **kw)` | default thread pool | none | yes |
| `loop.run_in_executor(None, f, *a)` | default thread pool | none | no (use `functools.partial`) |
| `loop.run_in_executor(my_pool, f, *a)` | **yours** (threads or processes) | size, lifetime, naming | no (use `functools.partial`) |

```mermaid
flowchart TD
  A{Is there a good async<br/>version of the library?} -- yes --> N["Use it: no threads needed"]
  A -- no --> B{Waiting or calculating?}
  B -- calculating --> P["run_in_executor with a<br/>ProcessPoolExecutor"]
  B -- waiting --> C{Need to limit how many<br/>run at once?}
  C -- no --> T[asyncio.to_thread]
  C -- yes --> Q["run_in_executor with your own<br/>ThreadPoolExecutor"]
```

| Blocking code | Do this | Or use an async library |
|---------------|---------|--------------------------|
| `requests.get` | `to_thread` | `httpx.AsyncClient`, `aiohttp` |
| `time.sleep` | — | `asyncio.sleep` |
| `psycopg` (sync), `sqlite3` | `to_thread` | `psycopg` async, `asyncpg`, `aiosqlite` |
| `boto3` | `to_thread` | `aioboto3` |
| reading files | `to_thread` | `aiofiles` (uses threads inside) |
| `subprocess.run` | `to_thread` | `asyncio.create_subprocess_exec` |
| pandas, image work, pure-Python maths | process pool | none |

## Why control the pool?
- **Rate limits / back-pressure**: `max_workers=2` means at most two concurrent calls to a fragile upstream API.
- **Isolation**: a slow dependency gets its own pool and can't starve the others.
- **CPU work** needs a `ProcessPoolExecutor`, and `to_thread` cannot give you one.
- **Predictable shutdown**: `with` waits for in-flight work.

## Mental model: who runs what?
```
main thread ── event loop ──┬── coroutine A (await …)        ← cooperative, one at a time
                            ├── coroutine B (await …)
                            └── awaits Future ◄── worker thread / process runs blocking_io()
```
The event loop doesn't run the blocking function itself. It **coordinates**: it hands the function to an executor,
gets a Future back, and resumes your coroutine when the Future completes.

## Cancelling doesn't stop the thread

This surprises almost everyone. A timeout stops you *waiting*; the function carries on in the background:

```python
async def main():
    try:
        async with asyncio.timeout(1):
            await asyncio.to_thread(slow_report)       # takes 60 s
    except TimeoutError:
        print("gave up waiting")                       # but slow_report is still running
```

Python has no safe way to kill a thread. If this happens repeatedly, all threads in the pool fill up with forgotten work and new calls queue behind them. So give the blocking call **its own timeout** (`requests.get(url, timeout=5)`), which really does end it.

## FastAPI connection
- In `async def` endpoints, wrap blocking calls: `data = await asyncio.to_thread(s3.get_object, Bucket=b, Key=k)`.
- Or declare the endpoint with plain `def`, and FastAPI runs it in its thread pool for you.

Create a pool **once**, not on every request. Starting processes takes a noticeable fraction of a second each time:

```python
from concurrent.futures import ProcessPoolExecutor
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    with ProcessPoolExecutor(max_workers=2) as pool:
        app.state.cpu_pool = pool
        yield

app = FastAPI(lifespan=lifespan)

@app.post("/primes")
async def primes(n: int, request: Request):
    loop = asyncio.get_running_loop()
    return {"count": await loop.run_in_executor(request.app.state.cpu_pool, count_primes, 0, n)}
```

For jobs longer than a few seconds, a [queue with separate workers](../design/background-tasks.md) is better than holding the request open.

**Going the other way:** to run a coroutine from a worker thread, use `asyncio.run_coroutine_threadsafe(coro, loop)`. asyncio objects aren't thread-safe, so don't touch them directly from another thread.

## Check yourself

??? question "You use `to_thread` for a pure-Python calculation. The loop stays responsive, but it isn't any faster. Why?"
    The thread still needs the GIL, so there's no parallel speed-up. The loop only gets its turns because Python switches threads. Use a process pool.

??? question "50 requests each call `to_thread` on a machine with 4 cores. How many run at once?"
    The default pool has min(32, cores + 4) threads, so 8 here. The other 42 wait. Use your own larger pool if they're all waiting on I/O.

## Related
[asyncio](asyncio.md) · [concurrent.futures](concurrent-futures.md) · [The GIL](gil.md) · [Rate limiting](../design/rate-limiting.md) · [ASGI & Uvicorn](../fastapi/asgi-uvicorn.md)

## Sources
- Python docs: [`asyncio.to_thread`](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread) · [`loop.run_in_executor`](https://docs.python.org/3/library/asyncio-eventloop.html#asyncio.loop.run_in_executor) · [Developing with asyncio: running blocking code](https://docs.python.org/3/library/asyncio-dev.html)
- FastAPI: [Concurrency and async / await](https://fastapi.tiangolo.com/async/)
