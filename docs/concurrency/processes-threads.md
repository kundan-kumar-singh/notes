# Processes, threads & concurrency

!!! abstract "Definition"
    - **Process:** a **running program with its own memory**.
    - **Thread:** a **line of execution inside a process**, sharing memory with the process's other threads.
    - **Concurrency:** several tasks **in progress** at once. **Parallelism:** several tasks **running at the same instant** on different cores.
    - **In Python:** waiting (I/O) → threads or asyncio. Calculating (CPU) → processes.

??? quote "Official wording"
    **Process.** "Each process has a unique nonnegative integer identifier that is assigned when the process
    is created using fork(2)." A process's parent process ID "identifies the process that created this process."
    ([credentials(7), Linux manual](https://man7.org/linux/man-pages/man7/credentials.7.html))

??? quote "Official wording"
    **Thread, Python.** The [`threading`](https://docs.python.org/3/library/threading.html) module provides
    "thread-based parallelism": several flows of control running **inside one process** and sharing its memory.

A **process** is a running program with its **own memory**. Chrome, VS Code and `python main.py` are each one or more
processes. A **thread** is a flow of execution *inside* a process. Every process starts with one **main thread**
and can start more, and all of them share the process's variables.

| | Process | Thread |
|---|---------|--------|
| Memory | own, isolated | shared with other threads in the same process |
| Cost to create | high (new interpreter in Python) | low |
| Communication | pipes, queues, files, sockets ([multiprocessing.Queue](multiprocessing.md)) | shared variables (needs [locks](threading.md#race-conditions-and-locks)) |
| A crash affects | only that process | the whole process |
| In Python, runs Python code in parallel? | **yes** | **no** on the default build ([GIL](gil.md)) |

!!! tip "In plain words"
    A process is a kitchen with its own stove and fridge. Threads are cooks in the same kitchen. Cooks share ingredients easily but bump into each other. Two kitchens never collide, but passing a tomato between them takes effort.

```mermaid
flowchart TB
  subgraph P1["Process A: own memory"]
    M1["Shared variables"]
    T1[Thread 1] <--> M1
    T2[Thread 2] <--> M1
    T3[Thread 3] <--> M1
  end
  subgraph P2["Process B: own memory"]
    M2["Its own variables"]
    T4[Main thread] <--> M2
  end
  P1 <-- "pipe, queue, file or socket" --> P2
```

**Each thread does have a few things of its own:** its call stack (local variables) and its position in the code. That's why local variables are safe and global ones aren't.

## Concurrency vs parallelism

- **Concurrency**: making progress on several tasks over the same period by switching between them. One cashier serves
  customer A, and while A looks for their card, serves B.
- **Parallelism**: tasks literally execute **at the same instant** on different CPU cores, like several open security
  lanes at an airport.

A single-core machine can be concurrent but never parallel. The OS scheduler creates the illusion with
**time slicing**: each runnable thread gets a short slice of CPU time and is then preempted. Switching to another
thread is a **context switch**: the OS saves one thread's registers and loads another's.

<figure class="chart" markdown="0">
<svg viewBox="0 0 720 238" role="img" aria-label="Two 4-second tasks run sequentially, concurrently on one core, and in parallel on two cores">
<text x="0" y="26" text-anchor="start" class="h">Sequential</text>
<text x="0" y="54" text-anchor="start">one core</text>
<line x1="190" x2="706" y1="63" y2="63" class="grid"/>
<rect x="190.0" y="36" width="256.0" height="24" rx="3" class="a"/>
<text x="318.0" y="53" text-anchor="middle" class="on at">A</text>
<rect x="448.0" y="36" width="256.0" height="24" rx="3" class="b"/>
<text x="576.0" y="53" text-anchor="middle" class="on bt">B</text>
<text x="0" y="83" text-anchor="start" class="h">Concurrent</text>
<text x="0" y="111" text-anchor="start">one core</text>
<line x1="190" x2="706" y1="120" y2="120" class="grid"/>
<rect x="190.0" y="93" width="127.0" height="24" rx="3" class="a"/>
<text x="253.5" y="110" text-anchor="middle" class="on at">A</text>
<rect x="319.0" y="93" width="127.0" height="24" rx="3" class="b"/>
<text x="382.5" y="110" text-anchor="middle" class="on bt">B</text>
<rect x="448.0" y="93" width="127.0" height="24" rx="3" class="a"/>
<text x="511.5" y="110" text-anchor="middle" class="on at">A</text>
<rect x="577.0" y="93" width="127.0" height="24" rx="3" class="b"/>
<text x="640.5" y="110" text-anchor="middle" class="on bt">B</text>
<text x="0" y="140" text-anchor="start" class="h">Parallel</text>
<text x="0" y="168" text-anchor="start">core 1</text>
<line x1="190" x2="706" y1="177" y2="177" class="grid"/>
<rect x="190.0" y="150" width="256.0" height="24" rx="3" class="a"/>
<text x="318.0" y="167" text-anchor="middle" class="on at">A</text>
<text x="0" y="199" text-anchor="start">core 2</text>
<line x1="190" x2="706" y1="208" y2="208" class="grid"/>
<rect x="190.0" y="181" width="256.0" height="24" rx="3" class="b"/>
<text x="318.0" y="198" text-anchor="middle" class="on bt">B</text>
<text x="190.0" y="230" text-anchor="middle" class="s">0</text>
<text x="254.5" y="230" text-anchor="middle" class="s">1</text>
<text x="319.0" y="230" text-anchor="middle" class="s">2</text>
<text x="383.5" y="230" text-anchor="middle" class="s">3</text>
<text x="448.0" y="230" text-anchor="middle" class="s">4</text>
<text x="512.5" y="230" text-anchor="middle" class="s">5</text>
<text x="577.0" y="230" text-anchor="middle" class="s">6</text>
<text x="641.5" y="230" text-anchor="middle" class="s">7</text>
<text x="706.0" y="230" text-anchor="middle" class="s">8</text>
<text x="0" y="230" text-anchor="start" class="s">time (seconds)</text>
</svg>
<figcaption>Two tasks that each need 4 seconds of calculation.</figcaption>
</figure>

Look at the middle row: for pure calculation, switching on one core finishes **no sooner**. Concurrency only saves time when tasks spend part of it *waiting*.

### Words you'll meet

| Term | Definition |
|------|------------|
| **Core** | a part of the CPU that runs one thing at a time |
| **Scheduler** | the part of the OS that decides which thread runs next |
| **Context switch** | saving one thread's state and loading another's |
| **Preemptive** | the OS may pause a thread at any moment (threads) |
| **Cooperative** | a task runs until it chooses to pause (`asyncio`) |
| **Race condition** | the result depends on timing |
| **Deadlock** | two tasks wait for each other for ever |
| **Livelock** | both keep reacting to each other, but neither gets anywhere |
| **Starvation** | one task never gets its turn |
| **Thread-safe** | correct even when several threads use it at once |
| **Throughput / latency** | work finished per second / time for one piece of work |

## I/O-bound vs CPU-bound: choose the right tool

| Work type | What the program mostly does | Examples | Best tool in Python |
|-----------|------------------------------|----------|---------------------|
| **I/O-bound** | *waits*: for the network, disk or database | calling APIs, reading files, DB queries, LLM calls | [threads](threading.md), [`ThreadPoolExecutor`](concurrent-futures.md), [asyncio](asyncio.md) |
| **CPU-bound** | *computes* | image processing, prime counting, parsing large files, model inference in pure Python | [processes](multiprocessing.md), [`ProcessPoolExecutor`](concurrent-futures.md) |

The reason for the split is the [GIL](gil.md): on the default CPython build only one thread runs Python bytecode at a time.
A thread that is waiting on I/O releases the GIL, so threads help I/O-bound work. CPU-bound work needs more interpreters,
which means more processes.

```mermaid
flowchart TD
  A{What is the program<br/>doing most of the time?} -- "waiting for network,<br/>disk or a database" --> B{Are the libraries async?}
  A -- "calculating" --> C{Is it NumPy, pandas or<br/>similar C code?}
  B -- yes --> AS["asyncio<br/>best for thousands of waits"]
  B -- no --> TH["ThreadPoolExecutor<br/>best for tens to hundreds"]
  C -- yes --> NP["Try it as it is, or threads:<br/>it may already use all cores"]
  C -- no --> PR[ProcessPoolExecutor]
```

**Not sure which you have?** Compare total time with CPU time:

```python
import time

wall, cpu = time.perf_counter(), time.process_time()
do_work()
wall, cpu = time.perf_counter() - wall, time.process_time() - cpu
print(f"{cpu / wall:.0%} of the time on the CPU")     # near 100% = CPU-bound, near 0% = I/O-bound
```

On Linux and macOS, `time python main.py` shows the same: compare `user` with `real`.

### Blocking calls
A **blocking** call does not return until its work is done, and the calling thread can do nothing else in the
meantime. `time.sleep(2)`, `requests.get(url)` and `cursor.execute(sql)` are all blocking. The fix is either to run
blocking calls on **other threads** or to use **non-blocking** versions (`await asyncio.sleep(2)`, `httpx.AsyncClient`).
See [asyncio → running blocking code](asyncio-executors.md).

## Example: the same three service calls, three ways

[`examples/concurrency/c1_sequential_vs_threads.py`](../examples.md#c1_sequential_vs_threads), run on Python 3.14:

```
sequential: 3.01s      # 1 s + 1 s + 1 s
threaded:   1.01s      # the three 1-second waits overlap
```

### How much faster can it get?

If 20% of a job has to be done in order, then even with unlimited cores it can't run more than 5 times faster, because that 20% remains. This is **Amdahl's law**: speed-up = 1 / (serial part + parallel part / cores).

| Cores | 95% parallel | 80% parallel | 50% parallel |
|------:|:------------:|:------------:|:------------:|
| 2 | 1.9× | 1.7× | 1.3× |
| 8 | 5.9× | 3.3× | 1.8× |
| 64 | 15.4× | 4.7× | 2.0× |

So look for the part that can't be parallel before you add more workers.

## Seeing them on a real machine
```bash
ps -eLf | head          # -L lists threads (LWP = thread id)
nproc                   # number of CPU cores available
python3 -c "import os; print(os.cpu_count())"
```
See [Linux processes](../linux/processes.md) for `ps`, `pstree` and PIDs.

## Check yourself

??? question "A script downloads 200 files, one after another, and the CPU is at 2%. What would help?"
    It's I/O-bound. A thread pool of 10 to 20 workers, or asyncio, overlaps the waits. More processes would also work but waste memory.

??? question "A thread crashes with a segmentation fault in a C library. What happens to the others?"
    The whole process dies, and all its threads with it. With separate processes, only one would be lost.

## Related
[The GIL](gil.md) · [threading](threading.md) · [multiprocessing](multiprocessing.md) · [concurrent.futures](concurrent-futures.md) · [asyncio](asyncio.md) · [Linux processes](../linux/processes.md)

## Sources
- Linux manual: [credentials(7)](https://man7.org/linux/man-pages/man7/credentials.7.html)
- Python docs: [Concurrent Execution](https://docs.python.org/3/library/concurrency.html) · [threading](https://docs.python.org/3/library/threading.html) · [multiprocessing](https://docs.python.org/3/library/multiprocessing.html)
- Python docs: [HOWTO: free-threading](https://docs.python.org/3/howto/free-threading-python.html)
