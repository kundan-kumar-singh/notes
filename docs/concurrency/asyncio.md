# `asyncio`: coroutines, the event loop & `await`

!!! abstract "Definition"
    **`asyncio`** is Python's library for **doing many waiting tasks at once on a single thread**, using `async` and `await`.

    - **Event loop:** decides which task runs next. **Coroutine:** a function that can pause. **`await`:** the point where it pauses.
    - **Good for:** thousands of network waits. **Never** put a blocking call inside it.

??? quote "Official wording"
    "asyncio is a library to write **concurrent** code using the **async/await** syntax."
    ([Python docs: asyncio](https://docs.python.org/3/library/asyncio.html))

??? quote "Official wording: Event loop"
    "The event loop is the core of every asyncio application. Event loops run asynchronous tasks and
    callbacks, perform network IO operations, and run subprocesses." ([Event loop](https://docs.python.org/3/library/asyncio-eventloop.html))

asyncio gives you concurrency on **one thread**. Each task explicitly says "I'm waiting, run something else"
(`await`), and the **event loop** switches between tasks at those points. This is *cooperative* multitasking.
[Threads](threading.md), by contrast, are switched by the OS at any moment (*preemptive*).

!!! tip "In plain words"
    One waiter serves many tables. They take an order, hand it to the kitchen and go straight to the next table instead of standing and waiting. `await` is the moment they walk away. If the waiter stops to cook a meal themselves, every table waits.

```mermaid
sequenceDiagram
  participant L as Event loop
  participant A as Task A
  participant B as Task B
  participant N as Network
  L->>A: run
  A->>N: send request
  A-->>L: await: I'm waiting
  L->>B: run
  B->>N: send request
  B-->>L: await: I'm waiting
  N-->>L: answer for A
  L->>A: continue from the await
  A-->>L: finished
  N-->>L: answer for B
  L->>B: continue from the await
```

## Vocabulary

| Term | Meaning |
|------|---------|
| **coroutine function** | `async def f(): …`; calling `f()` does **not** run it, it returns a coroutine object |
| **coroutine** | the object returned by `f()`; it runs only when awaited or scheduled |
| **awaitable** | "An object that can be used in an `await` expression": coroutines, Tasks, Futures |
| **`await x`** | pause *this* coroutine until `x` is done, and let the loop run others meanwhile |
| **Task** | a coroutine scheduled on the loop (`asyncio.create_task(coro)`) that runs concurrently |
| **event loop** | the scheduler that runs ready tasks and wakes waiting ones when their I/O is ready |
| **`asyncio.run(main())`** | create a loop, run `main()` to completion, close the loop (the program's entry point) |

**The most common beginner surprise:** `await` by itself doesn't make things concurrent.

```python
await fetch("a", 1)        # wait 1 s
await fetch("b", 1)        # then wait another 1 s: 2 s in total

await asyncio.gather(fetch("a", 1), fetch("b", 1))      # both at once: 1 s
```

Two awaits in a row mean "do this, *then* that", as in normal code. You have to say when things may overlap, with `gather`, a `TaskGroup` or `create_task`.

## Running things concurrently

```python
import asyncio, time

async def fetch(name, seconds):
    await asyncio.sleep(seconds)          # non-blocking wait
    return name

async def main():
    t0 = time.perf_counter()
    a, b, c = await asyncio.gather(fetch("a", 1), fetch("b", 1), fetch("c", 1))
    print(a, b, c, round(time.perf_counter() - t0, 2))   # ~1.0 s, not 3

asyncio.run(main())
```

> `asyncio.gather(*aws, return_exceptions=False)`: "Run awaitable objects in the *aws* sequence concurrently."
> Results come back **in the order passed**. "If *return_exceptions* is `False` (default), the first raised exception is
> immediately propagated to the task that awaits on `gather()`." Pass `return_exceptions=True` to get exceptions as values.

Building the list dynamically uses [unpacking](../python/unpacking-comprehensions.md):
```python
tasks = [fetch(n, 1) for n in names]
results = await asyncio.gather(*tasks)         # * spreads the list into arguments
```

Python 3.11+ also has **`asyncio.TaskGroup`**: structured concurrency that cancels the remaining tasks if one fails.
```python
async with asyncio.TaskGroup() as tg:
    t1 = tg.create_task(fetch("a", 1))
    t2 = tg.create_task(fetch("b", 2))
print(t1.result(), t2.result())
```

```mermaid
flowchart TD
  A{One of several tasks fails.<br/>What should happen?} -- "stop the others, report it" --> T["TaskGroup<br/>a good default"]
  A -- "let the others finish,<br/>collect the errors" --> G["gather(..., return_exceptions=True)"]
  A -- "handle each as it finishes" --> C["asyncio.as_completed"]
```

### The functions you'll need

| Function | What it does |
|----------|--------------|
| `asyncio.run(main())` | start the loop, run, close |
| `asyncio.create_task(c)` | start in the background; keep a reference |
| `asyncio.gather(*cs)` | run all, results in order |
| `asyncio.TaskGroup()` | run all; if one fails, cancel the rest (3.11+) |
| `asyncio.as_completed(cs)` | handle each as it finishes |
| `asyncio.wait(tasks, return_when=…)` | wait for the first, or for all |
| `asyncio.timeout(5)` / `wait_for(c, 5)` | give up after 5 seconds |
| `asyncio.sleep(1)` | pause without blocking; `sleep(0)` just lets others run |
| `asyncio.shield(c)` | protect it from the caller's cancellation |
| `asyncio.to_thread(f)` | run blocking code in a thread |
| `task.cancel()` | ask a task to stop at its next `await` |

| Tool | Use |
|------|-----|
| `Lock`, `Semaphore`, `Event`, `Condition`, `Barrier` | like the ones in `threading`, but used with `async with` or `await` |
| `Queue`, `PriorityQueue`, `LifoQueue` | pass work between tasks |
| `async for` / `async with` | loop over / open something that has to wait |

### Limits and timeouts

Because starting tasks is so cheap, it's easy to fire 10,000 requests at a service by accident. A **semaphore** limits how many run at once, and `asyncio.timeout` (Python 3.11+) stops waiting for ever:

```python
import asyncio, httpx

async def fetch_all(urls: list[str], limit: int = 20):
    gate = asyncio.Semaphore(limit)

    async def one(client, url):
        async with gate:                       # at most `limit` past this line
            async with asyncio.timeout(10):    # give up after 10 s
                r = await client.get(url)
                return r.status_code

    async with httpx.AsyncClient() as client:
        return await asyncio.gather(*(one(client, u) for u in urls), return_exceptions=True)
```

## The one rule: never block the event loop
Everything runs on **one thread**. A blocking call such as `time.sleep`, `requests.get`, a sync DB driver or a heavy
computation freezes **every** task. [`examples/concurrency/c5_asyncio_basics.py`](../examples.md#c5_asyncio_basics):
```
['a (1s)', 'b (1s)', 'c (1s)'] 1.00s  <- concurrent (await asyncio.sleep)
['a (1s)', 'b (1s)', 'c (1s)'] 3.01s  <- time.sleep blocked the loop
```
> "Blocking code, whether CPU-bound or I/O-bound, should not be called directly from the event loop thread."
> ([Developing with asyncio](https://docs.python.org/3/library/asyncio-dev.html))

The fix is on the next page: [Running blocking code from asyncio](asyncio-executors.md).

**Finding the blocker.** Run with `asyncio.run(main(), debug=True)` or set `PYTHONASYNCIODEBUG=1`. asyncio then logs any step that holds the loop for more than 100 ms, naming the code responsible.

## asyncio vs threads vs processes

| | asyncio | threads | processes |
|---|---------|---------|-----------|
| Switching | at `await` (cooperative) | anywhere (OS) | anywhere (OS) |
| Scale | 10k+ concurrent connections are cheap | hundreds | ≈ number of cores |
| Needs async libraries | **yes** (`httpx`, `asyncpg`, `aiofiles`) | no | no |
| Best for | many concurrent network waits | blocking I/O libraries | CPU-bound work |

### Fewer races, but not none

Between two `await`s nothing else on the loop can run, so `counter += 1` is safe. But an `await` in the middle opens the door again:

```python
async def withdraw(amount):
    if account.balance >= amount:          # check
        await audit_log(amount)            # ← another task can run here and also pass the check
        account.balance -= amount          # act on an outdated check
```

Use `async with asyncio.Lock():` around the check and the change, or for real money, a database transaction.

## Why this matters for FastAPI
FastAPI runs on an [ASGI](../fastapi/asgi-uvicorn.md) server ([Uvicorn](../fastapi/asgi-uvicorn.md)) that uses an
asyncio event loop:

- `async def` endpoint → runs **on the event loop**. Only `await` non-blocking libraries inside it.
- plain `def` endpoint → FastAPI runs it **in a thread pool**, so blocking code is fine there.

Calling `time.sleep` or `requests` inside an `async def` endpoint stalls every request on that worker.

## Common mistakes

- **Forgetting `await`.** `fetch("a", 1)` on its own does nothing, and Python warns `coroutine 'fetch' was never awaited`.
- **Losing a task.** The loop keeps only a weak reference to a task made with `create_task`, so it may disappear half-finished. Keep it in a variable or a set, or use a `TaskGroup`.
- **Catching `CancelledError` and carrying on.** Clean up if you must, then re-raise it, or timeouts and shutdown stop working.

## Check yourself

??? question "Does `async def` make a function faster?"
    No. One call takes just as long. What improves is how many calls can be waiting at the same time.

??? question "You have 5 database calls and each needs the previous result. Will `gather` help?"
    No. They depend on each other, so they have to run in order. Only independent waits can overlap.

## Related
[Running blocking code from asyncio](asyncio-executors.md) · [concurrent.futures](concurrent-futures.md) · [threading](threading.md) · [ASGI & Uvicorn](../fastapi/asgi-uvicorn.md) · [Background tasks](../design/background-tasks.md)

## Sources
- Python docs: [asyncio](https://docs.python.org/3/library/asyncio.html) · [Coroutines and Tasks](https://docs.python.org/3/library/asyncio-task.html) · [Event loop](https://docs.python.org/3/library/asyncio-eventloop.html) · [Developing with asyncio](https://docs.python.org/3/library/asyncio-dev.html)
- Python docs: [Glossary: awaitable, coroutine](https://docs.python.org/3/glossary.html#term-awaitable)
- [PEP 492: Coroutines with async and await syntax](https://peps.python.org/pep-0492/)
- FastAPI: [Concurrency and async / await](https://fastapi.tiangolo.com/async/)
