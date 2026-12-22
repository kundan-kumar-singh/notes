# `concurrent.futures`: pool executors & futures

!!! abstract "Definition"
    **`concurrent.futures`** runs functions in a **pool of reusable threads or processes** and gives you a **Future** for each one.

    - **Executor:** the pool. **Future:** a ticket for a result that isn't ready yet.
    - **`map`** gives results in input order. **`submit` + `as_completed`** gives them as they finish.

??? quote "Official wording"
    "The `concurrent.futures` module provides a high-level interface for asynchronously executing callables."
    ([Python docs: concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html))

??? quote "Official wording: Future"
    "The `Future` class encapsulates the asynchronous execution of a callable." It represents a result that
    will exist later.

An **executor** manages a **pool** of reusable workers, so you don't start a thread or process per task:

| Executor | Workers | Use for | Default `max_workers` |
|----------|---------|---------|-----------------------|
| `ThreadPoolExecutor` | threads | I/O-bound | `min(32, (os.process_cpu_count() or 1) + 4)` (3.13+) |
| `ProcessPoolExecutor` | processes | CPU-bound | `os.process_cpu_count()` |

Both have the same interface, so switching between threads and processes is often a one-word change.

!!! tip "In plain words"
    A pool is a team of workers behind a counter. `submit` hands over a job and gives you a ticket (a Future). You can check the ticket, wait for it, or ask to be told as each job is finished.

```mermaid
flowchart LR
  J["jobs waiting<br/>D, E, F"] --> W
  subgraph W["Pool with max_workers=3"]
    W1["worker 1: A"]
    W2["worker 2: B"]
    W3["worker 3: C"]
  end
  W --> F["Futures<br/>hold results or errors"]
```

Reusing three workers for six jobs avoids starting six threads, and the limit protects whatever you're calling.

## `map`: like built-in `map`, but concurrent

```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=3) as ex:             # 'with' waits for all and shuts down
    for result in ex.map(call_service, names, seconds):   # results in INPUT order
        print(result)
```

All jobs are submitted immediately, but an exception appears only **when you reach that result**. If you never loop over the results, you never hear about the error.

## `submit` → `Future`

> `submit(fn, /, *args, **kwargs)` "Schedules the callable, *fn*, to be executed as `fn(*args, **kwargs)` and returns a
> `Future` object representing the execution of the callable."

| Future method | Meaning |
|---------------|---------|
| `done()` | finished or cancelled? (never blocks) |
| `result(timeout=None)` | wait, then return the value, **or re-raise the exception** raised in the worker |
| `exception()` | the exception, if any |
| `cancel()` | cancel it if it has not started yet |
| `add_done_callback(fn)` | run `fn(future)` when it finishes |

```mermaid
stateDiagram-v2
  [*] --> Pending: submit()
  Pending --> Running: a worker is free
  Pending --> Cancelled: cancel()
  Running --> Finished: returned a value
  Running --> Failed: raised an exception
  Finished --> [*]: result() returns it
  Failed --> [*]: result() raises it
  Cancelled --> [*]
```

`cancel()` works only while the job is still pending. A thread that's already running can't be stopped from outside, so give slow calls a timeout of their own.

| Future state | Meaning | `done()` |
|--------------|---------|:--------:|
| pending | waiting for a free worker; can be cancelled | no |
| running | being worked on; can't be cancelled | no |
| finished | has a result **or** an exception | yes |
| cancelled | never ran | yes |

| Helper or error | Meaning |
|-----------------|---------|
| `wait(fs, return_when=…)` | wait for `ALL_COMPLETED`, `FIRST_COMPLETED` or `FIRST_EXCEPTION`; returns `(done, not_done)` |
| `as_completed(fs, timeout=…)` | yield each one as it finishes |
| `ex.shutdown(cancel_futures=True)` | drop the jobs that haven't started |
| `TimeoutError` | `result(timeout=…)` gave up; the job itself keeps running |
| `CancelledError` | you asked for the result of a cancelled job |
| `BrokenProcessPool` | a worker process died |
| `InterpreterPoolExecutor` | Python 3.14+: threads that each have their own interpreter and GIL |

