# Background jobs, signals, `kill` & `nohup`

!!! abstract "Definition"
    - **Signal:** a **short message the kernel delivers to a process**, such as "please stop" (`SIGTERM`) or "die now" (`SIGKILL`).
    - **`kill PID`** sends a signal, by default SIGTERM. It doesn't necessarily kill.
    - **Job:** a command started from your shell. **`&`** runs it in the background.
    - **`nohup`** keeps it running after you log out. For real services, use **systemd**.

??? quote "Official wording: Job control"
    "Job control refers to the ability to selectively stop (suspend) the execution of processes and
    continue (resume) their execution at a later point." ([Bash manual §7.1](https://www.gnu.org/software/bash/manual/bash.html#Job-Control-Basics))

??? quote "Official wording: nohup"
    "Run COMMAND, ignoring hangup signals." "If standard output is a terminal, append output to 'nohup.out'."
    ([nohup(1)](https://man7.org/linux/man-pages/man1/nohup.1.html))

A server must keep running after you close the terminal, and you must be able to stop it **cleanly**. This page covers how to do both.

!!! tip "In plain words"
    SIGTERM is "please finish up, we're closing". SIGKILL is cutting the power. The first lets people save their work.

## Foreground, background, suspended
```bash
python3 loop.py              # foreground: the terminal is busy until it ends
python3 loop.py &            # background: prints [1] 2988 (job number, PID); you get the prompt back
jobs -l                      # jobs started from THIS shell, with PIDs
# Ctrl-Z                     # suspend the foreground job (SIGTSTP) → "Stopped"
bg %1                        # resume job 1 in the background
fg %1                        # bring job 1 to the foreground (then Ctrl-C to interrupt)
```
> `fg`: "Resume the job *jobspec* in the foreground and make it the current job."
> `bg`: "Resume each suspended job *jobspec* in the background, as if it had been started with '&'."
> "Typing the suspend character (typically '^Z', Control-Z) while a process is running stops that process and returns control to Bash."

`jobs`, `fg` and `bg` only know about jobs **of the current shell**. From another terminal, use the PID with `kill`.

```mermaid
stateDiagram-v2
  [*] --> Foreground: command
  [*] --> Background: command &
  Foreground --> Stopped: Ctrl-Z
  Stopped --> Background: bg
  Stopped --> Foreground: fg
  Background --> Foreground: fg
  Foreground --> [*]: Ctrl-C or finished
  Background --> [*]: kill or finished
```

**Save the day:** you started a three-hour job and forgot the `&`. Press Ctrl-Z, type `bg`, then `disown`. It now runs in the background and survives logout. Its output still goes to that terminal, though, so it can't be read later.

## Signals
A **signal** is a small asynchronous notification that the kernel delivers to a process. Most can be **caught** by the program
(to clean up), but "The signals SIGKILL and SIGSTOP cannot be caught, blocked, or ignored." ([signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html))

| Signal | No. | Default action | signal(7) description | Typical source |
|--------|-----|----------------|-----------------------|----------------|
| `SIGHUP` | 1 | terminate | "Hangup detected on controlling terminal or death of controlling process" | closing the terminal or SSH session; many daemons treat it as "reload config" |
| `SIGINT` | 2 | terminate | "Interrupt from keyboard" | **Ctrl-C** (Python raises `KeyboardInterrupt`) |
| `SIGKILL` | 9 | terminate | "Kill signal" | `kill -9 PID`: immediate, **no cleanup possible** |
| `SIGTERM` | 15 | terminate | "Termination signal" | `kill PID` (the **default**): polite request to shut down |
| `SIGTSTP` | 20 | stop | "Stop typed at terminal" | **Ctrl-Z** (can be caught) |
| `SIGSTOP` | 19 | stop | "Stop process" | `kill -STOP PID` (cannot be caught) |
| `SIGCONT` | 18 | continue | "Continue if stopped" | `fg`, `bg`, `kill -CONT PID` |
| `SIGQUIT` | 3 | terminate + core dump | "Quit from keyboard" | **Ctrl-\\**; Python can print every thread's position with `faulthandler` |
| `SIGABRT` | 6 | terminate + core dump | "Abort signal from abort(3)" | the program stopped itself after a serious error |
| `SIGUSR1` / `SIGUSR2` | 10 / 12 | terminate | "User-defined signal" | whatever the program decides; nginx reopens its logs on `USR1` |
| `SIGSEGV` | 11 | terminate + core dump | "Invalid memory reference" | a bug in C code ("segmentation fault") |
| `SIGPIPE` | 13 | terminate | "Broken pipe: write to pipe with no readers" | `yes \| head -1` |
| `SIGALRM` | 14 | terminate | "Timer signal from alarm(2)" | a timer set by the program |
| `SIGCHLD` | 17 | ignore | "Child stopped or terminated" | a child process ended |

(Numbers shown are for x86/ARM Linux; prefer names, which are portable.)

```bash
kill 2988                 # = kill -TERM 2988 = kill -15 2988   ← try this first
kill -INT 2988            # like Ctrl-C
kill -9 2988              # last resort: SIGKILL
kill -0 2988              # sends nothing; exit status says whether the PID exists
pkill -f graceful_worker  # signal by command-line pattern
kill -l                   # list signal names
```

**The exit code tells you which signal ended a process:** 128 + the signal number.

| Exit code | Signal | Usual story |
|:---------:|--------|-------------|
| 130 | SIGINT (2) | someone pressed Ctrl-C |
| 134 | SIGABRT (6) | the program aborted |
| 137 | SIGKILL (9) | `kill -9`, or out of memory |
| 139 | SIGSEGV (11) | crash in C code |
| 143 | SIGTERM (15) | a normal stop request |

**Always SIGTERM first**, give the process a few seconds, and only then SIGKILL. `kill -9` can leave half-written files,
open DB transactions and stale lock files behind. Docker, systemd and Kubernetes follow the same pattern: SIGTERM, a grace period, then SIGKILL.

```mermaid
sequenceDiagram
  participant O as systemd, Docker or you
  participant P as Your program
  O->>P: SIGTERM
  Note over P: stop taking new work
  Note over P: finish the current job
  Note over P: close connections
  alt finished within the grace period
    P-->>O: exit 0
  else still running
    O->>P: SIGKILL
    Note over P: gone at once,<br/>work in progress is lost
  end
```

Grace periods by default: **10 s** for `docker stop`, **30 s** for Kubernetes and **90 s** for systemd. If your jobs take longer than that, raise the limit or split them into smaller steps.

## Graceful shutdown in Python
> "Python signal handlers are always executed in the main Python thread of the main interpreter, even if the signal was
> received in another thread." ([Python docs: signal](https://docs.python.org/3/library/signal.html))

```python
import signal, time
running = True

def handle_stop(signum, frame):
    global running          # without 'global', this would only create a local variable
    running = False         # just set a flag; do the real work in the main loop

signal.signal(signal.SIGTERM, handle_stop)
signal.signal(signal.SIGINT, handle_stop)

while running:
    do_one_job()
    time.sleep(1)
close_connections()         # cleanup runs because we exit the loop normally
```
Full version: [`examples/linux/graceful_worker.py`](../examples.md#graceful_worker). Test run (SIGTERM sent after about 3 s):
```
INFO processing job 3
INFO received SIGTERM, finishing current job...
INFO cleanup done, exiting
```
Uvicorn does the same: on SIGTERM or SIGINT it stops accepting connections and finishes in-flight requests.

!!! note "Why only set a flag?"
    A signal can arrive between any two steps, even halfway through writing a file. Doing real work in the handler risks running on half-finished data. Setting a flag is safe, and the loop reacts at a moment you've chosen.

One detail: with `time.sleep(60)` in the loop, shutdown can take up to 60 seconds, because Python goes back to sleeping after the handler returns. Use `threading.Event` instead. `stop.wait(60)` ends as soon as the handler calls `stop.set()`.

## Surviving logout: `nohup`, `&`, `disown`
Closing a terminal sends **SIGHUP** to its jobs, and by default that kills them. Options, from simplest to most robust:

```bash
nohup python3 graceful_worker.py &                           # ignores SIGHUP; output → nohup.out
nohup python3 graceful_worker.py > app.log 2>&1 < /dev/null &   # better: your own log file
echo $! > app.pid                                            # $! = PID of the last background job
disown %1                                                    # remove an already-running job from the shell's table
```
For real services use a **supervisor**: a `systemd` unit (`Restart=on-failure`, logs in `journalctl`), Docker, or
`tmux`/`screen` for interactive sessions. ⚠ `nohup.out` grows forever. It can fill the disk ("no space left on
device"), so redirect to a log you rotate. See [Logs & redirection](redirection-logs.md).

### Worked example: a systemd service

This is what "run it properly" looks like. Create `/etc/systemd/system/worker.service`:

```ini
[Unit]
Description=Ticket email worker
After=network-online.target
Wants=network-online.target

[Service]
User=myapp
WorkingDirectory=/srv/myapp
EnvironmentFile=/srv/myapp/.env
ExecStart=/srv/myapp/.venv/bin/python graceful_worker.py
Restart=on-failure
RestartSec=5
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload            # after every change to the file
sudo systemctl enable --now worker      # start now and at each boot
systemctl status worker
journalctl -u worker -f                 # follow its output
```

| | `nohup … &` | `tmux` | systemd | Docker |
|-|:-----------:|:------:|:-------:|:------:|
| Survives logout | ✔ | ✔ | ✔ | ✔ |
| Restarts after a crash | ✘ | ✘ | ✔ | with a restart policy |
| Starts at boot | ✘ | ✘ | ✔ | with a restart policy |
| Manages logs | ✘ | ✘ | ✔ | ✔ |
| Good for | a one-off job | working over SSH | services on a server | packaged apps |

## Check yourself

??? question "`kill 4242` seems to do nothing. Give three possible reasons."
    It's still finishing its work; it ignores or handles SIGTERM without exiting; or it's stopped (state T) and will only react after `kill -CONT 4242`. Wait and look before using `-9`.

??? question "Your app in Docker always takes exactly 10 seconds to stop. Why?"
    It never reacts to SIGTERM, so Docker waits for the grace period and then kills it. Often the app was started through a shell that doesn't pass the signal on. Use the list form, `CMD ["python", "app.py"]`.

## Related
[Processes](processes.md) · [Logs & redirection](redirection-logs.md) · [Shell scripting](shell-scripting.md) · [ASGI & Uvicorn](../fastapi/asgi-uvicorn.md) · [Background tasks](../design/background-tasks.md)

## Sources
- Linux manual: [signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html) · [kill(1)](https://man7.org/linux/man-pages/man1/kill.1.html) · [nohup(1)](https://man7.org/linux/man-pages/man1/nohup.1.html)
- [GNU Bash manual: Job Control](https://www.gnu.org/software/bash/manual/bash.html#Job-Control)
- Python docs: [signal](https://docs.python.org/3/library/signal.html)
