# Logs & I/O redirection: `>`, `>>`, `2>&1`, `/dev/null`, `tail -f`

!!! abstract "Definition"
    - **Redirection** is **sending a program's input or output somewhere other than the terminal**, usually a file.
    - **Streams:** `0` stdin (input), `1` stdout (results), `2` stderr (errors).
    - **`>`** overwrite · **`>>`** append · **`2>&1`** errors go where stdout goes · **`|`** feed the next program.
    - **Log:** a time-stamped record of what a program did.

??? quote "Official wording"
    "Before a command is executed, its input and output may be redirected using a special notation
    interpreted by the shell." ([Bash manual §3.6 Redirections](https://www.gnu.org/software/bash/manual/bash.html#Redirections))

!!! tip "In plain words"
    Every program has one pipe in and two pipes out: one for results and one for complaints. By default both outlets empty onto your screen. Redirection connects them to something else.

```mermaid
flowchart LR
  K["keyboard"] -- "0 stdin" --> P[Program]
  P -- "1 stdout: results" --> T[terminal]
  P -- "2 stderr: errors" --> T
```

Keeping them apart is useful: `python report.py > report.csv` saves clean data, while warnings still appear on your screen instead of ending up in the file.

## The three standard streams
Every process starts with three open **file descriptors**:

| FD | Name | Default | Python |
|----|------|---------|--------|
| 0 | **stdin** (standard input) | keyboard | `input()`, `sys.stdin` |
| 1 | **stdout** (standard output) | terminal | `print()` |
| 2 | **stderr** (standard error) | terminal | tracebacks, `logging` (by default), `print(..., file=sys.stderr)` |

## Redirection operators
```bash
cmd > out.txt            # stdout to file (OVERWRITE)
cmd >> out.txt           # stdout to file (APPEND)
cmd 2> err.txt           # stderr to file
cmd > all.log 2>&1       # stdout to file, THEN stderr to wherever stdout goes → both in all.log
cmd &> all.log           # bash shorthand for the line above
cmd < input.txt          # stdin from a file
cmd < /dev/null          # stdin from "nothing", so a background job never waits for keyboard input
cmd > /dev/null 2>&1     # discard all output
cmd1 | cmd2              # pipe: stdout of cmd1 becomes stdin of cmd2
cmd | tee run.log        # see the output AND save it
```

| Also useful | Meaning |
|-------------|---------|
| `cmd1 \|& cmd2` | pipe both stdout and stderr |
| `cmd <<EOF … EOF` | give several lines as input (a *here document*) |
| `cmd <<< "text"` | give one string as input |
| `diff <(cmd1) <(cmd2)` | treat a command's output as a file |
| `cmd &>> all.log` | append both streams |
| `set -o noclobber`, then `cmd >\| file` | refuse to overwrite, then overwrite anyway |

**Order matters.** `> file 2>&1` sends both streams to the file. `2>&1 > file` sends stderr to the *old* stdout (the
terminal) and only stdout to the file. Read left to right: `2>&1` means "make FD 2 point where FD 1 points *right now*".

`/dev/null` is a special file that discards everything written to it and returns end-of-file when read.

Step by step, this shows why the order counts:

```mermaid
flowchart TB
  subgraph A["cmd > file 2>&1   (both in the file)"]
    direction LR
    a1["1 → file"] --> a2["2 → same place as 1 = file"]
  end
  subgraph B["cmd 2>&1 > file   (errors on the screen)"]
    direction LR
    b1["2 → same place as 1 = terminal"] --> b2["1 → file"]
  end
```

`2>&1` **copies** where 1 points at that moment. It doesn't tie the two together for later.

## The production one-liner, explained
```bash
nohup python3 app.py >> app.log 2>&1 < /dev/null &
#      │               │        │      │           └ run in background
#      │               │        │      └ disconnect stdin from the terminal
#      │               │        └ errors go to the same log
#      │               └ append output to app.log
#      └ ignore SIGHUP when the terminal closes
```

## Pipes: small tools, joined up

Each program does one thing, and `|` connects them. Take an access log with lines like this:

```text
203.0.113.7 - - [31/Jan/2026:09:30:01 +0000] "GET /concerts HTTP/1.1" 200 512
```

Which addresses cause the most errors?

```bash
awk '$9 >= 500 {print $1}' access.log | sort | uniq -c | sort -rn | head -5
```

