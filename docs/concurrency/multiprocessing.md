# `multiprocessing`: processes, queues & `__main__`

!!! abstract "Definition"
    **`multiprocessing`** is Python's module for **running code in several processes**, so calculations can use every CPU core.

    - Each process has its **own memory** and its **own GIL**. Data is **copied** between them, not shared.
    - **Always** start processes under `if __name__ == "__main__":`.

??? quote "Official wording"
    "`multiprocessing` is a package that supports spawning processes using an API similar to the
    `threading` module. The `multiprocessing` package offers both local and remote concurrency, effectively side-stepping
    the Global Interpreter Lock by using subprocesses instead of threads."
    ([Python docs: multiprocessing](https://docs.python.org/3/library/multiprocessing.html))

Use it for **CPU-bound** work: each process has its own interpreter and its own [GIL](gil.md), so the work runs on
several cores at once.

```mermaid
flowchart LR
  M["Main process<br/>splits 0 to 200,000"] -- "0 to 50k" --> P1["Process 1<br/>own GIL, core 1"]
  M -- "50k to 100k" --> P2["Process 2<br/>own GIL, core 2"]
  M -- "100k to 150k" --> P3["Process 3<br/>own GIL, core 3"]
  M -- "150k to 200k" --> P4["Process 4<br/>own GIL, core 4"]
  P1 --> Q[[Queue]]
  P2 --> Q
  P3 --> Q
  P4 --> Q
  Q --> R["Main process<br/>adds up the results"]
```

## The API mirrors `threading`

```python
import multiprocessing as mp

def worker(start, end, results):
    results.put((start, end, count_primes(start, end)))    # send the result back

if __name__ == "__main__":                 # REQUIRED, see below
    results = mp.Queue()
    procs = [mp.Process(target=worker, args=(s, e, results)) for s, e in ranges]
    for p in procs: p.start()
    parts = [results.get() for _ in procs] # read results BEFORE join (avoids a deadlock on full pipes)
    for p in procs: p.join()
```

Full program: [`examples/concurrency/c3_multiprocessing_primes.py`](../examples.md#c3_multiprocessing_primes)
```
single process: 17984 0.51s
4 processes  : 17984 0.27s        ← less than 4× faster: start-up and communication cost something
```

**Why not 4× faster?** Starting each interpreter takes time, the data has to be sent, and the pieces aren't equal: checking large numbers takes longer than small ones, so
process 4 is still working after process 1 has finished. Splitting the work into more, smaller chunks than there are processes evens that out.

## Processes don't share memory → use a `Queue`
A global variable changed in a child process is **not** visible to the parent, because each process has its own copy.
To send data back, use:

> `multiprocessing.Queue`: "Returns a process shared queue implemented using a pipe and a few locks/semaphores."

A queue is **FIFO** (first in, first out): `put()` adds at one end and `get()` takes from the other. Other options are
`Pipe`, `Manager` and shared `Value`/`Array`. Usually the simplest is to **return** values from a
[`ProcessPoolExecutor`](concurrent-futures.md).

```python
import multiprocessing as mp

total = 0

def add():
    global total
    total += 100
    print("child sees", total)       # child sees 100

if __name__ == "__main__":
    p = mp.Process(target=add)
    p.start(); p.join()
    print("parent sees", total)      # parent sees 0
```

| Way to exchange data | Best for |
|----------------------|----------|
| **return value** from `ProcessPoolExecutor` or `Pool.map` | nearly everything |
| `Queue` | many producers and consumers |
| `JoinableQueue` | a queue where you can wait until all the work is done |
| `Pipe` | exactly two processes; faster than a queue |
| `Value`, `Array` | one shared number or a simple array, with a lock |
| `shared_memory` | large data without copying, such as NumPy arrays |
| `Manager` | shared dicts and lists; easy but slow |
| a file or a database | large results, or results that must survive |

| `Process` member | Meaning |
|------------------|---------|
| `start()`, `join(timeout)` | begin / wait |
| `is_alive()`, `pid` | still running? / its process ID |
| `exitcode` | `0` fine, positive for an error, negative if killed by that signal (`-9`) |
| `terminate()` / `kill()` | send SIGTERM / SIGKILL |
| `daemon=True` | ends together with the parent |

### Everything sent is pickled

To cross between processes, objects are turned into bytes (*pickled*) and rebuilt on the other side. Two consequences:

- **Some things can't be sent:** lambdas, functions defined inside functions, open files, database connections, locks. Open connections *inside* the child instead.
- **Big things are slow to send.** Sending a 1 GB table to 8 workers makes 8 copies. Send a filename or row range and let each worker load its own part, or use `multiprocessing.shared_memory`.

## Why `if __name__ == "__main__":`?

> "`__main__` is the name of the environment where top-level code is run." ([Python docs: `__main__`](https://docs.python.org/3/library/__main__.html))

- When you run `python utils.py`, the module's `__name__` is `"__main__"`.
- When another file does `import utils`, it is `"utils"`.

The multiprocessing guidelines ("Safe importing of main module") warn:
> "Make sure that the main module can be safely imported by a new Python interpreter without causing unintended side
> effects (such as starting a new process)."

With the **spawn** and **forkserver** start methods, each child *imports your script*. Without the guard, every
child would start children of its own. Put process-creating code under the guard. Function definitions can stay at
top level so that children can import them.

```mermaid
sequenceDiagram
  participant P as Parent: python app.py
  participant C as Child (spawn)
  P->>C: start a new Python
  C->>C: import app.py, with __name__ = "__mp_main__"
  Note over C: runs top-level code,<br/>skips the __main__ block
  C->>C: run worker(...)
  C-->>P: exit
```

If you forget the guard, Python stops with `RuntimeError: An attempt has been made to start a new process before the current process has finished its bootstrapping phase`.

### Start methods (how a child is created)

| Method | What happens | Default on |
|--------|--------------|-----------|
| `spawn` | fresh interpreter, imports your module | Windows, macOS |
| `forkserver` | a server process forks children on request | POSIX/Linux (since Python 3.14) |
| `fork` | copies the parent process | no longer the default anywhere (3.14+) |

Write code that works under `spawn`: pass data explicitly as arguments and keep the `__main__` guard.

### Why `fork` lost its place as the default

`fork` copies only the thread that called it, but copies the *whole* memory, including any locks other threads were holding at that moment. In the child, nobody is left to release them, so it can hang for ever. `spawn` and `forkserver` start from a clean state, and are a little slower.

## When *not* to use processes
- I/O-bound work: threads or [asyncio](asyncio.md) are lighter.
- Tiny tasks: the cost of starting a process and pickling data can exceed the gain. Batch the work into chunks.

**How many processes?** For pure calculation, about as many as you have cores. More only adds switching. Check memory too: each one loads its own Python and its own libraries, often 50 to 200 MB with pandas.

## Check yourself

??? question "You pass a list to a child process, which appends to it. The parent's list doesn't change. Why?"
    The child received a pickled copy. Return the result, or send it back through a queue.

??? question "Processing one million items with `pool.map(f, items)` is slower than a plain loop. What's the likely cause?"
    Each item is tiny, so sending it costs more than the work. Use a larger `chunksize`, for example 1,000 to 10,000.

## Related
[Processes & threads](processes-threads.md) · [The GIL](gil.md) · [concurrent.futures](concurrent-futures.md) · [Linux processes](../linux/processes.md)

## Sources
- Python docs: [multiprocessing](https://docs.python.org/3/library/multiprocessing.html) (Introduction; Contexts and start methods; Programming guidelines)
- Python docs: [`__main__`: top-level code environment](https://docs.python.org/3/library/__main__.html)
