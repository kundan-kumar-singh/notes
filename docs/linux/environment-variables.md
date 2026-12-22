# Environment variables: `export`, `.env` & `os.environ`

!!! abstract "Definition"
    An **environment variable** is a **`NAME=value` text setting that a process receives when it starts** and passes to the programs it starts.

    - **Set:** `export NAME=value`. **Read:** `"$NAME"` in the shell, `os.environ["NAME"]` in Python.
    - **Always text.** `"false"` is not `False`.
    - **Used for** settings that change between machines, and for secrets that must stay out of the code.

??? quote "Official wording"
    "When a program is invoked it is given an array of strings called the *environment*. This is a list of
    name-value pairs, of the form `name=value`." ([Bash manual §3.7.4 Environment](https://www.gnu.org/software/bash/manual/bash.html#Environment))

??? quote "Official wording: Python"
    `os.environ` is "A mapping object where keys and values are strings that represent the process environment."
    ([Python docs: os](https://docs.python.org/3/library/os.html#os.environ))

Environment variables configure **the same code** differently per environment (dev, staging, prod) without changing
the code, and they keep **secrets out of the repository**. This is factor III of the [Twelve-Factor App](https://12factor.net/config):
"Store config in the environment."

!!! tip "In plain words"
    The code is the recipe, and environment variables are notes stuck on the fridge: "tonight, 4 people, no nuts". Same recipe, different evening.

```mermaid
flowchart LR
  C["One build of the code"] --> D["dev<br/>DATABASE_URL = local<br/>DEBUG = true"]
  C --> S["staging<br/>DATABASE_URL = staging-db<br/>DEBUG = false"]
  C --> P["production<br/>DATABASE_URL = prod-db<br/>DEBUG = false"]
```

A good test from the Twelve-Factor App: could you make the repository public right now without exposing a password? If not, some configuration is in the wrong place.

## Shell variable vs environment variable
```bash
APP_ENV=development          # shell variable: only THIS shell sees it
python3 -c 'import os; print(os.getenv("APP_ENV"))'    # → None  (child process doesn't get it)

export APP_ENV=development   # now part of the environment → inherited by child processes
python3 -c 'import os; print(os.getenv("APP_ENV"))'    # → development

APP_ENV=staging python3 main.py   # set it for ONE command only
```
> `export`: "Mark each *name* to be passed to subsequently executed commands in the environment."

Inheritance goes **parent → child only**. A child (your Python script) can't change the parent shell's environment, and
`export` in one terminal doesn't affect another terminal.

```bash
echo "$APP_ENV"     # read one
env | sort          # list all exported variables (printenv does the same)
unset APP_ENV       # remove
echo "$PATH"        # where the shell looks for commands, separated by :
echo "$HOME" "$USER" "$PWD"
```

```mermaid
flowchart TB
  B["bash<br/>APP_ENV=development (exported)<br/>note=hello (not exported)"]
  B -- "copy" --> P["python3 main.py<br/>sees APP_ENV<br/>doesn't see note"]
  P -- "copy" --> C["a subprocess<br/>sees APP_ENV"]
  P -. "changes never travel up" .-> B
```

Each child receives a **copy**, made when it starts. So changing a variable has no effect on programs that are already running: restart them.

| Common variable | Meaning |
|-----------------|---------|
| `PATH` | folders searched for commands |
| `HOME`, `USER`, `PWD`, `SHELL` | home folder, user name, current folder, login shell |
| `LANG`, `LC_ALL` | language and number format |
| `TZ` | time zone, such as `Asia/Kolkata` |
| `EDITOR` | the editor that `git`, `crontab -e` and others open |
| `TMPDIR` | where temporary files go |
| `HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY` | proxy settings; `curl` accepts `http_proxy` only in lower case |
| `PYTHONUNBUFFERED=1` | print immediately; useful in containers |
| `PYTHONPATH` | extra folders for `import` |
| `VIRTUAL_ENV` | the active Python environment |
| `AWS_PROFILE`, `AWS_REGION` | AWS CLI and SDK settings |

**`PATH` deserves a closer look.** When you type `python3`, the shell looks through the folders in `PATH` from left to right and runs the first match. "I installed it, but the old version runs" usually means the order is wrong:

```bash
type -a python3                       # every match, in order
export PATH="$HOME/.local/bin:$PATH"  # put yours in front, and keep the rest
```

## Reading them in Python
```python
import os
env = os.getenv("APP_ENV", "development")        # with a default; returns None if no default is given
db_url = os.environ["DATABASE_URL"]               # required: KeyError if missing, so fail fast at startup
debug = os.getenv("DEBUG", "false").lower() == "true"   # everything is a STRING; convert yourself
```
> `os.getenv(key, default=None)`: "Return the value of the environment variable *key* as a string if it exists, or *default* if it doesn't."

For typed, validated settings in FastAPI projects, use **pydantic-settings** (`BaseSettings`), which applies
[Pydantic](../fastapi/pydantic.md) validation to environment variables.

### Read once, check at the start

Scattered `os.getenv` calls mean you discover a missing setting when that line finally runs. Collect them in one place, and fail immediately with a clear message:

```python
import os
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)      # keep it out of logs and tracebacks
    debug: bool
    port: int

def load_settings(env=os.environ) -> Settings:
    missing = [k for k in ("DATABASE_URL",) if not env.get(k)]
    if missing:
        raise SystemExit(f"Missing environment variables: {', '.join(missing)}")
    return Settings(
        database_url=env["DATABASE_URL"],
        debug=env.get("DEBUG", "false").lower() in {"1", "true", "yes"},
        port=int(env.get("PORT", "8000")),
    )
```

Because `env` is a parameter, tests can pass in a plain dictionary. **The classic trap** is `if os.getenv("DEBUG"):`, which is true for `DEBUG=false`, because `"false"` is a non-empty string.

## `.env` files
A `.env` file is a plain text file of `KEY=value` lines. It is a **convention**: neither the shell nor Python reads it automatically.
```bash
# .env   (add to .gitignore! never commit secrets)
APP_ENV=staging
DATABASE_URL=postgresql://app:secret@db.example.com:5432/app
```
Load it:
```bash
set -a; source .env; set +a     # set -a: every variable defined from now on is exported
```
> `set -a`: "Each variable or function that is created or modified is given the export attribute and marked for export to
> the environment of subsequent commands." `source` (or `.`) runs the file **in the current shell**, so its variables stay.

In Python, use `python-dotenv` (`load_dotenv()`), or pydantic-settings with `env_file=".env"`.

Commit a **`.env.example`** with the names but no real values, so that new teammates know what to set:

```bash
# .env.example   (safe to commit)
APP_ENV=development
DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/app
```

!!! danger "You committed a secret. Now what?"
    1. **Cancel it now** at the provider, and create a new one. This is the only step that really fixes it.
    2. Add the file to `.gitignore` and stop tracking it: `git rm --cached .env`.
    3. Check the provider's logs for use you don't recognise.

    Deleting the file in a new commit doesn't help on its own, because it stays in the history. Bots find keys pushed to public repositories within minutes.

## Making them permanent
- Per user: append `export NAME=value` to `~/.bashrc` (interactive shells) or `~/.profile`.
- Per service: `Environment=`/`EnvironmentFile=` in a systemd unit, `-e`/`--env-file` for Docker.
- In AWS: instance or Lambda configuration and **Secrets Manager / SSM Parameter Store** for secrets.
  [AWS CLI](../cloud/aws-cli.md) credentials themselves can come from `AWS_ACCESS_KEY_ID`, `AWS_PROFILE` and similar variables.

```mermaid
flowchart TD
  A{Is it a secret?} -- no --> B["Plain environment variable<br/>or a config file in Git"]
  A -- yes --> C{Where does the app run?}
  C -- "my laptop" --> D[".env, ignored by Git"]
  C -- "one server" --> E["EnvironmentFile, chmod 600"]
  C -- "AWS" --> F["Secrets Manager or SSM,<br/>read using an IAM role"]
```

**Environment variables aren't a safe.** Root and the same user can read them in `/proc/<PID>/environ`, child processes inherit them, and error-reporting tools sometimes send them along. For high-value secrets, fetch them from a secrets manager when the app starts.

## Check yourself

??? question "You run `./setenv.sh`, which contains `export A=1`. Afterwards `$A` is empty. Why?"
    The script ran in a child process, and its changes ended with it. Use `source setenv.sh` to run it in the current shell.

??? question "You change `.env` while the server is running. Nothing happens. Why?"
    The environment is copied when the process starts. Restart it.

## Related
[Shell scripting](shell-scripting.md) · [Processes](processes.md) · [AWS CLI (credentials)](../cloud/aws-cli.md) · [RDS (connection settings)](../cloud/rds.md) · [Pydantic](../fastapi/pydantic.md)

## Sources
- [GNU Bash manual: Environment](https://www.gnu.org/software/bash/manual/bash.html#Environment) · [Bourne Shell Builtins (export)](https://www.gnu.org/software/bash/manual/bash.html#Bourne-Shell-Builtins) · [The Set Builtin](https://www.gnu.org/software/bash/manual/bash.html#The-Set-Builtin)
- Linux manual: [environ(7)](https://man7.org/linux/man-pages/man7/environ.7.html)
- Python docs: [os.environ / os.getenv](https://docs.python.org/3/library/os.html#os.environ)
- [The Twelve-Factor App: III. Config](https://12factor.net/config) · [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
