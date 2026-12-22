# Shell scripting with Bash

!!! abstract "Definition"
    A **shell script** is a **text file of commands that the shell runs in order**. The first line, `#!/usr/bin/env bash`, says which program runs it.

    - **Exit code:** `0` = success, anything else = failure.
    - **Start with** `set -euo pipefail`, and **quote every variable**: `"$name"`.

??? quote "Official wording"
    "A shell script is a text file containing shell commands." "If the first line of a script begins with
    the two characters '#!', the remainder of the line specifies an interpreter for the program."
    ([Bash manual §3.8 Shell Scripts](https://www.gnu.org/software/bash/manual/bash.html#Shell-Scripts))

Scripts turn a checklist of commands (cd here, check this, start that, log it) into one **repeatable** command. That is the basis of
deployment automation, cron jobs, Docker entrypoints and CI steps.

!!! tip "In plain words"
    A script is the list of commands you'd type, saved so that you and everyone else can do it the same way every time, including at 3 a.m. when nobody's awake to type.

## Anatomy of a script
```bash
#!/usr/bin/env bash
# ↑ shebang: find bash via PATH (more portable than #!/bin/bash)
set -euo pipefail          # fail fast (explained below)

APP_DIR="${1:-$(pwd)}"     # first argument, default: the current directory
STARTED_AT="$(date '+%F %T')"
echo "starting in $APP_DIR at $STARTED_AT as $(whoami)"
```
Run it:
```bash
chmod +x start_app.sh      # once: make it executable (see Permissions)
./start_app.sh /home/ubuntu/app     # ./ because the current directory is not on PATH
bash start_app.sh          # alternative: no x bit needed
```

### Quoting: where most bugs come from

The shell splits unquoted variables at spaces and expands wildcards inside them:

```bash
file="my report.txt"
rm $file          # tries to remove "my" and "report.txt"  ✘
rm "$file"        # removes "my report.txt"                ✔
```

| Quotes | `$NAME` replaced? | Spaces kept? |
|--------|:-----------------:|:------------:|
| `"double"` | yes | yes |
| `'single'` | no, everything is literal | yes |
| none | yes, then split and expanded | no |

**Rule: put double quotes round every variable**, unless you know exactly why not.

## Building blocks

| Feature | Syntax | Notes |
|---------|--------|-------|
| variable | `NAME="value"` | **no spaces** around `=`; use with `"$NAME"` (always quote) |
| command substitution | `NOW="$(date)"` | "allows the output of a command to replace the command itself" |
| arguments | `$1 $2 … "$@"`, count `$#` | `"$@"` passes all arguments intact |
| default value | `${1:-default}` | use `default` if `$1` is unset or empty |
| exit status of last command | `$?` | `0` = success, anything else = failure |
| PID of last background job | `$!` | save it to stop the job later |
| arithmetic | `(( count++ ))`, `$(( a + b ))` | integers only |

| Special variable | Meaning |
|------------------|---------|
| `$0` | the script's name |
| `$1` … `$9`, `${10}` | arguments |
| `$#` | how many arguments |
| `"$@"` / `"$*"` | all arguments, separately / as one string |
| `$?` | exit code of the last command |
| `$$` / `$!` | this shell's PID / the last background job's PID |

| Expansion | Result for `f=/data/report.tar.gz` |
|-----------|-------------------------------------|
| `${f##*/}` | `report.tar.gz` (the file name) |
| `${f%/*}` | `/data` (the directory) |
| `${f%.gz}` | `/data/report.tar` |
| `${#f}` | `19` (the length) |
| `${f/data/tmp}` | `/tmp/report.tar.gz` |
| `${x:-default}` | `default` if `x` is unset or empty |
| `${x:?message}` | stops with an error if `x` is unset or empty |

### Conditions
```bash
if [[ ! -r config.yaml ]]; then
  echo "config missing or unreadable" >&2     # errors go to stderr
  exit 1
elif (( USAGE >= 90 )); then
  echo "disk almost full"
else
  echo "ok"
fi
```
> "Conditional expressions are used by the `[[` compound command … and the `test` and `[` builtin commands."
> ([Bash §6.4](https://www.gnu.org/software/bash/manual/bash.html#Bash-Conditional-Expressions))

| Test | True if |
|------|---------|
| `-e f` / `-f f` / `-d d` | exists / is a regular file / is a directory |
| `-r f` / `-w f` / `-x f` | readable / writable / executable by you |
| `-z "$s"` / `-n "$s"` | string empty / non-empty |
| `"$a" == "$b"` | strings equal |
| `(( n > 5 ))` | numeric comparison |

```mermaid
flowchart LR
  C["command"] --> E{exit status}
  E -- "0" --> T["then branch<br/>&& continues"]
  E -- "1 to 255" --> F["else branch<br/>|| continues"]
```

`if` doesn't test a true/false value. It runs a command and looks at its exit status. That's why this works without any brackets:

```bash
if grep -q "ERROR" app.log; then
  echo "errors found"
fi
```

### Loops and retries
```bash
for f in logs/*.log; do
  [[ -e "$f" ]] || continue                 # no match → the pattern stays literal; skip it
  echo "$f: $(wc -l < "$f") lines"
done

retries=0
until curl -fsS http://127.0.0.1:8000/health > /dev/null; do
  (( ++retries > 5 )) && { echo "service never came up" >&2; exit 1; }
  echo "waiting… ($retries)"; sleep 2
done
```

### Functions
```bash
log() { echo "$(date '+%F %T') $*"; }
log "deploy started"
```

### Reading a file line by line

```bash
while IFS= read -r line; do
  echo "server: $line"
done < servers.txt
```

`for x in $(cat file)` looks shorter, but splits at every space, not at every line.

### Options such as `--env prod`

```bash
ENVIRONMENT="staging"; DRY_RUN=false

while (( $# > 0 )); do
  case "$1" in
    --env)     ENVIRONMENT="${2:?--env needs a value}"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help) echo "usage: $0 [--env NAME] [--dry-run]"; exit 0 ;;
    *)         echo "unknown option: $1" >&2; exit 2 ;;
  esac
done
```

## Exit codes and `set -euo pipefail`
> "The exit status of an executed command is the value returned by the waitpid system call or equivalent function."
> Zero means success. Scripts should `exit 1` (or another non-zero value) on failure so that callers (CI, cron, systemd) notice.

| Option | Effect |
|--------|--------|
| `set -e` | "Exit immediately if a pipeline … returns a non-zero status" |
| `set -u` | using an unset variable is an error (catches typos like `$APP_DRI`) |
| `set -o pipefail` | a pipeline fails if **any** part fails, not just the last |

`cmd || handle_error` and `cmd && next_step` chain commands on failure or success.

| Exit code | Meaning |
|:---------:|---------|
| 0 | success |
| 1 | general error |
| 2 | wrong usage |
| 126 | found, but not executable |
| 127 | command not found |
| 128 + n | ended by signal *n*: 130 Ctrl-C, 137 killed, 143 terminated |

What those options change:

```mermaid
flowchart TB
  subgraph W["Without set -e"]
    direction TB
    w1["cd /srv/ap  (typo: fails)"] --> w2["rm -r build  runs in the WRONG folder"]
  end
  subgraph S["With set -e"]
    direction TB
    s1["cd /srv/ap  (typo: fails)"] --> s2["script stops here"]
  end
```

**`set -e` has gaps**, so don't rely on it alone. It's ignored for commands in an `if` condition or before `&&` and `||`. And `local x="$(cmd)"` hides a failure of `cmd`, so declare first and assign on the next line.

### Clean up, whatever happens

`trap … EXIT` runs when the script ends for almost any reason: success, an error or Ctrl-C. Only `kill -9` escapes it:

```bash
WORK="$(mktemp -d)"                    # a private temporary folder
trap 'rm -rf "$WORK"' EXIT

curl -fsS https://example.com/data.json -o "$WORK/data.json"
jq . "$WORK/data.json" > result.json
```

## Worked examples (tested)
- [`examples/linux/start_app.sh`](../examples.md#start_app): `cd` or exit, check that the file is readable, load `.env`, start with `nohup`, save the PID.
- [`examples/linux/stop_app.sh`](../examples.md#stop_app): SIGTERM, retry with `kill -0`, then SIGKILL as a last resort.
- [`examples/linux/disk_check.sh`](../examples.md#disk_check): threshold `if`, a `for` loop over logs, exit code 2 on warning.

```
$ ./start_app.sh
started PID 86604 at 2026-12-16 20:37:35 …; logs: …/app.log
$ ./stop_app.sh
stopped gracefully after 2 check(s)
```

**Lint your scripts** with [ShellCheck](https://www.shellcheck.net/). It catches unquoted variables and other common bugs.

### A template to start from

```bash
#!/usr/bin/env bash
# What this does, in one line. Usage: ./backup.sh SOURCE_DIR DEST_DIR
set -euo pipefail

log() { printf '%s %s\n' "$(date '+%F %T')" "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }

main() {
  (( $# == 2 )) || die "usage: $0 SOURCE_DIR DEST_DIR"
  local src="$1" dest="$2" out
  [[ -d "$src" ]] || die "no such directory: $src"
  command -v tar > /dev/null || die "tar is not installed"

  mkdir -p "$dest"
  out="$dest/backup-$(date '+%Y%m%d-%H%M%S').tar.gz"
  tar -czf "$out.partial" -C "$src" .
  mv "$out.partial" "$out"               # a half-written backup never gets the real name
  log "wrote $out"
}

main "$@"
```

Three habits worth copying: check the input first, write to a temporary name and rename at the end, and send messages to stderr so that stdout stays free for data.

### Running it on a schedule

```text
# crontab -e        minute hour day month weekday   command
30 2 * * *          /srv/scripts/backup.sh /srv/data /srv/backups >> /var/log/backup.log 2>&1
```

That's every day at 02:30. Cron runs with a very short `PATH` and starts in your home directory, so use absolute paths everywhere.

### When to stop using Bash

Once you need nested data, real error handling, or more than about 100 lines, use Python. Bash is excellent for starting programs and connecting them, and poor at logic.

## Check yourself

??? question "`count = 5` gives 'count: command not found'. Why?"
    With spaces, the shell sees a command named `count` with the arguments `=` and `5`. Write `count=5`.

??? question "A script works in your terminal but fails under cron with 'aws: command not found'. Why?"
    Cron's `PATH` is much shorter than yours. Use the full path (`/usr/local/bin/aws`) or set `PATH` at the top of the script.

## Related
[Environment variables](environment-variables.md) · [Jobs & signals](jobs-signals.md) · [Logs & redirection](redirection-logs.md) · [Permissions](permissions.md) · [curl](../tools/curl.md)

## Sources
- [GNU Bash manual](https://www.gnu.org/software/bash/manual/bash.html): §3.5.4 Command Substitution, §3.7.5 Exit Status, §3.8 Shell Scripts, §4.3.1 The Set Builtin, §6.4 Conditional Expressions
- [ShellCheck](https://www.shellcheck.net/)
