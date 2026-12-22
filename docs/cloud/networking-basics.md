# Networking basics: IP addresses, private vs public, ports, NAT & CIDR

!!! abstract "Definition"
    - **IP address:** the number of a network interface. **Public** = reachable from the internet. **Private** = only inside your own network.
    - **Port:** picks the program on that machine.
    - **NAT:** a router replaces private addresses with its public one, so many devices can share it.
    - **CIDR:** writes a block of addresses as `address/prefix`. The larger the prefix, the smaller the block.

??? quote "Official wording: Private address space (RFC 1918)"
    "The Internet Assigned Numbers Authority (IANA) has reserved the following three
    blocks of the IP address space for private internets: 10.0.0.0 - 10.255.255.255 (10/8 prefix), 172.16.0.0 -
    172.31.255.255 (172.16/12 prefix), 192.168.0.0 - 192.168.255.255 (192.168/16 prefix)."
    ([RFC 1918 §3](https://www.rfc-editor.org/rfc/rfc1918.txt))

??? quote "Official wording: CIDR (RFC 4632)"
    "Using classless prefixes with explicit prefix lengths allows much more flexible matching of
    address space blocks according to actual need." ([RFC 4632](https://www.rfc-editor.org/rfc/rfc4632.txt))

!!! tip "In plain words"
    A private IP is an extension number inside an office: 105 works for colleagues, but means nothing to someone outside. The public IP is the company's phone number. The router is the receptionist who connects outgoing calls and remembers who made them.

## IP addresses and ports
- An **IPv4 address** (e.g. `203.0.113.10`) identifies a network interface. A **port** (0–65535) identifies a program on that
  machine. Together, `IP:port` is a socket address, e.g. `203.0.113.10:8000`.
- Well-known ports: 22 SSH, 80 HTTP, 443 HTTPS, 5432 PostgreSQL, 3306 MySQL, 8000 FastAPI/Uvicorn (dev).
- Special addresses from earlier pages: `127.0.0.1` (**this machine**, loopback) and `0.0.0.0` (when a server binds to it: **all
  interfaces**). See [Client/server & localhost](../web/client-server-localhost.md).

| Special range | Meaning |
|---------------|---------|
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | private networks |
| `127.0.0.0/8` | loopback: this machine |
| `169.254.0.0/16` | link-local: given when no router answers. In AWS, `169.254.169.254` serves instance metadata |
| `100.64.0.0/10` | shared by internet providers (carrier-grade NAT) |
| `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` | reserved for examples in documentation |
| `224.0.0.0/4` | multicast: one sender, many receivers |
| `255.255.255.255` | broadcast to the local network |

### What happens to one request

Data travels in layers, each one adding its own label, like envelopes inside envelopes:

```mermaid
flowchart LR
  A["HTTP<br/>GET /concerts"] --> B["TCP<br/>port 53000 → 443"] --> C["IP<br/>192.168.0.105 → 203.0.113.10"] --> D["Wi-Fi or Ethernet<br/>to the router"]
```

| Layer | Its job | Tool to test it |
|-------|---------|-----------------|
| Application (HTTP, DNS) | what is being said | `curl -v`, `dig` |
| Transport (TCP, UDP) | which program; is delivery guaranteed? | `nc -vz host 443` |
| Internet (IP) | which machine, across networks | `ping`, `traceroute` |
| Link (Wi-Fi, Ethernet) | the next hop on this network | `ip link` |

When something fails, test **from the bottom up**: if the machine can't be reached at all, there's no point in reading HTTP headers. (Many servers ignore `ping` on purpose, so a failed ping alone proves nothing.)

The full **OSI model** has seven layers, and people refer to them by number:

| # | Layer | Examples | Where you'll hear it |
|:-:|-------|----------|----------------------|
| 7 | Application | HTTP, DNS, SSH | "a layer 7 load balancer" routes by URL (AWS ALB) |
| 6 | Presentation | encryption, encoding | rarely mentioned |
| 5 | Session | keeping a conversation open | rarely mentioned |
| 4 | Transport | TCP, UDP, ports | "a layer 4 load balancer" routes by port (AWS NLB) |
| 3 | Network | IP, ICMP (`ping`), routers | route tables, VPCs |
| 2 | Data link | Ethernet, Wi-Fi, MAC addresses, switches | local network |
| 1 | Physical | cables, radio | "is it plugged in?" |

**TCP or UDP?** TCP checks that everything arrives, in order. Web, SSH and databases use it. UDP just sends, without checking. That suits video calls and DNS, where being late is worse than losing a packet.

| Term | Definition |
|------|------------|
| **Router** | passes traffic between networks |
| **Gateway** | the router that leads out of your network |
| **Subnet** | a smaller block inside a network |
| **Firewall** | allows or blocks traffic by rules |
| **DNS** | turns names into IP addresses |
| **DHCP** | gives devices an address automatically |
| **VPN** | an encrypted tunnel into another network |
| **Latency / bandwidth** | delay / amount per second |

## Private vs public, and NAT
Your laptop at home has a **private** IP such as `192.168.0.105`, given out by your Wi-Fi router. The admin page is usually at
`192.168.0.1` or `192.168.1.1`. Private addresses are **not routable on the internet**: thousands of homes reuse the same
`192.168.0.x` range.

The router owns one **public** IP from your ISP and does **NAT** (network address translation), rewriting outgoing
traffic so that replies come back to the right device:

```
laptop 192.168.0.105:53000 ──► router (NAT) 203.0.113.x:61000 ──► api.example.com:443
                         ◄──                              ◄──
```
Outbound connections just work. **Inbound connections don't**: if someone on the internet connects to your public IP on port 8000,
the router doesn't know which device should receive it. To host a server at home you would need **port forwarding**, a
**static public IP** (ISPs often change it, or put you behind carrier-grade NAT) and a firewall. This is one of the main
reasons to use the [cloud](cloud-computing.md).

Find your addresses:
```bash
hostname -I             # Linux: private IP(s) of this machine
ip addr                 # all interfaces (ifconfig on older systems and macOS)
curl -s https://checkip.amazonaws.com    # your PUBLIC IP as the internet sees it
```

```mermaid
sequenceDiagram
  participant L as Laptop 192.168.0.105
  participant R as Router (public 203.0.113.50)
  participant S as Web server
  L->>R: from 192.168.0.105:53000
  Note over R: write down: 61000 = laptop:53000
  R->>S: from 203.0.113.50:61000
  S-->>R: reply to 203.0.113.50:61000
  Note over R: look up 61000
  R-->>L: deliver to 192.168.0.105:53000
  Note over R,S: A stranger connects to port 8000
  S->>R: hello, port 8000?
  Note over R: no entry in the table: dropped
```

## CIDR notation
`address/prefix-length`: the first *prefix-length* bits are the **network**, and the rest identify hosts in it.

| CIDR | Addresses | Meaning in practice |
|------|-----------|---------------------|
| `203.0.113.25/32` | 1 | exactly one IP ("My IP" in a security group) |
| `203.0.113.0/24` | 256 | `203.0.113.0` – `203.0.113.255` (useful if your ISP changes the last number) |
| `10.0.0.0/16` | 65,536 | a typical VPC |
| `10.0.1.0/24` | 256 | a typical subnet (AWS reserves 5 per subnet) |
| `0.0.0.0/0` | all IPv4 | **the whole internet** ⚠ |

Rule of thumb: every +1 on the prefix halves the block, and `/24` fixes the first three numbers.

### Doing the maths

An IPv4 address is 32 bits. The prefix says how many are fixed, so a block has **2^(32 − prefix)** addresses:

```text
10.0.1.0/24     00001010.00000000.00000001 | 00000000
                └──── 24 bits: network ───┘ └ 8 bits: hosts → 2^8 = 256

10.0.1.0/26     00001010.00000000.00000001.00 | 000000
                └──── 26 bits: network ──────┘ └ 6 bits → 2^6 = 64   (.0 to .63)
```

| Prefix | Addresses | Usable in an AWS subnet |
|--------|----------:|------------------------:|
| `/28` | 16 | 11 |
| `/26` | 64 | 59 |
| `/24` | 256 | 251 |
| `/20` | 4,096 | 4,091 |
| `/16` | 65,536 | (VPC size, not a subnet) |

Let Python check your answer:

```python
import ipaddress
net = ipaddress.ip_network("10.0.1.0/26")
net.num_addresses, net[0], net[-1]                    # 64, 10.0.1.0, 10.0.1.63
ipaddress.ip_address("10.0.1.77") in net              # False
```

## How it maps to AWS
- A [VPC](vpc-security-groups.md) is your private network in AWS with a CIDR such as `172.31.0.0/16`.
- An instance gets a **private IP** from its subnet and optionally a **public IP** (it changes on stop/start) or an **Elastic IP** (static).
- **Security groups** allow inbound traffic by *port + source CIDR*, e.g. `TCP 22 from 203.0.113.25/32`, `TCP 5432 from <my-ip>/32`.
  If you can't connect, check the security group first. If your ISP keeps changing your IP, update the rule, or allow your ISP's narrower range.

**Plan ranges that don't overlap.** If your office uses `10.0.0.0/16` and your VPC does too, you can't connect them later: a router can't tell which `10.0.1.5` you mean. Choosing different ranges on day one costs nothing.

**IPv6** has so many addresses (128 bits) that NAT isn't needed. Every device can have a public address, and firewalls alone decide who gets in. In rules, "everyone" is `::/0` for IPv6 and `0.0.0.0/0` for IPv4, so remember to handle both.

## Check yourself

??? question "Is `172.20.5.9` private? And `172.32.0.1`?"
    The first is private: the range is 172.16.0.0 to 172.31.255.255. The second is just outside it, so it's public.

??? question "How many addresses are in a /27, and how many can you use in an AWS subnet?"
    2^(32−27) = 32, minus the 5 that AWS reserves, leaves 27.

??? question "Two laptops at home open the same website at the same time. How does the router tell the replies apart?"
    It gave each connection a different port on its public side, and looks up that port when a reply arrives.

## Related
[Client/server & localhost](../web/client-server-localhost.md) · [VPC & security groups](vpc-security-groups.md) · [EC2](ec2.md) · [RDS](rds.md) · [Processes & ports (`ss`)](../linux/processes.md)

## Sources
- [RFC 1918: Address Allocation for Private Internets](https://www.rfc-editor.org/rfc/rfc1918.txt) · [RFC 4632: CIDR](https://www.rfc-editor.org/rfc/rfc4632.txt)
- AWS: [VPC CIDR blocks](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-cidr-blocks.html) · [Elastic IP addresses](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html)
