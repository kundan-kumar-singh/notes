# The Global Interpreter Lock (GIL)

!!! abstract "Definition"
    The **GIL** (Global Interpreter Lock) is a **lock inside standard Python that lets only one thread run Python code at a time** within a process.

    - **Waiting** releases it, so threads still help with network and disk work.
    - **Calculating** holds it, so threads don't speed up pure-Python maths. Use processes.
    - It protects **Python itself**, not your data. You still need locks.

??? quote "Official wording"
    "The mechanism used by the CPython interpreter to assure that only one thread executes Python
    bytecode at a time." ([Python glossary: global interpreter lock](https://docs.python.org/3/glossary.html#term-global-interpreter-lock))

> "With the global interpreter lock enabled, only one thread per interpreter runs Python bytecode at a time, so threads
> in the same interpreter do not speed up CPU-bound Python code." (same entry)

!!! tip "In plain words"
    There's one talking stick in the room, and only the person holding it may speak (run Python). Someone who goes to wait for a phone call puts the stick down so that others can talk. If everyone has a long speech to give, more people in the room doesn't make the meeting shorter.

## What it means in practice

| Situation | Do threads help? | Why |
|-----------|------------------|-----|
| Threads **waiting** on network, disk or `time.sleep` | **Yes** | blocking I/O calls release the GIL while they wait, so other threads run |
| Threads running **pure-Python loops** (maths, parsing) | **No** (often slower) | they take turns holding the GIL, so there is no parallelism, only switching overhead |
| Threads calling **C extensions that release the GIL** (NumPy, many compression and crypto routines) | Often yes | the heavy work happens in C without the GIL |
| **Several processes** | **Yes**, for CPU work | each process has its own interpreter and its own GIL |

The `threading` docs make the same point: "In CPython, due to the Global Interpreter Lock, only one thread can execute
Python code at once (even though certain performance-oriented libraries might overcome this limitation)." The
`multiprocessing` docs say processes are "effectively side-stepping the Global Interpreter Lock by using subprocesses
instead of threads."

<figure class="chart" markdown="0">
<svg viewBox="0 0 720 212" role="img" aria-label="Timeline of two threads: waits overlap for I/O-bound work, while CPU-bound threads take turns">
<text x="0" y="26" text-anchor="start" class="h">Mostly waiting (I/O-bound)</text>
<text x="0" y="54" text-anchor="start">thread 1</text>
<line x1="190" x2="706" y1="63" y2="63" class="grid"/>
<rect x="190.0" y="36" width="41.0" height="24" rx="3" class="a"/>
<text x="210.5" y="53" text-anchor="middle" class="on at">run</text>
<rect x="233.0" y="36" width="170.0" height="24" rx="3" class="w"/>
<text x="318.0" y="53" text-anchor="middle" class="on wt">waiting for the network</text>
<rect x="405.0" y="36" width="41.0" height="24" rx="3" class="a"/>
<text x="425.5" y="53" text-anchor="middle" class="on at">run</text>
<text x="0" y="85" text-anchor="start">thread 2</text>
<line x1="190" x2="706" y1="94" y2="94" class="grid"/>
<rect x="233.0" y="67" width="41.0" height="24" rx="3" class="a"/>
<text x="253.5" y="84" text-anchor="middle" class="on at">run</text>
<rect x="276.0" y="67" width="170.0" height="24" rx="3" class="w"/>
<text x="361.0" y="84" text-anchor="middle" class="on wt">waiting for the network</text>
<rect x="448.0" y="67" width="41.0" height="24" rx="3" class="a"/>
<text x="468.5" y="84" text-anchor="middle" class="on at">run</text>
<text x="0" y="114" text-anchor="start" class="h">Calculating (CPU-bound)</text>
<text x="0" y="142" text-anchor="start">thread 1</text>
<line x1="190" x2="706" y1="151" y2="151" class="grid"/>
<rect x="190.0" y="124" width="127.0" height="24" rx="3" class="a"/>
<text x="253.5" y="141" text-anchor="middle" class="on at">run</text>
<rect x="319.0" y="124" width="127.0" height="24" rx="3" class="x"/>
<text x="382.5" y="141" text-anchor="middle" class="on xt">wants the GIL</text>
<rect x="448.0" y="124" width="127.0" height="24" rx="3" class="a"/>
<text x="511.5" y="141" text-anchor="middle" class="on at">run</text>
<text x="0" y="173" text-anchor="start">thread 2</text>
<line x1="190" x2="706" y1="182" y2="182" class="grid"/>
<rect x="190.0" y="155" width="127.0" height="24" rx="3" class="x"/>
<text x="253.5" y="172" text-anchor="middle" class="on xt">wants the GIL</text>
<rect x="319.0" y="155" width="127.0" height="24" rx="3" class="a"/>
<text x="382.5" y="172" text-anchor="middle" class="on at">run</text>
<rect x="448.0" y="155" width="127.0" height="24" rx="3" class="x"/>
<text x="511.5" y="172" text-anchor="middle" class="on xt">wants the GIL</text>
<rect x="577.0" y="155" width="127.0" height="24" rx="3" class="a"/>
<text x="640.5" y="172" text-anchor="middle" class="on at">run</text>
<text x="190.0" y="204" text-anchor="middle" class="s">0</text>
<text x="233.0" y="204" text-anchor="middle" class="s">1</text>
<text x="276.0" y="204" text-anchor="middle" class="s">2</text>
<text x="319.0" y="204" text-anchor="middle" class="s">3</text>
<text x="362.0" y="204" text-anchor="middle" class="s">4</text>
<text x="405.0" y="204" text-anchor="middle" class="s">5</text>
<text x="448.0" y="204" text-anchor="middle" class="s">6</text>
<text x="491.0" y="204" text-anchor="middle" class="s">7</text>
<text x="534.0" y="204" text-anchor="middle" class="s">8</text>
<text x="577.0" y="204" text-anchor="middle" class="s">9</text>
<text x="620.0" y="204" text-anchor="middle" class="s">10</text>
<text x="663.0" y="204" text-anchor="middle" class="s">11</text>
<text x="706.0" y="204" text-anchor="middle" class="s">12</text>
<text x="0" y="204" text-anchor="start" class="s">time (seconds)</text>
</svg>
<figcaption>Two threads under the GIL. Only one &quot;run&quot; block can be active at any moment.</figcaption>
</figure>

