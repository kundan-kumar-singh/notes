# The filesystem, paths & everyday file commands

!!! abstract "Definition"
    The Linux **filesystem** is **one tree of directories starting at `/`**. Disks, USB sticks and network folders all appear somewhere inside it.

    - **Absolute path:** starts at `/`. **Relative path:** starts from where you are now.
    - **Almost everything is a file**, including devices and process information.

??? quote "Official wording"
    Linux has a single directory tree that starts at `/`, "the root directory." Standard locations are
    described in [hier(7)](https://man7.org/linux/man-pages/man7/hier.7.html), the manual page that follows the
    Filesystem Hierarchy Standard (FHS).

Unlike Windows (`C:\`, `D:\`), Linux has **one tree**. Disks and shared folders are *mounted* somewhere inside it.

```mermaid
flowchart LR
  R["/"] --> ETC["/etc<br/>settings"]
  R --> HOME["/home"]
  R --> VAR["/var"]
  R --> USR["/usr"]
  R --> TMP["/tmp<br/>temporary"]
  R --> PROC["/proc<br/>live system information"]
  HOME --> UB["/home/ubuntu<br/>your files, ~"]
  VAR --> LOG["/var/log<br/>logs"]
  VAR --> LIB["/var/lib<br/>databases, Docker"]
  USR --> BIN["/usr/bin<br/>commands"]
```

## Standard directories (from hier(7))

| Path | Purpose (hier(7) wording) |
|------|---------------------------|
| `/` | "the root directory" |
| `/bin`, `/usr/bin` | "executable programs" (commands: `ls`, `python3`) |
| `/etc` | "configuration files which are local to the machine" |
| `/home` | user home directories, e.g. `/home/ubuntu` |
| `/root` | "the home directory for the root user" |
| `/tmp` | "temporary files which may be deleted with no notice" |
| `/var` | "files which may change in size, such as spool and log files" → `/var/log` |
| `/opt` | "add-on packages" (third-party software) |
| `/dev` | "Special or device files, which refer to physical devices" |
| `/proc` | "information about running processes and the kernel" (a virtual filesystem) |
| `/sys` | hardware and drivers, as the kernel sees them (virtual) |
| `/run` | data about the running system, cleared at boot |
| `/usr` | installed programs, libraries and documentation |
| `/usr/local` | software you installed by hand |
| `/lib` | libraries needed by programs in `/bin` |
| `/sbin` | administration commands |
| `/boot` | the kernel and start-up files |
| `/srv` | data served by this machine, such as websites |
| `/mnt`, `/media` | where disks and USB sticks are mounted |

**Where to look first** on a server you don't know:

| I'm looking for | Try |
|-----------------|-----|
| a service's settings | `/etc/<name>/`, for example `/etc/nginx/` |
| its logs | `/var/log/<name>/`, or `journalctl -u <name>` |
| its data | `/var/lib/<name>/`, for example `/var/lib/postgresql/` |
| the program itself | `which <name>`, then `/usr/bin` or `/opt` |
| how it's started | `systemctl cat <name>` |

**The first letter of `ls -l` shows the file type:**

| Letter | Type | Example |
|:------:|------|---------|
| `-` | regular file | `notes.txt` |
| `d` | directory | `/etc` |
| `l` | symbolic link | `current -> v42` |
| `c` | character device | `/dev/null` |
| `b` | block device | `/dev/sda` |
| `s` | socket | `/run/docker.sock` |
| `p` | named pipe | made by `mkfifo` |

## Paths

| Symbol | Means | Example |
|--------|-------|---------|
| `/` at the start | absolute path from root | `/home/ubuntu/share/main.py` |
| no leading `/` | **relative** to the current directory | `share/main.py` |
| `~` | your home directory | `~/share` = `/home/ubuntu/share` |
| `.` | current directory | `./start_app.sh` |
| `..` | parent directory | `cd ..` |
| `-` (with `cd`) | previous directory | `cd -` |

Linux paths are **case-sensitive** (`Main.py` ≠ `main.py`) and use `/`, not `\`.

A relative path depends on where you are. That's a classic cause of "it works in my terminal, but not from cron": cron starts in a different directory. In scripts, use absolute paths or `cd` to a known place first.

## Navigate and inspect
```bash
pwd                      # print working directory: where am I?
cd /var/log              # absolute
cd ~/share               # home-relative
cd ..                    # up one level
cd -                     # back to where I was
ls                       # list
ls -l                    # long format: permissions, owner, size, date  → see Permissions
ls -a                    # include hidden "dotfiles" (.env, .gitignore, .bashrc)
ls -la                   # both
cat main.py              # print a file
less /var/log/syslog     # page through a long file (q to quit)
head -n 20 app.log; tail -n 20 app.log
```
> `ls -a`: "do not ignore entries starting with ." ([ls(1)](https://man7.org/linux/man-pages/man1/ls.1.html))

A name that starts with `.` is **hidden by convention** (`.env`, `.bashrc`, `.ssh/`). It isn't secret, just not listed by default.

### Wildcards are expanded by the shell

`rm *.log` never sees the `*`. The shell replaces it first, and `rm` receives a list of names:

| Pattern | Matches |
|---------|---------|
| `*` | any characters, except names starting with `.` |
| `?` | exactly one character |
| `[abc]`, `[0-9]` | one of these characters |
| `{dev,prod}` | not matching at all: it simply writes out both words |

Preview with `echo rm *.log` before running anything destructive.

## Create, copy, move, delete
```bash
mkdir logs                               # one directory
mkdir -p demo-linux/data/raw demo-linux/{logs,scripts}   # -p: parents as needed, no error if it exists
touch notes.txt                          # create an empty file (or update its timestamp)
cp a.txt b.txt                           # copy file
cp -r test-folder ~/share/               # copy a DIRECTORY: needs -r (recursive)
mv a.txt archive/                        # move (also used to rename)
mv old.txt new.txt
rm notes.txt
rm -r old-folder                         # delete a directory tree. There is no recycle bin!
rmdir empty-folder
```
> `mkdir -p`: "no error if existing, make parent directories as needed" ([mkdir(1)](https://man7.org/linux/man-pages/man1/mkdir.1.html))
> `touch`: "Update the access and modification times of each FILE to the current time"; a missing file is created ([touch(1)](https://man7.org/linux/man-pages/man1/touch.1.html))

!!! danger "Three habits that prevent disasters"
    - Before `rm -r something`, run `ls something`.
    - Never put an unchecked variable in a path. If `$DIR` is empty, `rm -rf "$DIR"/*` becomes `rm -rf /*`. Write `"${DIR:?not set}"/*`, which stops with an error instead.
    - A space in the wrong place changes everything: `rm -r ./build` and `rm -r . /build` are very different commands.

### Links: two names for one file

```mermaid
flowchart LR
  A["report.txt"] --> I["inode 5021<br/>the actual data"]
  B["hard.txt<br/>(hard link)"] --> I
  C["soft.txt<br/>(symbolic link)"] -- "points to the name" --> A
```

```bash
ln -s /srv/app/releases/v42 /srv/app/current     # a symbolic link: the kind you'll normally use
ls -l /srv/app/current                           # current -> /srv/app/releases/v42
```

Many deployments work this way: put the new version in its own folder, then switch the link. Rolling back is switching it again. If the target is deleted, a symbolic link is left broken.

## Find things
```bash
find . -maxdepth 2 -type f               # files up to 2 levels deep
find /var/log -name "*.log" -mtime -1    # .log files changed in the last day
grep -rn "DATABASE_URL" .                # search file contents recursively, with line numbers
du -sh *                                 # size of each item here
df -h                                    # free space per mounted filesystem
```
> `find`: "search for files in a directory hierarchy" ([find(1)](https://man7.org/linux/man-pages/man1/find.1.html))

### Worked example: the disk is full

```mermaid
flowchart TD
  A["No space left on device"] --> B["df -h<br/>which disk is full?"]
  B --> C{Use% at 100?}
  C -- no --> I["df -i<br/>too many tiny files?"]
  C -- yes --> D["sudo du -xh --max-depth=1 / | sort -h<br/>which folder is biggest?"]
  D --> E["repeat inside the biggest folder"]
  E --> F{Found a huge log?}
  F -- yes --> G["truncate -s 0 app.log<br/>then set up rotation"]
  F -- "no, du and df disagree" --> H["sudo lsof +L1<br/>deleted files still open"]
```

The last branch puzzles many people. Deleting a file that a program still has open **doesn't free the space** until that program closes it. That's why you empty a busy log with `truncate` rather than delete it.

## Editing files in the terminal
`nano file` is the easiest (Ctrl-O saves, Ctrl-X exits). `vim` is everywhere (`i` to insert, `Esc :wq` to save and quit).

## Check yourself

??? question "You're in `/home/ubuntu/app/src`. Where does `../../logs` point?"
    `/home/ubuntu/logs`. The first `..` goes to `app`, and the second to `ubuntu`.

??? question "Why does `cp folder backup/` fail?"
    `cp` leaves out directories unless you add `-r`, so that you don't copy a large tree by accident.

## Related
[Permissions](permissions.md) · [Users & groups](users-groups.md) · [Shell scripting](shell-scripting.md) · [Logs & redirection](redirection-logs.md) · [S3 "folders" are not folders](../cloud/s3.md#keys-prefixes-and-the-folder-illusion)

## Sources
- Linux manual: [hier(7)](https://man7.org/linux/man-pages/man7/hier.7.html) · [ls(1)](https://man7.org/linux/man-pages/man1/ls.1.html) · [mkdir(1)](https://man7.org/linux/man-pages/man1/mkdir.1.html) · [touch(1)](https://man7.org/linux/man-pages/man1/touch.1.html) · [cp(1)](https://man7.org/linux/man-pages/man1/cp.1.html) · [find(1)](https://man7.org/linux/man-pages/man1/find.1.html)
- Linux manual: [path_resolution(7)](https://man7.org/linux/man-pages/man7/path_resolution.7.html)
