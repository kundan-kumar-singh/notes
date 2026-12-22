# SSH: secure remote login with keys

!!! abstract "Definition"
    **SSH** (Secure Shell) is a **protocol for logging in to a remote machine and running commands over an encrypted connection**, normally on port 22.

    - **Private key:** stays on your computer and proves who you are. **Public key:** goes on every server you may enter.
    - **`ssh`** logs in · **`scp`**, **`sftp`** and **`rsync`** copy files · **`-L`** tunnels a port.

??? quote "Official wording"
    "The Secure Shell (SSH) Protocol is a protocol for secure remote login and other secure network services
    over an insecure network." ([RFC 4251](https://www.rfc-editor.org/rfc/rfc4251.txt))

??? quote "Official wording: ssh -i"
    "Selects a file from which the identity (private key) for public key authentication is read."
    ([ssh(1), OpenSSH](https://man.openbsd.org/ssh))

SSH gives you a [shell](../linux/linux-vms.md) on a remote machine over an encrypted connection (TCP port **22**). It's how you
operate an [EC2](../cloud/ec2.md) instance or any Linux server.

!!! tip "In plain words"
    You give the server a padlock (the public key) and keep the only key that opens it (the private key). The server can check that you're able to open the padlock without ever seeing your key. You can hand out as many padlocks as you like.

## Key-based authentication

| File | Where | Secret? |
|------|-------|---------|
| **private key** (`demo-lab-key.pem`, `~/.ssh/id_ed25519`) | your machine | **yes**: never share or commit it |
| **public key** (`…pub`) | the server, in `~/.ssh/authorized_keys` of the login user | no |

When you connect, the server checks that you hold the private key that matches an authorised public key. No password crosses the network.
For EC2, AWS puts the key pair's public key on the instance at launch, and you download the private key (`.pem`) **once**.

```mermaid
sequenceDiagram
  participant C as Your laptop
  participant S as Server
  C->>S: connect to port 22
  S-->>C: my host key is ...
  Note over C: matches ~/.ssh/known_hosts?
  C->>S: agree on session keys
  Note over C,S: encrypted from here on
  C->>S: I'm ubuntu, with this public key
  Note over S: is it in authorized_keys?
  C->>S: signature made with the private key
  Note over S: check it with the public key
  S-->>C: welcome, here's a shell
```

There are **two** checks: you make sure it's the right server (`known_hosts`), and the server makes sure it's you (`authorized_keys`). The private key never leaves your laptop.

| Key type | Verdict |
|----------|---------|
| **ed25519** | the best default: short, fast, secure |
| **rsa** (3072 bits or more) | fine; use it when an old system needs it |
| **ecdsa** | works; ed25519 is usually preferred |
| **dsa** | obsolete, and removed from OpenSSH |
| **ed25519-sk** | the key needs a hardware security key to be present |

| File in `~/.ssh` | Contains | Mode |
|------------------|----------|:----:|
| `id_ed25519` | your private key | 600 |
| `id_ed25519.pub` | your public key | 644 |
| `authorized_keys` (on the server) | the public keys that may log in | 600 |
| `known_hosts` | fingerprints of servers you've visited | 644 |
| `config` | shortcuts and settings | 600 |
| the `.ssh` folder itself | | 700 |

| Login method | Security |
|--------------|----------|
| Password | weakest: it can be guessed; turn it off on servers |
| Key pair | strong; the standard choice |
| Certificate | an authority signs keys that expire; suits large teams |
| AWS Session Manager | no open port, access controlled by IAM |

### Make your own key

```bash
ssh-keygen -t ed25519 -C "laptop-2026"             # say yes to a passphrase
ssh-copy-id -i ~/.ssh/id_ed25519.pub user@server   # adds it to authorized_keys
ssh-add ~/.ssh/id_ed25519                          # type the passphrase once per session
```

Use **one key per device**, not one key copied everywhere. If a laptop is stolen, you remove a single line from `authorized_keys`. The passphrase protects the key file if someone copies it.

## Connecting
```bash
chmod 400 demo-lab-key.pem                          # required: ssh refuses keys others can read
ssh -i demo-lab-key.pem ubuntu@203.0.113.10         # user@host; the Ubuntu AMI user is "ubuntu"
ssh -i demo-lab-key.pem ubuntu@ec2-203-0-113-10.ap-south-1.compute.amazonaws.com
exit            # or Ctrl-D
```
First connection: `The authenticity of host … can't be established… Are you sure you want to continue connecting?`. Type `yes`.
The server's fingerprint is saved in `~/.ssh/known_hosts`, and a later mismatch warns you about a possible impersonation (or a
recreated server with the same IP).

Default usernames by AMI: Ubuntu → `ubuntu`, Amazon Linux → `ec2-user`, Debian → `admin`.

### Windows notes
Windows 10/11 include OpenSSH (`ssh` works in PowerShell). The Linux `chmod 400` does nothing for NTFS permissions there. Use
`icacls` to restrict the key to your user, or use `multipass transfer` to copy the key into the Ubuntu VM and SSH from there.

## Make it convenient: `~/.ssh/config`
```
Host demo-lab
    HostName 203.0.113.10
    User ubuntu
    IdentityFile ~/.ssh/demo-lab-key.pem
```
Now `ssh demo-lab` works. VS Code's **Remote - SSH** extension uses the same file to edit code directly on the server.

## Copying files
```bash
scp -i demo-lab-key.pem app.py ubuntu@203.0.113.10:/home/ubuntu/
scp -i demo-lab-key.pem ubuntu@203.0.113.10:/home/ubuntu/app.log .
rsync -avz -e "ssh -i demo-lab-key.pem" ./project/ ubuntu@203.0.113.10:~/project/
```

`scp` copies everything each time. `rsync` sends only the differences and can resume, so it's better for folders. With `rsync`, a trailing slash matters: `project/` copies the *contents*, while `project` copies the folder itself.

## Tunnelling (port forwarding)
```bash
ssh -i key.pem -L 5433:my-db.xxxx.rds.amazonaws.com:5432 ubuntu@<ec2-ip>
# now localhost:5433 on your laptop reaches a PRIVATE RDS instance through the EC2 "bastion"
```
With a tunnel the database never needs public access.

```mermaid
flowchart LR
  subgraph L["Your laptop"]
    P["psql → localhost:5433"]
  end
  subgraph V["Private network in AWS"]
    B["EC2 bastion<br/>port 22 open to you"]
    D[("RDS<br/>no public access")]
  end
  P == "encrypted SSH" ==> B
  B -- "port 5432" --> D
```

Read `-L 5433:db-host:5432` as "**my** port 5433 leads to db-host:5432, *as seen from the server*". The database sees the connection coming from the EC2 instance.

With `verify-full`, the name `localhost` won't match the database's certificate. Tell `psql` the real name and where to connect separately: `host=<rds-endpoint> hostaddr=127.0.0.1 port=5433`.

| Option | What it does | Example |
|--------|--------------|---------|
| `-L` | their port appears on your machine | reach a private database |
| `-R` | your port appears on their machine | show a colleague your local app |
| `-J` | go through one server to reach another | `ssh -J bastion app-server` |

## Troubleshooting

| Message | Fix |
|---------|-----|
| `Permission denied (publickey)` | wrong user (`ubuntu` vs `ec2-user`), wrong key, or key not passed with `-i` |
| `UNPROTECTED PRIVATE KEY FILE` | `chmod 400 key.pem` |
| `Connection timed out` | the [security group](../cloud/vpc-security-groups.md) has no port 22 rule from your IP, or the instance has no public IP |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | new server on the same IP: `ssh-keygen -R <host>` (after checking that it's expected) |
| Debug anything | `ssh -v …` (verbose) |

```mermaid
flowchart LR
  A[SSH fails] --> B{Which message?}
  B -- "timed out" --> C["Packets don't arrive:<br/>firewall, wrong IP, no public IP"]
  B -- "refused" --> D["The machine is there, but SSH isn't:<br/>still booting, or wrong port"]
  B -- "publickey denied" --> E["SSH answers, but doesn't accept you:<br/>wrong user or wrong key"]
  B -- "host key changed" --> F["Stop. New server on the same IP,<br/>or someone in between?"]
```

## Making a server safer

In `/etc/ssh/sshd_config.d/10-hardening.conf`:

```text
PasswordAuthentication no
PermitRootLogin no
```

Check the file with `sudo sshd -t`, then `sudo systemctl reload ssh`. **Keep your current session open** and test a login in a second window. If you've made a mistake, the first window is your way back in.

Any server with port 22 open to the internet gets password guesses within minutes. With passwords off, those guesses can't succeed. On AWS, **Session Manager** gives you a shell with no open port at all.

## Check yourself

??? question "A colleague needs access. Should you send them your `.pem` file?"
    No. Ask for their *public* key and add it to `authorized_keys`. Then each person has their own access, and you can remove one without affecting the others.

??? question "You rebuild a server, and SSH now warns that the host identification has changed. Is it an attack?"
    Probably not: a new server has a new host key. Confirm that it really was rebuilt, then run `ssh-keygen -R <host>`. If nobody rebuilt it, don't connect.

## Related
[EC2](../cloud/ec2.md) · [Permissions (chmod 400)](../linux/permissions.md) · [VPC & security groups](../cloud/vpc-security-groups.md) · [Linux & VMs](../linux/linux-vms.md) · [curl](curl.md)

## Sources
- [RFC 4251: The SSH Protocol Architecture](https://www.rfc-editor.org/rfc/rfc4251.txt)
- OpenSSH manual: [ssh(1)](https://man.openbsd.org/ssh)
- AWS: [Connect to your Linux instance using SSH](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html) · [EC2 key pairs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-key-pairs.html)