In the first pair the waits overlap, so both finish at about 7 instead of 12. In the second pair one thread is always stuck, so the total is no better than running them one by one.

| Way round the GIL | How | Cost |
|-------------------|-----|------|
| **Processes** | each has its own GIL | memory; data must be copied |
| **C libraries** (NumPy, compression, hashing) | release it during heavy work | only for what they support |
| **Subinterpreters** (`InterpreterPoolExecutor`, 3.14+) | several interpreters in one process, each with its own GIL | new; some packages don't work |
| **Free-threaded Python** | no GIL at all | a separate build; some packages aren't ready |
| **Cython, Rust, C** | compile the slow part and release the GIL there | extra tooling |

### Why does Python have it at all?

CPython keeps a counter on every object, recording how many places refer to it, and frees the object when the counter reaches zero. If two threads changed a
counter at the same instant, memory could be freed too early or never. One big lock makes that impossible, keeps single-threaded code fast, and makes C extensions simpler to write. The price is no parallel Python code within a process.

A running thread is asked to give up the GIL after about 5 ms (`sys.getswitchinterval()`), so no thread can keep it for ever.

## The GIL does **not** make your code thread-safe
The GIL protects the *interpreter's* internals, not your program's logic. A thread can be switched out between
**reading** a value and **writing** it back, which produces lost updates (a [race condition](threading.md#race-conditions-and-locks)).
You still need `threading.Lock` around shared state.

```python
import threading, time

counter = 0

def add():
    global counter
    for _ in range(100):
        current = counter          # 1. read
        time.sleep(0)              #    another thread may run here
        counter = current + 1      # 2. write back a value that may be out of date

threads = [threading.Thread(target=add) for _ in range(4)]
for t in threads: t.start()
for t in threads: t.join()
print(counter)                     # should be 400, but is usually far less
```

Even the one-line `counter += 1` is a read, an add and a write. Whether you *see* it fail depends on the Python version and timing, so never rely on it working.

## Free-threaded Python (no GIL)
> "Starting with the 3.13 release, CPython has support for a build of Python called free threading where the global
> interpreter lock (GIL) is disabled." ([Python HOWTO: free threading](https://docs.python.org/3/howto/free-threading-python.html))

- It is a **separate build** (e.g. `python3.14t`). The standard `python3` still has the GIL.
- Free-threaded builds can turn the GIL back on with `PYTHON_GIL=1` or `-X gil=1`, and some third-party extension
  modules "may not be ready for use in a free-threaded build, and will re-enable the GIL."
- Background: [PEP 703: Making the GIL optional](https://peps.python.org/pep-0703/).

In everyday work, assume the GIL is present: **threads for I/O, processes for CPU**.

## Quick experiment
```python
import sys
print(sys.version)
print(getattr(sys, "_is_gil_enabled", lambda: True)())   # True on the standard build
```

### Measure it yourself

```python
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

def count(n):
    while n:
        n -= 1

def timed(label, pool_type):
    start = time.perf_counter()
    if pool_type is None:
        for _ in range(4): count(10_000_000)
    else:
        with pool_type(4) as pool:
            list(pool.map(count, [10_000_000] * 4))
    print(f"{label:10} {time.perf_counter() - start:.2f}s")

if __name__ == "__main__":
    timed("one by one", None)
    timed("threads", ThreadPoolExecutor)       # about the same on the standard build
    timed("processes", ProcessPoolExecutor)    # much faster on a machine with 4+ cores
```

## Check yourself

??? question "Your web scraper uses 20 threads and runs 15 times faster. Doesn't that contradict the GIL?"
    No. The threads spend nearly all their time waiting for the network, and they release the GIL while waiting.

??? question "Do four Uvicorn workers share a GIL?"
    No. Each is a separate process with its own interpreter and its own GIL. That's why several workers can use several cores.

## Related
[Processes & threads](processes-threads.md) · [threading](threading.md) · [multiprocessing](multiprocessing.md) · [concurrent.futures](concurrent-futures.md)

## Sources
- Python docs: [Glossary: GIL](https://docs.python.org/3/glossary.html#term-global-interpreter-lock) · [free threading](https://docs.python.org/3/glossary.html#term-free-threading)
- Python docs: [threading](https://docs.python.org/3/library/threading.html) · [multiprocessing](https://docs.python.org/3/library/multiprocessing.html)
- Python docs: [HOWTO: Python support for free threading](https://docs.python.org/3/howto/free-threading-python.html)
- [PEP 703](https://peps.python.org/pep-0703/)