## `as_completed`: handle results as soon as each one is ready

> "Returns an iterator over the `Future` instances … that yields futures as they complete (finished or cancelled futures)."

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

with ThreadPoolExecutor() as ex:
    futures = {ex.submit(call_service, n, s): n for n, s in jobs}   # future → label
    for fut in as_completed(futures):
        name = futures[fut]
        try:
            print(name, fut.result())
        except Exception as e:                  # one failure doesn't stop the others
            print(name, "failed:", e)
```

Run [`examples/concurrency/c4_pool_executors.py`](../examples.md#c4_pool_executors) to see the two orderings:
```
map        -> customer ok after 1.5s      ← input order
map        -> weather ok after 0.5s
map        -> prediction ok after 1.0s
submitted; done yet? False
completed  -> weather ok after 0.5s       ← completion order
completed  -> prediction ok after 1.0s
completed  -> customer ok after 1.5s
```

## Worked example: checking many URLs

It's bounded, has timeouts, and one failure doesn't stop the rest:

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx

def check(client: httpx.Client, url: str) -> int:
    return client.get(url).status_code

def check_all(urls: list[str], workers: int = 10) -> dict[str, int | str]:
    results = {}
    with httpx.Client(timeout=5, follow_redirects=True) as client, \
         ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(check, client, u): u for u in urls}
        for n, fut in enumerate(as_completed(futures), start=1):
            url = futures[fut]
            try:
                results[url] = fut.result()
            except httpx.HTTPError as e:
                results[url] = f"{type(e).__name__}"
            print(f"{n}/{len(urls)} done", end="\r")
    return results
```

The `with` order matters: the pool closes first, waiting for its threads, and only then the client they were using.

## `map` vs `submit`

| | `map` | `submit` + `as_completed` |
|---|-------|---------------------------|
| Order of results | input order | completion order |
| Exceptions | re-raised when you reach that item; the loop stops | handled per future |
| Different functions per task | no | yes |
| Progress reporting | harder | natural |

## ProcessPoolExecutor notes
- Functions and arguments are **pickled** and sent to the workers. Define the function at **module top level**
  (not as a lambda), and keep the [`__main__` guard](multiprocessing.md#why-if-__name__--__main__).
- For many tiny items, pass `chunksize=` to `map` to cut the communication overhead.

- If a worker process is killed (often because memory ran out), every waiting job fails with `BrokenProcessPool`. Try fewer workers or smaller chunks.

## Choosing `max_workers`

| Work | Start with | Because |
|------|-----------|---------|
| Calculation (processes) | number of cores | more only adds switching |
| Network calls (threads) | 10 to 30 | they're mostly waiting |
| Database queries | the size of the connection pool | extra threads just queue for a connection |
| An API with a limit | what the limit allows | more only produces 429s |

Then measure: double it and see whether the total time drops. When it stops dropping, you've found the real bottleneck.

## Inside asyncio and FastAPI
`loop.run_in_executor(pool, fn, *args)` takes one of these executors. See [Running blocking code from asyncio](asyncio-executors.md).
FastAPI runs plain `def` endpoints in a thread pool for the same reason.

!!! warning "A pool can deadlock itself"
    If a job submits another job **to the same pool** and waits for it, all workers can end up waiting for jobs that no worker is free to run. Submit from the outside, or use a second pool.

## Check yourself

??? question "`list(ex.map(f, items))` fails on item 3 of 100. What about the other 97?"
    They were already submitted, and the pool runs them before the `with` block exits. You get the exception and lose access to their results. Use `submit` when you need both.

??? question "How do you get results in input order *and* handle each error?"
    Keep the futures in a list from `submit`, then loop over that list and call `result()` in a `try`. Only `as_completed` changes the order.

## Related
[threading](threading.md) · [multiprocessing](multiprocessing.md) · [asyncio](asyncio.md) · [Running blocking code from asyncio](asyncio-executors.md) · [Background tasks](../design/background-tasks.md)

## Sources
- Python docs: [concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html)
