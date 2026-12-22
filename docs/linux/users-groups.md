# Users, groups, root & `sudo`

!!! abstract "Definition"
    - **User:** an account with a number (UID). Every process runs as one.
    - **Group:** a named set of users that share access.
    - **root:** the administrator, UID 0, who may do anything.
    - **`sudo`:** runs **one command as another user**, normally root, and logs it.

??? quote "Official wording"
    "The `/etc/passwd` file is a text file that describes user login accounts for the system."
    ([passwd(5)](https://man7.org/linux/man-pages/man5/passwd.5.html)) "The `/etc/group` file is a text file that defines
    the groups on the system." ([group(5)](https://man7.org/linux/man-pages/man5/group.5.html))

??? quote "Official wording: sudo"
    "sudo allows a permitted user to execute a command as the superuser or another user, as specified by the
    security policy." ([sudo(8)](https://man7.org/linux/man-pages/man8/sudo.8.html))

Linux is multi-user. Every process runs **as some user**, and every file is **owned by a user and a group**.
[Permissions](permissions.md) decide what each of them may do.

!!! tip "In plain words"
    Users are people with name badges. Groups are departments. Root is the owner with a master key, and `sudo` is borrowing that key for one door, with the loan written in a book.

## Identities

| Concept | Meaning |
|---------|---------|
| **user** | an account: a name plus a numeric **UID** |
| **root** | the superuser, **UID 0**, who bypasses permission checks |
| **group** | a named set of users, with a numeric **GID** |
| **primary group** | the group a user's new files get by default (on Ubuntu, a group with the same name as the user) |
| **supplementary groups** | extra groups that grant shared access (`sudo`, `docker`, `ai-engineering`) |

```bash
whoami                     # ubuntu
id                         # uid=1000(ubuntu) gid=1000(ubuntu) groups=1000(ubuntu),27(sudo),…
id alice
groups                     # just the group names
getent passwd ubuntu       # ubuntu:x:1000:1000:Ubuntu:/home/ubuntu:/bin/bash
getent group sudo          # sudo:x:27:ubuntu
```
> `id`: "Print user and group information for each specified USER, or (when USER omitted) for the current process."

```mermaid
flowchart LR
  A[alice] --> G1["group: ai-engineering"]
  A --> G2["group: alice (primary)"]
  B[bob] --> G1
  W["www-data<br/>(service account)"] --> G3["group: www-data"]
  G1 -- "read and write" --> D["/srv/models"]
  G3 -- "read only" --> S["/srv/www"]
```

**Most accounts on a server aren't people.** `www-data`, `postgres` and similar exist so that each service runs with its own limited rights. If
someone breaks into the web server, they become `www-data`, not root. Their shell is usually `/usr/sbin/nologin`, so nobody can log in as them.

Create one for your own app:

```bash
sudo useradd --system --home-dir /srv/myapp --create-home --shell /usr/sbin/nologin myapp
sudo -u myapp ls /srv/myapp          # run a single command as that user
```

| UID range (Ubuntu) | Who |
|--------------------|-----|
| 0 | root |
| 1–999 | system accounts for services |
| 1000 and up | people |
| 65534 | `nobody`: an account with no rights |

| File | Contains |
|------|----------|
| `/etc/passwd` | users; readable by everyone |
| `/etc/shadow` | password hashes; root only |
| `/etc/group` | groups and members |
| `/etc/sudoers`, `/etc/sudoers.d/` | who may use `sudo`; edit with `visudo` |
| `/etc/skel/` | files copied into each new home directory |

### Reading `/etc/passwd`
```
ubuntu:x:1000:1000:Ubuntu:/home/ubuntu:/bin/bash
  │    │  │    │     │         │          └ login shell
  │    │  │    │     │         └ home directory
  │    │  │    │     └ comment (full name)
  │    │  │    └ primary GID
  │    │  └ UID
  │    └ "x" = the password hash is stored in /etc/shadow (readable only by root)
  └ username
```
`/etc/group` lines read `group_name:password:GID:member,member`.

## Managing users and groups (Ubuntu/Debian)
```bash
sudo adduser alice                    # interactive: creates home dir, asks for a password
sudo addgroup ai-engineering
sudo adduser alice ai-engineering     # add an existing user to a group (Debian helper)
sudo usermod -aG ai-engineering alice # same, portable: -a APPEND, -G supplementary groups
sudo usermod -aG sudo alice           # give alice sudo rights via the 'sudo' group
sudo passwd alice                     # set or change a password
sudo deluser alice; sudo delgroup ai-engineering
su - alice                            # switch user (asks for alice's password)
```
> `adduser` and `addgroup` "add users and groups to the system according to command line options and configuration
> information in /etc/adduser.conf." ([adduser(8)](https://manpages.ubuntu.com/manpages/noble/en/man8/adduser.8.html))
> `useradd` is the low-level tool; `adduser` is the friendlier wrapper.

⚠ `usermod -G group user` **without `-a`** *replaces* all supplementary groups, so the user may lose `sudo`. The manual: "`-a, --append`
Add the user to the supplementary group(s)." Group changes apply at the **next login** (`newgrp group` or log out and back in).

```mermaid
sequenceDiagram
  participant A as alice
  participant S as sudo
  participant L as Log
  participant R as Command as root
  A->>S: sudo systemctl restart nginx
  S->>S: is alice allowed? (/etc/sudoers)
  S->>A: ask for alice's own password
  A-->>S: password
  S->>L: alice ran: systemctl restart nginx
  S->>R: run with UID 0
  R-->>A: result
```

## Root and `sudo`
- Don't log in or work as root. Run **single commands** with `sudo` so they are logged and deliberate.
- `sudo` asks for **your** password, not root's. Who may use it is configured in `/etc/sudoers` (edit it only with
  `visudo`). On Ubuntu, members of the `sudo` group may run any command.
- The cloud version of the same idea is the [AWS root user vs IAM users](../cloud/iam.md#identities).

**A frequent surprise:** `sudo echo "x" > /etc/app.conf` fails with *Permission denied*. Your own shell opens the file for `>` **before** sudo starts. Use:

```bash
echo "x" | sudo tee /etc/app.conf          # add -a to append
```

**Limited sudo.** You can allow exactly one command, which is useful for a deploy account. Always edit with `visudo`, which refuses to save a broken file and so can't lock you out:

```text
# sudo visudo -f /etc/sudoers.d/deploy
deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart myapp
```

Be careful what you allow. Permission to run an editor, `find` or `docker` as root is effectively permission to do *anything*, because each can start a shell. Being in the `docker` group is therefore equal to being root.

| Command | Effect |
|---------|--------|
| `sudo cmd` | run one command as root |
| `sudo -u postgres cmd` | run it as another user |
| `sudo -i` | open a root login shell; leave with `exit` |
| `sudo -l` | list what you may run |
| `sudo -k` | forget the remembered password |
| `sudo !!` | repeat the last command with sudo |
| `su - alice` | become alice, with *alice's* password |

## Why groups matter
Give access to a **group**, not to individual people. When someone joins or leaves the team, you change one membership
instead of a hundred file permissions. AWS IAM groups, and RBAC in general, follow the same principle.

### Worked example: a shared team folder

Everyone in the team can edit each other's files, and nobody else can look inside:

```bash
sudo addgroup ai-engineering
sudo usermod -aG ai-engineering alice
sudo usermod -aG ai-engineering bob
sudo mkdir -p /srv/shared
sudo chgrp ai-engineering /srv/shared
sudo chmod 2770 /srv/shared        # 2 = setgid: new files get the FOLDER's group
```

Without the leading `2`, Alice's new files belong to group `alice`, and Bob can't open them. New files also need group write permission; see [umask](permissions.md#default-permissions-umask).

## Check yourself

??? question "You add yourself to the `docker` group, but still get 'permission denied'. Why?"
    Groups are read when you log in. Log out and back in, or run `newgrp docker` for the current shell. `id` shows what the session has now; `id yourname` shows what's configured.

??? question "Why is `sudo` better than everyone sharing the root password?"
    Each person uses their own password, each command is logged under their name, and you can remove one person without changing anything for the others.

## Related
[Permissions](permissions.md) · [IAM](../cloud/iam.md) · [Authentication vs authorization](../design/authentication-authorization.md) · [Processes](processes.md)

## Sources
- Linux manual: [passwd(5)](https://man7.org/linux/man-pages/man5/passwd.5.html) · [group(5)](https://man7.org/linux/man-pages/man5/group.5.html) · [id(1)](https://man7.org/linux/man-pages/man1/id.1.html) · [usermod(8)](https://man7.org/linux/man-pages/man8/usermod.8.html) · [useradd(8)](https://man7.org/linux/man-pages/man8/useradd.8.html) · [sudo(8)](https://man7.org/linux/man-pages/man8/sudo.8.html) · [credentials(7)](https://man7.org/linux/man-pages/man7/credentials.7.html)
- Ubuntu manual: [adduser(8)](https://manpages.ubuntu.com/manpages/noble/en/man8/adduser.8.html)
