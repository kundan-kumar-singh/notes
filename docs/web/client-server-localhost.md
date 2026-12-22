# Client, Server, Host, Port & localhost

!!! abstract "Definition"
    - **Client:** the program that **starts** a conversation by sending a request.
    - **Server:** the program that **waits for** requests and answers them.
    - **IP address:** the number that identifies a **machine** on a network (`203.0.113.10`).
    - **Port:** a number from 0 to 65535 that identifies a **program** on that machine (`:8000`).
    - **localhost (`127.0.0.1`):** this same machine.

!!! tip "In plain words"
    An IP address is a building's street address. A port is the flat number. The client is the visitor who rings the bell, and the
    server is the resident who waits for it to ring. `localhost` means "this same building".

## Client–server model

??? quote "Official wording"
    In the client–server style, a *server* offers a set of services and listens for requests; a *client*
    sends a request and the server either rejects it or performs it and sends back a response. "Separation of concerns
    is the principle behind the client-server constraints." ([Fielding 2000, §5.1.2](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm))

| Role | Does | Examples |
|------|------|----------|
| **Client** | *starts* the conversation by sending a request | browser, `curl`, a mobile app, another backend, Swagger UI |
| **Server** | *listens*, then answers each request with a response | Uvicorn running your FastAPI app, nginx, a database server |

One program can be both, for example an API that calls another API.

What makes something a client or a server is **the role it plays in one conversation**, not the kind of machine it runs on. In a
typical system the same program plays both:

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as Your API
  participant D as Database
  B->>A: GET /concerts/42
  Note over A: server to the browser,<br/>client to the database
  A->>D: SELECT ... WHERE id = 42
  D-->>A: one row
  A-->>B: 200 + JSON
```

## Host and IP address

A **host** is a machine on a network, identified by an **IP address** (`142.250.183.4`) or a **hostname**
(`google.com`) that DNS turns into an IP address.

### How a name becomes an address (DNS)

People remember names; networks route by number. **DNS** (the Domain Name System) translates one to the other before any connection is made:

```mermaid
sequenceDiagram
  participant C as Your computer
  participant R as DNS resolver
  participant N as DNS servers
  participant S as Web server
  C->>C: check local cache
  C->>R: where is example.com?
  R->>N: ask root, .com, example.com
  N-->>R: 203.0.113.10
  R-->>C: 203.0.113.10, valid for TTL
  C->>S: connect to 203.0.113.10
```

Each answer carries a **TTL** (time to live): how long it may be cached. That's why a DNS change can appear for some people and not others for a while.
Try it with `dig example.com +short` or `nslookup example.com`.

| DNS record | Maps | Example |
|------------|------|---------|
| **A** | name → IPv4 address | `example.com → 203.0.113.10` |
| **AAAA** | name → IPv6 address | `example.com → 2001:db8::10` |
| **CNAME** | name → another name | `www → example.com` |
| **MX** | domain → its mail servers | `mail.example.com` |
| **TXT** | name → free text | proof of ownership, email security (SPF, DKIM) |
| **NS** | domain → the servers that hold its records | `ns1.example.net` |
| **CAA** | domain → who may issue its certificates | `letsencrypt.org` |
| **PTR** | IP address → name (the reverse) | used in logs and mail checks |

## Port

A **port** is a 16-bit number (0–65535) that identifies **which program** on a host should receive the traffic.
The IP address picks the machine, and the port picks the program on it.

| Port | Used by |
|------|---------|
| 20, 21 | FTP (old file transfer, not encrypted) |
| 22 | SSH, SCP, SFTP |
| 25, 465, 587 | sending email (SMTP) |
| 53 | DNS |
| 80 | HTTP (default when a URL omits the port) |
| 443 | HTTPS (default for `https://`) |
| 1433 / 1521 | SQL Server / Oracle |
| 3306 / 5432 | MySQL / PostgreSQL |
| 6379 / 27017 | Redis / MongoDB |
| 5672 / 9092 | RabbitMQ / Kafka |
| 3000, 5173, 8080 | common development ports (Node, Vite, Java and proxies) |
| **8000** | common development port; Uvicorn's and `fastapi dev`'s default |

| Range | Name |
|-------|------|
| 0–1023 | well-known ports |
| 1024–49151 | registered ports |
| 49152–65535 | dynamic ports, for temporary use (Linux uses 32768–60999 by default) |

Ports 0–1023 are "well-known" ports and usually need admin rights to bind. That is one reason dev servers use 8000 or 8080.

```mermaid
flowchart LR
  C[Client] -->|":443"| N
  C -->|":5432"| P
  C -->|":8000"| U
  subgraph H["One host: 203.0.113.10"]
    N[nginx]
    P[PostgreSQL]
    U[Uvicorn + your app]
  end
```

