# Amazon EC2: virtual servers in the cloud

!!! abstract "Definition"
    **Amazon EC2** is a service that **rents virtual servers, called instances**. You choose the operating system, the size and the network, and you manage everything from the OS upwards.

    - **AMI:** the disk image it starts from. **Instance type:** its CPU and memory. **Key pair:** how you log in. **EBS:** its disk.
    - You pay while it's **running**, and for its disk until you delete it.

??? quote "Official wording"
    "Amazon Elastic Compute Cloud (Amazon EC2) provides on-demand, scalable computing capacity in the
    Amazon Web Services (AWS) Cloud." ([What is Amazon EC2?](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/concepts.html))

An EC2 **instance** is a virtual machine you rent by the second: the cloud version of your
[Multipass VM](../linux/linux-vms.md), reachable from the internet. It's the "IaaS" row of the
[service models](cloud-computing.md#service-models-who-manages-what): AWS runs the hardware, and you manage the OS and everything above it.

!!! tip "In plain words"
    Renting an EC2 instance is like renting a car. The AMI is the car as it comes from the garage, the instance type is the engine size, the key pair is the key, and the security group decides who may approach it. You pay while the engine is running, and for the parking space (the disk) even when it isn't.

```mermaid
flowchart LR
  AMI["AMI<br/>what's installed"] --> I[Instance]
  T["Instance type<br/>how powerful"] --> I
  K["Key pair<br/>how you log in"] --> I
  N["Subnet + security group<br/>who can reach it"] --> I
  D["EBS volume<br/>where data lives"] --> I
  R["IAM role<br/>what it may do in AWS"] --> I
  U["User data<br/>first-boot script"] --> I
```

## Launch choices, one by one

| Choice | AWS definition / meaning | Sensible starting point |
|--------|--------------------------|----------------|
| **Name & tags** | labels for finding things and tracking cost | `demo-lab` |
| **AMI** | "an image that provides the software that is required to set up and boot an Amazon EC2 instance" ([AMIs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/AMIs.html)) | Ubuntu Server LTS, *Free tier eligible* |
| **Architecture** | x86_64 or arm64 (Graviton; often cheaper) | 64-bit x86 |
| **Instance type** | "determines the hardware of the host computer used for your instance" ([instance types](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-types.html)) | `t3.micro` (2 vCPU, 1 GiB) or whatever is marked free-tier |
| **Key pair** | "a set of security credentials that you use to prove your identity when connecting" ([key pairs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-key-pairs.html)) | create one, download the `.pem` **once** |
| **Network settings** | VPC, subnet, public IP, [security group](vpc-security-groups.md) | default VPC; allow SSH from **My IP** |
| **Storage** | an EBS root volume (a network disk) | 8–30 GiB gp3 |

Instance type names: `t3.micro` = family **t** (burstable general purpose), generation **3**, size **micro**. Other families:
`m` general purpose, `c` compute-optimised, `r` memory-optimised, `g`/`p` GPU (deep learning).

| Letter | Family | For |
|:------:|--------|-----|
| `t` | burstable | small sites, learning |
| `m` | general purpose | most applications |
| `c` | compute-optimised | calculation, busy web servers |
| `r`, `x` | memory-optimised | databases, caches |
| `i`, `d` | storage-optimised | very fast or very large local disks |
| `g`, `p` | GPU | machine learning, graphics |
| `inf`, `trn` | AWS's own AI chips | running / training models |
| `hpc` | high-performance computing | simulations |

Extra letters after the number describe the processor and extras: `g` Graviton (ARM), `a` AMD, `i` Intel, `d` local disk, `n` faster network. So `c7gn` is compute-optimised, generation 7, Graviton, with a faster network.

| Storage | What it is | Use it for |
|---------|------------|------------|
| **EBS gp3** | general SSD | the default for nearly everything |
| **EBS io2** | SSD with guaranteed speed | demanding databases |
| **EBS st1** | hard disk, good at long reads | logs, big data |
| **EBS sc1** | the cheapest hard disk | rarely read data |
| **Instance store** | a disk inside the host | temporary files: **lost** when the instance stops |

**Choosing a size.** Start small, watch, then change: stop the instance, pick another type and start it again.

| What you see | Meaning | Try |
|--------------|---------|-----|
| CPU near 100% | not enough processing power | `c` family, or larger |
| Processes killed, memory full | not enough memory | `r` family, or larger |
| Both low all week | you're paying too much | a smaller size |
| Fast at first, then suddenly slow | **CPU credits** used up (`t` types) | an `m` type, or check unlimited mode |

`t` types save up credits while idle and spend them when busy. They're ideal for a website that's quiet most of the day, and wrong for constant heavy work. In *unlimited* mode (the default for `t3`), extra use is **billed** instead of slowed down.

## Connect
```bash
chmod 400 demo-lab-key.pem
ssh -i demo-lab-key.pem ubuntu@<Public IPv4 address or DNS>
```
Then it's ordinary [Linux](../linux/filesystem.md): `whoami`, `sudo apt update && sudo apt install -y python3-pip`, run your app
with [nohup](../linux/jobs-signals.md) or systemd, check it with [`ss`](../linux/processes.md). See [SSH](../tools/ssh.md). The console's
**EC2 Instance Connect** button gives a browser shell without a key file.

To serve FastAPI publicly: run `uvicorn main:app --host 0.0.0.0 --port 8000` and add an inbound SG rule for TCP 8000. In production,
use 80/443 behind nginx or a load balancer.

## Worked example: from nothing to a public API

**1. Let the server set itself up.** Paste this into *User data* when you launch. It runs once, as root, on first boot:

```bash
#!/bin/bash
set -euxo pipefail
apt-get update
apt-get install -y python3-venv nginx
useradd --system --create-home --home-dir /srv/api --shell /usr/sbin/nologin api
sudo -u api python3 -m venv /srv/api/.venv
sudo -u api /srv/api/.venv/bin/pip install "fastapi[standard]"
```

If something goes wrong, its output is in `/var/log/cloud-init-output.log`.

**2. Run the app as a service**, listening only on `127.0.0.1`, using a [systemd unit](../linux/jobs-signals.md#worked-example-a-systemd-service) with:

```ini
ExecStart=/srv/api/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

**3. Put nginx in front** of it, in `/etc/nginx/sites-available/api` (linked from `sites-enabled`):

```nginx
server {
    listen 80;
    server_name api.example.com;
    client_max_body_size 5m;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**4. Turn on HTTPS** with a free Let's Encrypt certificate: point the domain at the server, then run `sudo certbot --nginx -d api.example.com`.

```mermaid
flowchart LR
  U[User] -- "443, open to all" --> N
  Y[You] -- "22, your IP only" --> SH
  subgraph EC2["EC2 instance"]
    N[nginx<br/>HTTPS] -- "127.0.0.1:8000" --> A[Uvicorn + FastAPI]
    SH[SSH]
  end
  A -- "5432" --> DB[(RDS)]
```

Port 8000 never appears in the security group. The only way to the app is through nginx.

**When a check fails,** test from the inside out: `curl 127.0.0.1:8000` on the server (is the app up?), then `curl 127.0.0.1` (is nginx passing it on?), then from your laptop (is the firewall open?). The first one that fails shows you where the problem is.

## Instance states and billing
> "An Amazon EC2 instance transitions through different states from the moment you launch it through to its termination."
> ([Instance state changes](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-lifecycle.html))

| State | Compute billed? | Notes |
|-------|-----------------|-------|
| `pending` | no | booting |
| `running` | **yes** | per second (Linux, 60 s minimum) |
| `stopping` | no (yes, if it's hibernating) | shutting down, will become `stopped` |
| `stopped` | no, but **EBS storage still billed** | RAM is lost and the disk is kept; the public IP **changes** on restart |
| `shutting-down` | no | on the way to `terminated` |
| `terminated` | no | **gone**, and the root volume is deleted by default |

Status checks should show **2/2 passed** (green) before you connect.

```mermaid
stateDiagram-v2
  [*] --> pending: launch
  pending --> running
  running --> stopping: stop
  stopping --> stopped
  stopped --> pending: start (new public IP)
  running --> running: reboot (same IP)
  running --> terminated: terminate
  stopped --> terminated: terminate
  terminated --> [*]
```

**Reboot isn't the same as stop and start.** Rebooting keeps the same physical host and IP address. Stopping and starting usually moves you to a different host, which is a useful fix when a *system* status check fails.

## Elastic IP
> "An Elastic IP address is a static IPv4 address designed for dynamic cloud computing." ([Elastic IP addresses](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html))

Use one when the address must survive stop/start (DNS records, client allow-lists). Release it when you're done, because public IPv4 addresses are billed.

## Giving an instance AWS permissions: use a role, not keys
To let code on EC2 read S3, attach an **IAM role** (an *instance profile*) to the instance. The SDK and CLI then get temporary
credentials automatically. Never copy `~/.aws/credentials` onto a server. See [IAM](iam.md#mfa-and-access-keys).

### Paying less for the same server

| Option | Discount | Catch | Good for |
|--------|----------|-------|----------|
| On-Demand | none | none | learning, short or unpredictable use |
| Savings Plan / Reserved | large | 1 or 3 year commitment | servers that always run |
| Spot | largest, up to 90% | AWS can take it back with 2 minutes' notice | batch jobs that can restart |

| Less common option | What it is |
|--------------------|------------|
| Dedicated Host / Dedicated Instance | hardware not shared with other customers; for licences or rules |
| Capacity Reservation | guarantees that a machine will be available, at the normal price |

### Treat servers as replaceable

If one server matters so much that you dare not restart it, you have a problem waiting to happen. Aim to be able to delete any server and have a new one ready in minutes: setup in user data or an AMI, code in Git, and data in RDS or S3, **not on the server's disk**. An Auto Scaling group can then replace a failed server on its own.

## Self-managed vs managed
Installing Postgres on EC2 is possible, but then backups, patching, replication and failover are your job. [RDS](rds.md) does those for you.

## Check yourself

??? question "After stopping and starting the instance, SSH times out. Yesterday it worked. Why?"
    It has a new public IP. Look it up again, or use an Elastic IP. (Your own home IP may have changed as well.)

??? question "The app answers on the server with `curl 127.0.0.1:8000`, but not from outside, and port 8000 is open in the security group. What's wrong?"
    The app listens on 127.0.0.1 only. Use `--host 0.0.0.0`, or better, put nginx in front and close port 8000.

## Related
[SSH](../tools/ssh.md) · [VPC & security groups](vpc-security-groups.md) · [AWS account & billing](aws-account-billing.md) · [IAM](iam.md) · [Linux & VMs](../linux/linux-vms.md) · [ASGI & Uvicorn](../fastapi/asgi-uvicorn.md)

## Sources
- AWS EC2 User Guide: [What is Amazon EC2?](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/concepts.html) · [AMIs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/AMIs.html) · [Instance types](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-types.html) · [Key pairs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-key-pairs.html) · [Security groups](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-security-groups.html) · [Instance state changes](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-lifecycle.html) · [Elastic IPs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html) · [Connect using SSH](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html)
