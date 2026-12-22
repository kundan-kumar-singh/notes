# File permissions & ownership: `ls -l`, `chmod`, `chown`

!!! abstract "Definition"
    **Permissions** decide **who may read, write or execute a file**. There are three classes (**user, group, others**), and each has three bits (**r, w, x**).

    - **`chmod`** changes the bits. **`chown`** changes the owner and group.
    - **Numbers:** r = 4, w = 2, x = 1, added up per class. `640` = `rw-r-----`.

??? quote "Official wording"
    "chmod changes the file mode bits of each given file according to mode, which can be either a symbolic
    representation of changes to make, or an octal number representing the bit pattern for the new mode bits."
    ([chmod(1)](https://man7.org/linux/man-pages/man1/chmod.1.html))
    "chown changes the user and/or group ownership of each given file." ([chown(1)](https://man7.org/linux/man-pages/man1/chown.1.html))

!!! tip "In plain words"
    Every file has three doors: one for its owner, one for its group and one for everybody else. Each door has three locks: read, write and run.

## Reading `ls -l`
```
-rwxr-x--- 1 ubuntu ai-engineering 1532 Dec 14 10:02 main.py
│└┬┘└┬┘└┬┘   └─┬──┘ └─────┬──────┘
│ │  │  │      owner     group
│ │  │  └ others (everyone else): ---  nothing
│ │  └ group:  r-x  read + execute
│ └ user/owner: rwx  read + write + execute
└ type: -  file, d directory, l symlink
```

| Bit | On a file | On a directory |
|-----|-----------|----------------|
| `r` (4) | read contents | list names (`ls`) |
| `w` (2) | modify contents | create, delete or rename entries inside |
| `x` (1) | run as a program | enter it (`cd`) and reach things inside |

Linux checks **one** class: you are the owner → user bits; else in the group → group bits; else → others. `root` bypasses the check.

```mermaid
flowchart TD
  P["A process wants to open a file"] --> R{Is it root?}
  R -- yes --> OK["Allowed<br/>(running still needs an x bit)"]
  R -- no --> U{Does it own the file?}
  U -- yes --> UB["Use the OWNER bits, and stop"]
  U -- no --> G{Is it in the file's group?}
  G -- yes --> GB["Use the GROUP bits, and stop"]
  G -- no --> O["Use the OTHERS bits"]
```

"And stop" matters. If you own a file with mode `077`, you can't read it, even though everyone else can. Only your own door is checked.

**Directories follow the same letters with different meanings:**

| You want to | You need |
|-------------|----------|
| read `/srv/app/config.yaml` | `x` on `/`, `/srv` and `/srv/app`, and `r` on the file |
| delete that file | `w` and `x` on `/srv/app`. The file's own permissions **don't matter** |
| list the folder | `r` on `/srv/app` |

The second row surprises people: deleting changes the *folder's* list of names, not the file.

## `chmod`, symbolic form
> "The format of a symbolic mode is `[ugoa...][[-+=][perms...]...]`."

```bash
chmod u+x start_app.sh        # owner may execute
chmod g+x,o-r report.txt      # group +execute, others -read
chmod a=r public.txt          # everyone exactly read-only
chmod -R g+w shared/          # recursively
```
`u` user · `g` group · `o` others · `a` all; `+` add, `-` remove, `=` set exactly.

## `chmod`, numeric (octal) form
> "A numeric mode is from one to four octal digits (0-7), derived by adding up the bits with values 4, 2, and 1."

One digit per class, in the order user, group, others: r=4, w=2, x=1.

| Mode | Symbolic | Typical use |
|------|----------|-------------|
| `755` | `rwxr-xr-x` | scripts, directories others may enter |
| `644` | `rw-r--r--` | normal files |
| `700` | `rwx------` | private directory (`~/.ssh`) |
| `600` | `rw-------` | private file (`.env`, `~/.ssh/config`) |
| `400` | `r--------` | **SSH private key** (`key.pem`); ssh refuses keys that others can read |
| `777` | `rwxrwxrwx` | ⚠ almost never correct: anyone can modify it |

`chmod 7777` is a 4-digit mode. The leading digit sets the special bits setuid, setgid and sticky, which is not what you want.

| Digit | Bits | Allows |
|:-----:|:----:|--------|
| 0 | `---` | nothing |
| 1 | `--x` | execute only |
| 2 | `-w-` | write only |
| 3 | `-wx` | write and execute |
| 4 | `r--` | read only |
| 5 | `r-x` | read and execute |
| 6 | `rw-` | read and write |
| 7 | `rwx` | everything |

**Work one out by hand.** "I can read and write, my group can read, others nothing":

```text
owner:  r + w      = 4 + 2     = 6
group:  r          = 4         = 4
others: nothing    = 0         = 0
                                 → chmod 640 report.txt   → rw-r-----
```

**The special bits:**

| Bit | Example | Effect |
|-----|---------|--------|
| setgid on a folder | `chmod 2775 shared` | new files get the folder's group |
| sticky on a folder | `/tmp` is `1777` | only a file's owner may delete it |
| setuid on a program | `/usr/bin/passwd` is `4755` | runs with the owner's rights; dangerous on your own programs |

## Ownership: `chown` / `chgrp`
```bash
sudo chown alice report.txt                 # new owner
sudo chown alice:ai-engineering report.txt  # owner and group
sudo chown -R ubuntu:ubuntu ~/share/test-folder
sudo chgrp ai-engineering shared/
```
Only root can give a file away, so these usually need `sudo`. New files get your user and your **primary group**.

## Default permissions: umask

New files don't start at `777`. Programs ask for `666` for files and `777` for folders, and the **umask** removes bits from that:

```bash
umask            # 0002 or 0022 is typical
umask 077        # from now on in this shell, only I can access new files
```

| umask | New file | New folder |
|-------|----------|------------|
| `022` | `644` | `755` |
| `002` | `664` | `775` (suits team folders) |
| `077` | `600` | `700` (private) |

New files never start out executable. That's why every new script needs `chmod +x`.

## Typical debugging

| Symptom | Check | Fix |
|---------|-------|-----|
| `Permission denied` running `./script.sh` | `ls -l script.sh`: no `x` | `chmod u+x script.sh` (or run `bash script.sh`) |
| `cp: cannot create … Permission denied` | owner of the target directory | `sudo chown -R $USER: dir`, or copy somewhere you own |
| `WARNING: UNPROTECTED PRIVATE KEY FILE!` | `ls -l key.pem` shows `-rw-r--r--` | `chmod 400 key.pem` |
| Web server can't read your files | `namei -l /path/to/file` (permissions along the whole path) | `x` on every parent directory |

### Follow the trail

```mermaid
flowchart TD
  A[Permission denied] --> B["id<br/>who am I, in which groups?"]
  B --> C["namei -l /full/path/file<br/>check every folder on the way"]
  C --> D{A folder without x<br/>for me?}
  D -- yes --> E["chmod o+x or g+x that folder"]
  D -- no --> F{Which door applies<br/>to me: u, g or o?}
  F --> G["Missing r, w or x there?<br/>fix the owner or group first,<br/>then the bits"]
```

Don't reach for `chmod 777`. It makes the message go away by letting any user or any broken-into service change the file. Almost always, the real fix is the right **owner or group**.

If the permissions look right and it still fails: is the disk mounted read-only (`mount | grep ' ro'`)? Is there a `+` at the end of the mode in `ls -l`, meaning extra access rules (`getfacl file`)? Is a security system such as AppArmor blocking it (`journalctl -k | grep -i denied`)?

## Check yourself

??? question "What's `rwxr-x--x` in numbers?"
    751. Owner 4+2+1 = 7, group 4+1 = 5, others 1.

??? question "A colleague can't edit `plan.txt`, which is `rw-rw-r--` and belongs to `alice:alice`. What's the best fix?"
    Give the file a group you share, with `chgrp ai-engineering plan.txt`. The group bits already allow writing.

??? question "The script has `x`, but `./run.sh` says 'bad interpreter: No such file or directory'. What now?"
    That isn't about permissions. The first line names a program that doesn't exist, often because the file has Windows line endings. Fix it with `sed -i 's/\r$//' run.sh`.

## Related
[Users & groups](users-groups.md) · [Filesystem](filesystem.md) · [Shell scripting](shell-scripting.md) · [SSH](../tools/ssh.md) · [IAM policies](../cloud/iam.md)

## Sources
- Linux manual: [chmod(1)](https://man7.org/linux/man-pages/man1/chmod.1.html) · [chown(1)](https://man7.org/linux/man-pages/man1/chown.1.html) · [inode(7)](https://man7.org/linux/man-pages/man7/inode.7.html) (file type and mode bits) · [path_resolution(7)](https://man7.org/linux/man-pages/man7/path_resolution.7.html) (how permission checks happen)
