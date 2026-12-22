# `threading`: threads, `join`, race conditions & locks

!!! abstract "Definition"
    **`threading`** is Python's module for **running several functions at the same time in one process, sharing memory**.

    - **`start()`** begins a thread. **`join()`** waits for it to finish.
    - **Race condition:** two threads change the same data and one change is lost. **Lock:** lets one thread in at a time.
    - **Good for:** network, disk and database waits. **Not for:** heavy calculation.

??? quote "Official wording"
    "This module constructs higher-level threading interfaces on top of the lower level `_thread` module."
    A thread is started with `start()`, and `join()` will "Wait until the thread terminates."
    ([Python docs: threading](https://docs.python.org/3/library/threading.html))

!!! tip "In plain words"
    `start()` sends a colleague off on an errand. `join()` is waiting at the door until they're back. A lock is the key to a single bathroom.

## Starting and waiting for threads

```python
import threading, time

def call_service(name, seconds):
    time.sleep(seconds)                 # I/O stand-in, releases the GIL
    print(name, "done")

t = threading.Thread(target=call_service, args=("customer", 1))   # args is a TUPLE
t.start()          # schedule it: returns immediately
print("main thread keeps going…")
t.join()           # block until t finishes
print("all done")
```

| Call | Meaning |
|------|---------|
| `Thread(target=f, args=(…,), kwargs={…})` | create a thread object (it does not run yet) |
| `t.start()` | begin running `f` in the new thread |
| `t.join(timeout=None)` | wait for it to finish |
| `t.is_alive()` | still running? |
| `Thread(..., daemon=True)` | a "daemon thread": the program may exit without waiting for it |

**Why `join` matters:** without it, the main thread runs straight on to its next line and may print "completed"
(or exit) while workers are still running. With one `join()` per thread you wait for all of them, and the total time is
about the **longest** task, not the **sum**.

Pattern for many threads:
```python
threads = [threading.Thread(target=call_service, args=(n, 1)) for n in ("a", "b", "c")]
for t in threads: t.start()
for t in threads: t.join()          # start ALL first, then join ALL
```
(Calling `start(); join()` inside the same loop runs them one after another: sequential again.)

```mermaid
sequenceDiagram
  participant M as Main thread
  participant A as Thread A
  participant B as Thread B
  M->>A: start()
  M->>B: start()
  Note over A,B: both run at the same time
  M->>A: join() waits here
  A-->>M: finished
  M->>B: join()
  B-->>M: finished
  Note over M: carry on, all work is done
```

**Two surprises about raw threads:**

- **You don't get the return value.** `Thread(target=f)` throws it away.
- **You don't get the exception.** It's printed, but `join()` returns normally and the main program carries on as if all went well.

A [`ThreadPoolExecutor`](concurrent-futures.md) fixes both, so prefer it whenever you need results.

## Race conditions and locks

> **Lock.** "A primitive lock is a synchronization primitive that is not owned by a particular thread when locked."
> (Python docs, [Lock objects](https://docs.python.org/3/library/threading.html#lock-objects))

A **race condition** happens when the result depends on the timing of threads. The classic case is the
**lost update**: two threads read the same old value before either writes the new one.

```
Thread A: read counter (0)            Thread B: read counter (0)
Thread A: write 0 + 1 → counter = 1   Thread B: write 0 + 1 → counter = 1   ← one increment lost
```

Fix: make *read-modify-write* a **critical section** that only one thread can enter at a time:
```python
lock = threading.Lock()

with lock:                 # acquire … release, even if an exception is raised
    current = counter
    counter = current + 1
```

[`examples/concurrency/c2_race_condition.py`](../examples.md#c2_race_condition) (4 threads × 1000 increments):
```
expected: 4000
unsafe  : 1065     ← varies run to run
locked  : 4000
```

Rules of thumb:

- Keep critical sections **small**, because everything inside runs one thread at a time.
- Prefer designs with **no shared mutable state**: each thread returns its result and a
  [`ThreadPoolExecutor`](concurrent-futures.md) collects them, or threads communicate through a thread-safe
  [`queue.Queue`](https://docs.python.org/3/library/queue.html).
- Don't create thousands of raw threads. Use a **pool** with a bounded `max_workers`.

The same steps with a lock. B can't read until A has written:

```mermaid
sequenceDiagram
  participant A as Thread A
  participant L as Lock
  participant B as Thread B
  A->>L: acquire: got it
  B->>L: acquire: must wait
  Note over A: read 0, write 1
  A->>L: release
  L-->>B: your turn
  Note over B: read 1, write 2
  B->>L: release
```

### Deadlock: two locks, two orders

```mermaid
flowchart LR
  A[Thread A] -- holds --> L1[Lock 1]
  A -. wants .-> L2[Lock 2]
  B[Thread B] -- holds --> L2
  B -. wants .-> L1
```

Each waits for the other, for ever. There's no error and no CPU use; the program just stops. Two rules prevent it: **always take locks in the same order** everywhere, and **never call unknown or slow code while holding one**.

A plain `Lock` can even deadlock with itself: if a function holding it calls another function that wants it, the thread waits for itself. `RLock` allows the same thread to take it again.

### Worked example: workers and a queue

Usually the best answer is no shared variables at all. Put jobs into a queue, and let a fixed number of workers take them:

```python
import queue, threading

jobs: queue.Queue = queue.Queue(maxsize=100)     # full? put() waits, so memory stays bounded
STOP = object()

def worker():
    while (url := jobs.get()) is not STOP:
        try:
            download(url)
        except Exception as e:
            print("failed", url, e)              # one bad URL doesn't kill the worker

workers = [threading.Thread(target=worker) for _ in range(5)]
for w in workers: w.start()
for url in urls: jobs.put(url)
for _ in workers: jobs.put(STOP)                 # one stop signal for each worker
for w in workers: w.join()
```

```mermaid
flowchart LR
  P[Main thread] -- put --> Q[["Queue (max 100)"]]
  Q -- get --> W1[Worker 1]
  Q -- get --> W2[Worker 2]
  Q -- get --> W3[Worker 3]
```

### All the synchronization tools

| Tool | What it does | Typical use |
|------|--------------|-------------|
| `Lock` | one thread at a time | protect a counter or a file |
| `RLock` | like `Lock`, but the same thread may take it again | methods that call each other |
| `Semaphore(n)` | at most `n` threads at a time | limit connections |
| `BoundedSemaphore(n)` | the same, but an extra `release()` is an error | a safer default |
| `Event` | a flag that threads wait for: `set()`, `wait()` | "stop now", "ready" |
| `Condition` | wait until something becomes true, then be woken | building your own queue |
| `Barrier(n)` | nobody continues until `n` threads have arrived | work in phases |
| `Timer(5, f)` | run `f` after 5 seconds | a delayed action |
| `local()` | a separate value for each thread | one database connection each |
| `queue.Queue` | a thread-safe line of work | producer and consumer; often the best choice |

## When to use threads
I/O-bound work: many API calls, downloads, DB queries, reading files. Not CPU-heavy Python code; see [GIL](gil.md).

## Check yourself

??? question "`threading.Thread(target=work())` runs `work` straight away and blocks. Why?"
    The brackets call it immediately in the main thread, and its result becomes the target. Pass `target=work`, with arguments in `args=(…)`.

??? question "Why `args=('customer',)` with a comma?"
    `args` must be a tuple. Without the comma it's just a string, so each letter becomes a separate argument.

??? question "Is it safe for two threads to call `results.append(x)` on one list?"
    In CPython, a single `append` is safe. A sequence such as "check the length, then append" isn't, because another thread can act between the two steps. That needs a lock.

## Related
[Processes & threads](processes-threads.md) · [The GIL](gil.md) · [concurrent.futures](concurrent-futures.md) · [asyncio](asyncio.md) · [Idempotency](../web/idempotency.md) (another kind of "two requests at once" bug)

## Sources
- Python docs: [threading](https://docs.python.org/3/library/threading.html) · [queue](https://docs.python.org/3/library/queue.html)
- Python docs: [Concurrent Execution](https://docs.python.org/3/library/concurrency.html)