Only one program can normally listen on a given address and port. Start a second one and you get **`Address already in use`**.
Either stop the first program or choose another port ([how to find it](../linux/processes.md#which-process-is-using-port-8000)).

**The client has a port too.** The operating system picks a temporary (*ephemeral*) one, such as 53124, for each connection. The full
set of client IP, client port, server IP and server port is unique, which is how one server on port 443 keeps thousands of conversations apart.

## localhost and 127.0.0.1 (loopback)

- **`127.0.0.1`** is the IPv4 **loopback** address. Traffic sent to it never leaves your machine; it loops straight back.
  (The whole `127.0.0.0/8` block is reserved for loopback. IPv6 loopback is `::1`.)
- **`localhost`** is the reserved hostname that resolves to the loopback address ([RFC 6761 §6.3](https://www.rfc-editor.org/rfc/rfc6761.html)).
- **`0.0.0.0`** used as a *listen* address means "all network interfaces of this machine". Other machines can then reach the server.

> **Precision ([FastAPI CLI docs](https://fastapi.tiangolo.com/fastapi-cli/)):** `fastapi dev` "listens on the IP address
> `127.0.0.1`, which is the IP for your machine to communicate with itself alone (`localhost`)". `fastapi run` "listens
> on the IP address `0.0.0.0` … publicly accessible to anyone that can communicate with the machine."

So `http://127.0.0.1:8000/docs` means: *HTTP protocol, this same machine, the program on port 8000, path `/docs`.*
See [URL](url.md) for the full anatomy.

## Which address should my server listen on?

This choice causes a large share of "it works on my machine" problems.

```mermaid
flowchart TB
  subgraph M["Your machine"]
    L["127.0.0.1<br/>(loopback)"]
    E["192.168.1.20<br/>(network card)"]
    S1["Server listening on 127.0.0.1"]
    S2["Server listening on 0.0.0.0"]
    L --> S1
    L --> S2
    E --> S2
    E -. refused .-> S1
  end
  Me[Browser on this machine] --> L
  Phone[Phone on the same Wi-Fi] --> E
```

| You listen on | Reachable from | Use it for |
|---------------|----------------|------------|
| `127.0.0.1` | this machine only | local development; a database that only local programs use |
| `0.0.0.0` | any network the machine is on, if the firewall allows it | containers, virtual machines, cloud servers |

`0.0.0.0` is only an instruction to the **server**. Clients should connect to a real address, such as `127.0.0.1` or the machine's IP.

!!! warning "localhost inside a container or VM is a different localhost"
    Each container and virtual machine has its own loopback. An app in a container that connects to `localhost:5432` looks for a database
    *inside that same container*, not on your laptop.

## Reading connection errors

The exact error tells you how far the request got:

| What you see | What it means | Check first |
|--------------|---------------|-------------|
| `Could not resolve host` | DNS failed; no connection was tried | spelling, network, DNS record |
| `Connection refused` | the machine answered, but nothing is listening on that port | is the server running? right port? listening on `0.0.0.0`? |
| Timeout, no answer at all | packets are being dropped on the way | firewall, [security group](../cloud/vpc-security-groups.md), wrong IP |
| `404 Not Found` | the network is fine; a server answered | the path, not the network |
| `502 Bad Gateway` | a proxy answered, but the app behind it didn't | the app process and its logs |

## Check yourself

??? question "Your API works at `http://127.0.0.1:8000` on a cloud server, but not from your laptop using its public IP. Give two likely causes."
    It's listening only on `127.0.0.1`, or a firewall/security group blocks port 8000. The error helps: *refused* points to the first, a *timeout* to the second.

??? question "Can two web servers on one machine both be reached on port 443?"
    Not by both listening on the same address and port. The usual answer is one reverse proxy (such as nginx) on 443, which forwards to different programs by hostname or path.

## Related
[HTTP](http.md) · [URL](url.md) · [ASGI & Uvicorn](../fastapi/asgi-uvicorn.md) · [curl](../tools/curl.md) · [Networking basics: private vs public IPs](../cloud/networking-basics.md) · [Processes & ports (`ss`)](../linux/processes.md) · [Security groups](../cloud/vpc-security-groups.md)

## Sources
- R. Fielding, [*Architectural Styles and the Design of Network-based Software Architectures*, ch. 5](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm) (2000)
- [RFC 6761: Special-Use Domain Names](https://www.rfc-editor.org/rfc/rfc6761.html) (`localhost`)
- [FastAPI CLI](https://fastapi.tiangolo.com/fastapi-cli/)
