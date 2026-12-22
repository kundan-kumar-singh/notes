# Processes, PIDs & ports: `ps`, `pstree`, `top`, `ss`

!!! abstract "Definition"
    A **process** is a **running program**. The kernel gives each one a number, the **PID**, and remembers which process started it, the **PPID**.

    - **See them:** `ps aux`, `top`, `pgrep -af name`.
    - **See who is using a port:** `sudo ss -tlpn`.
    - **Service (daemon):** a process that runs in the background, usually managed by `systemd`.

??? quote "Official wording"
    "Each process has a unique nonnegative integer identifier that is assigned when the process is created"
    (the **PID**). The **PPID** "identifies the process that created this process."
    ([credentials(7)](https://man7.org/linux/man-pages/man7/credentials.7.html))

> "ps displays information about a selection of the active processes." ([ps(1)](https://man7.org/linux/man-pages/man1/ps.1.html))

Every running program is a process with a PID. Processes form a **tree**: your terminal's shell is a process, and when
you run `python3 main.py` the shell creates a **child** process whose PPID is the shell's PID.

```
systemd(1)─┬─sshd───sshd───bash(11118)───python3(11502)     ← your script, child of your shell
           ├─postgres───…
           └─…
```

```mermaid
sequenceDiagram
  participant B as bash (PID 11118)
  participant C as copy of bash (PID 11502)
  participant P as python3 (PID 11502)
  B->>C: fork: make a copy of myself
  C->>P: exec: replace the copy with python3
  Note over P: same PID, new program
  B->>B: wait
  P-->>B: exit status 0
  Note over B: show the prompt again
```

Two steps, **fork** and **exec**, start almost every program. This is why a child [inherits](environment-variables.md) its parent's variables, user and current directory: it began as a copy.

## Looking at processes
```bash
echo $$                                  # PID of the current shell
ps                                       # processes in this terminal
ps -o pid,ppid,tty,time,cmd              # choose columns (comma-separated, NO spaces)
ps aux                                   # every process, BSD style: USER PID %CPU %MEM … COMMAND
ps -ef                                   # every process, standard style: UID PID PPID … CMD
ps aux | grep '[p]ython'                 # find python processes (the [p] trick hides the grep itself)
pgrep -af python                         # same, cleaner: PID + full command
pstree -p                                # the tree, with PIDs
pstree -p $$                             # just your shell's subtree
top                                      # live view (q quits); htop is a friendlier alternative
```
> `pstree` "shows running processes as a tree." ([pstree(1)](https://man7.org/linux/man-pages/man1/pstree.1.html))

Useful `ps` columns: `PID`, `PPID`, `USER`, `%CPU`, `%MEM`, `STAT` (R running, S sleeping, T stopped, Z zombie), `TTY`, `CMD`.

### Process states

```mermaid
stateDiagram-v2
  [*] --> Running: started
  Running --> Sleeping: waits for input or a timer
  Sleeping --> Running: it arrives
  Running --> Stopped: Ctrl-Z
  Stopped --> Running: fg or bg
  Running --> Zombie: exits
  Zombie --> [*]: parent collects the exit status
```

| `STAT` | Meaning | Worry? |
|--------|---------|--------|
| `S` | sleeping, waiting for something | no, most processes are |
| `R` | running or ready to run | only if it never stops |
| `D` | waiting for a disk or network drive, can't be interrupted | yes, if it stays: storage trouble |
| `T` | stopped | did someone press Ctrl-Z? |
| `Z` | zombie: finished, but its parent hasn't noticed | a few are harmless; many mean a buggy parent |
| `I` | an idle kernel thread | no |

Extra letters may follow: `s` leads a session, `l` has several threads, `+` is in the foreground, `<` has high priority, and `N` low priority. So `Ssl` is an ordinary background service.

You can't kill a zombie because it's already dead. Restart its parent.

### Reading `top`

```text
top - 10:42:07 up 12 days,  load average: 3.90, 2.10, 1.05
%Cpu(s): 12.0 us,  3.0 sy, 25.0 id, 60.0 wa
MiB Mem :  3900.0 total,   120.0 free,  3300.0 used,   480.0 buff/cache,   350.0 avail Mem
    PID USER   %CPU %MEM COMMAND
  11502 ubuntu  98.7 41.2 python3
```

- `us` is your programs, `sy` the kernel, `id` idle. **`wa` is waiting for the disk.** At 60%, faster processors won't help; the disk is the problem.
- For memory, look at **avail**, not free. Linux uses spare memory as a disk cache and gives it back when needed.
- `%CPU` is per core, so 400% means four cores fully used.
- Press `M` to sort by memory, `P` by CPU and `1` to see every core.

## "Which process is using port 8000?"
At a client site you will often find that the port your app needs is already taken.

> `ss` "is used to dump socket statistics." ([ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html))

```bash
ss -tulpn                    # -t TCP -u UDP -l listening -p process -n numeric ports
sudo ss -tlpn 'sport = :8000'
# State  Recv-Q Send-Q Local Address:Port  … Process
# LISTEN 0      2048   127.0.0.1:8000      … users:(("uvicorn",pid=11502,fd=3))
sudo lsof -i :8000           # alternative
curl -sI http://127.0.0.1:8000/docs     # is it actually answering?
```
The `Local Address` column ties back to [client/server & localhost](../web/client-server-localhost.md): `127.0.0.1:8000` accepts
connections only from the same machine, while `0.0.0.0:8000` listens on all interfaces. The second is required inside a
VM or on [EC2](../cloud/ec2.md), together with an open [security group](../cloud/vpc-security-groups.md).

Once you've found it, work out **what it is** before stopping it:

```mermaid
flowchart TB
  A["Address already in use: 8000"] --> B["sudo ss -tlpn 'sport = :8000'"]
  B --> C{What is it?}
  C -- "my own old server" --> D["kill PID, wait, try again"]
  C -- "a system service" --> E["sudo systemctl stop name<br/>(kill alone: it may restart)"]
  C -- "someone else's app" --> F["leave it alone,<br/>use another port"]
  C -- "nothing is listed" --> G["did you use sudo?<br/>is it inside a container?"]
```

## Process lifecycle in one line
**created** (fork/exec) → **running / sleeping** → maybe **stopped** (Ctrl-Z, SIGSTOP) → **terminated** (exit or signal) →
its parent collects the exit status. To stop or pause processes, see [Jobs & signals](jobs-signals.md).

## Debugging checklist
1. Is it running? `pgrep -af myapp`
2. Is it listening where I think? `ss -tlpn`
3. What is it printing? `tail -f app.log` ([logs](redirection-logs.md))
4. Is the machine starved? `top`, `free -h`, `df -h`
5. Who started it, and as which user? `ps -o user,pid,ppid,cmd -p <PID>`

## Services: `systemctl`

On a real server, important programs are started by **systemd**, which restarts them after a crash or reboot:

```bash
systemctl status nginx              # running? since when? last log lines
sudo systemctl restart nginx        # stop and start
sudo systemctl enable --now nginx   # start now AND at every boot
journalctl -u nginx --since "1 hour ago"
```

`start` and `enable` are different. A service that's started but not enabled works until the next reboot, then doesn't come back.

| `systemctl status` says | Meaning |
|-------------------------|---------|
| `active (running)` | working |
| `active (exited)` | ran once and finished successfully; normal for some units |
| `inactive (dead)` | not running |
| `activating (auto-restart)` | it keeps crashing and being restarted |
| `failed` | it crashed or couldn't start; read `journalctl -u name` |
| `enabled` / `disabled` | starts at boot / doesn't |
| `masked` | blocked from starting at all |

### Killed without a message?

If a process vanishes and its log just stops, Linux may have ended it because memory ran out:

```bash
journalctl -k | grep -iE 'out of memory|oom'
```

The exit code is 137 in that case (128 + 9, for signal 9). You'll meet this number often with containers.

## Check yourself

??? question "`ps aux | grep myapp` always shows one line, even when the app isn't running. Why?"
    That line is the `grep` itself. Use `pgrep -af myapp`.

??? question "What has PID 1, and why does it matter?"
    systemd on Ubuntu, the first process and the ancestor of all others. It also adopts processes whose parent has ended. In a container, PID 1 is your app, so it must handle SIGTERM itself.

## Related
[Jobs & signals](jobs-signals.md) · [Processes & threads (Python)](../concurrency/processes-threads.md) · [Client/server & localhost](../web/client-server-localhost.md) · [ASGI & Uvicorn](../fastapi/asgi-uvicorn.md)

## Sources
- Linux manual: [ps(1)](https://man7.org/linux/man-pages/man1/ps.1.html) · [pstree(1)](https://man7.org/linux/man-pages/man1/pstree.1.html) · [ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html) · [credentials(7)](https://man7.org/linux/man-pages/man7/credentials.7.html)