```mermaid
flowchart LR
  A["awk<br/>keep 5xx lines,<br/>print the address"] --> B["sort<br/>put equal ones<br/>together"] --> C["uniq -c<br/>count each"] --> D["sort -rn<br/>largest first"] --> E["head -5<br/>top five"]
```

Build a pipeline like this one step at a time, checking the output after each `|`. `uniq` only merges lines that are **next to each other**, so the first `sort` is essential.

## Following logs
```bash
tail -f app.log                 # follow: print new lines as they are appended (Ctrl-C to stop)
tail -n 100 -f app.log
tail -F app.log                 # keep following even if the file is rotated or recreated
grep -i error app.log | tail
less +F app.log                 # follow inside less (Ctrl-C to scroll, F to follow again)
journalctl -u myapp -f          # logs of a systemd service
```
> `tail -f`: "output appended data as the file grows" ([tail(1)](https://man7.org/linux/man-pages/man1/tail.1.html))

### Useful searches

```bash
grep -C 3 "purchase 8812" app.log                # 3 lines before and after each match
grep -c ERROR app.log                            # how many?
grep -v "GET /health" access.log                 # everything except health checks
zgrep ERROR app.log.2.gz                         # search inside compressed old logs
journalctl -u myapp --since "09:00" --until "09:15" -p err
```

`grep error app.log > app.log` empties your log, because the shell clears the file before `grep` starts. Write to a new file.

## Log with `logging`, not `print`
```python
import logging
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("worker")
log.info("processing job %d", job_id)       # lazy formatting
log.warning("retrying upstream call")
log.exception("job failed")                 # inside except: adds the traceback
```

- **Levels** (`DEBUG < INFO < WARNING < ERROR < CRITICAL`) let you change verbosity without editing code.
- **Timestamps and logger names** tell you *when* and *where*, which you need when debugging at a client site.
- Log **events and state changes**, not every loop iteration. A tight print loop can fill the disk.
- Never log secrets (passwords, tokens, full credit-card numbers).
- Rotate logs (`logging.handlers.RotatingFileHandler`, or `logrotate` on the server).

| Level | Use it for | Example |
|-------|------------|---------|
| `DEBUG` | details while developing | the SQL that was run |
| `INFO` | normal events | `purchase 8812 created` |
| `WARNING` | unexpected, but handled | `retrying, attempt 2 of 3` |
| `ERROR` | one operation failed | `payment failed for purchase 8812` |
| `CRITICAL` | the program can't go on | `cannot reach the database` |

Linux system logs have eight levels, from 0 to 7: `emerg`, `alert`, `crit`, `err`, `warning`, `notice`, `info`, `debug`. `journalctl -p err` shows levels 0 to 3.

### Structured logs

Text is easy for people to read, but hard to search across twenty servers. Many teams write one JSON object per line instead:

```json
{"ts": "2026-01-31T09:30:01Z", "level": "ERROR", "event": "payment_failed", "purchase_id": 8812, "request_id": "8e03", "ms": 5003}
```

Tools such as CloudWatch, Loki or Elasticsearch can then answer "every failure for purchase 8812" directly. On the command line, use `jq`: `jq -r 'select(.level=="ERROR") | .event' app.log`.

**What makes a log line useful at 3 a.m.?** Compare `Error occurred` with `payment failed purchase_id=8812 provider=acme status=504 after=5003ms attempt=3/3`. Include *what* was being done, *to which record* and *what came back*.

## Check yourself

??? question "`python app.py > app.log` runs, but the traceback appears on the screen and not in the file. Why?"
    Tracebacks go to stderr, and only stdout was redirected. Add `2>&1` at the end.

??? question "A background Python program's log stays empty for minutes, then fills all at once. Why?"
    Python saves up `print` output when it isn't writing to a terminal. Run `python -u`, set `PYTHONUNBUFFERED=1`, or use `logging`, which writes each line straight away.

## Related
[Jobs & signals](jobs-signals.md) · [Shell scripting](shell-scripting.md) · [Processes](processes.md) · [Error handling (FastAPI)](../fastapi/error-handling.md)

## Sources
- [GNU Bash manual: Redirections](https://www.gnu.org/software/bash/manual/bash.html#Redirections) · [Pipelines](https://www.gnu.org/software/bash/manual/bash.html#Pipelines)
- Linux manual: [tail(1)](https://man7.org/linux/man-pages/man1/tail.1.html) · [nohup(1)](https://man7.org/linux/man-pages/man1/nohup.1.html)
- Python docs: [Logging HOWTO](https://docs.python.org/3/howto/logging.html)
