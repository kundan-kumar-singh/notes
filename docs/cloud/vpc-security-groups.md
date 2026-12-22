# VPC, subnets & security groups

!!! abstract "Definition"
    - **VPC** (Virtual Private Cloud): your **own isolated network** inside AWS.
    - **Subnet:** a slice of its addresses in one Availability Zone. **Public** if it has a route to an internet gateway, otherwise **private**.
    - **Security group:** a **firewall around one instance or database** that lists what's *allowed*. Replies are let through automatically.

??? quote "Official wording: VPC"
    "With Amazon Virtual Private Cloud (Amazon VPC), you can launch AWS resources in a logically isolated virtual
    network that you've defined." "A subnet is a range of IP addresses in your VPC."
    ([What is Amazon VPC?](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html))

??? quote "Official wording: Security group"
    "A security group acts as a virtual firewall for your EC2 instances to control incoming and
    outgoing traffic." ([EC2 security groups](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-security-groups.html))
    "Security groups are stateful—if you send a request from your instance, the response traffic for that request is
    allowed to flow in regardless of inbound security group rules."

!!! tip "In plain words"
    The VPC is a gated estate. Subnets are its streets. The internet gateway is the main gate, and the route table is the signposts. A security group is the bouncer at each individual front door.

## The pieces
```
Region ap-south-1
└── VPC 172.31.0.0/16 (default VPC)                ← your private network
    ├── Subnet 172.31.0.0/20  in AZ a  (public)    ← route 0.0.0.0/0 → Internet Gateway
    │     └── EC2 instance  private 172.31.5.17, public 203.0.113.x
    │           └── Security group "launch-wizard-1": inbound TCP 22 from <my-ip>/32
    └── Subnet 172.31.16.0/20 in AZ b
          └── RDS instance  └── Security group "rds-pg": inbound TCP 5432 from <my-ip>/32
```

| Piece | What it does |
|-------|-------------|
| **VPC** | your isolated network; has a [CIDR](networking-basics.md#cidr-notation) block |
| **Subnet** | a slice of the VPC's CIDR in **one** Availability Zone |
| **Route table** | where traffic goes; a subnet is "public" if it has a route `0.0.0.0/0 → Internet Gateway` |
| **Internet Gateway** | connects the VPC to the internet |
| **Security group (SG)** | stateful firewall attached to an instance or database (**allow** rules only) |
| **Network ACL** | stateless firewall at the subnet level (allow + deny); defaults are usually fine |
| **Network interface (ENI)** | the virtual network card that carries the IP addresses and security groups |
| **Elastic IP** | a public IPv4 address that stays yours |
| **NAT gateway** | lets private subnets reach the internet, but not the other way round |
| **Gateway endpoint** | private route to S3 and DynamoDB, free of charge |
| **Interface endpoint (PrivateLink)** | private address for other AWS services, charged by the hour |
| **VPC peering** | connects two VPCs directly |
| **Transit gateway** | connects many VPCs and offices through one hub |
| **Site-to-Site VPN / Direct Connect** | encrypted tunnel / dedicated cable to your office |
| **Flow logs** | a record of accepted and rejected traffic |

Every Region gives your account a **default VPC** with public subnets, which is why the launch wizards
work with "keep everything default".

**AWS keeps five addresses in every subnet.** In `10.0.1.0/24`: `.0` network, `.1` router, `.2` DNS, `.3` reserved for the future, `.255` broadcast.

### A typical production layout

Only the load balancer faces the internet. Everything else is out of reach by design:

```mermaid
flowchart TB
  I((Internet)) --> IGW[Internet gateway]
  IGW --> ALB
  subgraph VPC["VPC 10.0.0.0/16"]
    subgraph PUB["Public subnets"]
      ALB["Load balancer<br/>sg-alb: 443 from anywhere"]
      NAT[NAT gateway]
    end
    subgraph PRIV["Private subnets: app"]
      APP["App servers<br/>sg-app: 8000 from sg-alb"]
    end
    subgraph DATA["Private subnets: data"]
      DB[("RDS<br/>sg-db: 5432 from sg-app")]
    end
    ALB --> APP --> DB
    APP -. "updates, outgoing only" .-> NAT
  end
  NAT -.-> IGW
```

Follow the chain: the database accepts only app servers, and the app servers accept only the load balancer. Even someone who learns the database's address and password can't reach it from outside.

**What makes a subnet "public"?** Only its route table. The name is just a label:

| Subnet | Destination | Goes to |
|--------|-------------|---------|
| Public | `10.0.0.0/16` | local (inside the VPC) |
| | `0.0.0.0/0` | **internet gateway** |
| Private | `10.0.0.0/16` | local |
| | `0.0.0.0/0` | NAT gateway (outgoing only), or no route at all |

A NAT gateway costs money every hour. For a lab, use the default VPC, or a **VPC endpoint** if you only need to reach S3 (its gateway type is free).

## Security group rules
- **Inbound** rules list what may connect **in**: protocol, port and **source** (a CIDR or another security group). With no inbound
  rules, nothing can connect.
- **Outbound** by default allows everything out.
- **Stateful**: replies to allowed traffic come back automatically, so you don't need a rule for them.

| Purpose | Type | Port | Source |
|---------|------|------|--------|
| SSH to EC2 | SSH | 22 | **My IP** (`x.x.x.x/32`), not `0.0.0.0/0` |
| Public web app | HTTP / HTTPS | 80 / 443 | `0.0.0.0/0` (and `::/0` for IPv6) |
| FastAPI in dev | Custom TCP | 8000 | My IP |
| Postgres from your laptop | PostgreSQL | 5432 | My IP |
| Postgres from your app servers | PostgreSQL | 5432 | **the app servers' security group ID** (`sg-…`) |

Referencing a security group as the source ("anything in sg-app may connect") is the clean pattern inside AWS. It
keeps working when instance IPs change.

| | Security group | Network ACL |
|-|----------------|-------------|
| Protects | an instance or database | a whole subnet |
| Rules | allow only | allow **and** deny |
| Replies | allowed automatically (stateful) | need their own rule (stateless) |
| Order | all rules are combined | lowest number first; the first match decides |
| New one you create | nothing in, everything out | nothing in, nothing out |
| Default one | members may talk to each other; everything out | everything in and out |
| Source can be another group | yes | no, only CIDR |

### Stateful or stateless

```mermaid
sequenceDiagram
  participant C as Client port 53124
  participant N as Network ACL (stateless)
  participant S as Security group (stateful)
  participant E as Instance port 443
  C->>N: to 443
  Note over N: inbound rule for 443? yes
  N->>S: pass
  Note over S: inbound rule for 443? yes,<br/>and remember this connection
  S->>E: request
  E-->>S: reply to 53124
  Note over S: known connection: pass
  S-->>N: pass
  Note over N: outbound rule for 1024-65535?<br/>needed separately
  N-->>C: reply
```

This is why people who tighten a network ACL often break everything: they forget to let replies out on the high ports. For most cases, leave ACLs alone and use security groups.

All rules of all attached groups **add up**, and there's no "deny". So one careless `0.0.0.0/0` rule can't be cancelled by a stricter one.

## Debugging "connection timed out"
A **timeout**, as opposed to "connection refused", usually means a firewall dropped the packets:

1. Does the SG have an inbound rule for that **port** from **your current public IP**? (`curl -s https://checkip.amazonaws.com`.
   Home IPs change, so the rule may be out of date.)
2. Is the resource in a public subnet and does it have a public IP? For RDS, is **Public access = Yes**?
3. Is the server listening on `0.0.0.0` and not only on `127.0.0.1`? Check with `ss -tlpn` ([processes](../linux/processes.md)).
4. Is a local firewall or VPN blocking it (corporate network, `ufw`)?

"Connection refused" means the packets got there but nothing was listening on that port.

```mermaid
flowchart TD
  A[Can't connect] --> B{Timeout or refused?}
  B -- refused --> R["The network is fine.<br/>Is the app running, on 0.0.0.0<br/>and on this port?"]
  B -- timeout --> C{Does the instance have<br/>a public IP?}
  C -- no --> C1["Give it one, or use a<br/>bastion or Session Manager"]
  C -- yes --> D{Security group allows this port<br/>from your current IP?}
  D -- no --> D1[Update the rule]
  D -- yes --> E{Route to the<br/>internet gateway?}
  E -- no --> E1[Fix the route table]
  E -- yes --> F["Check the network ACL, the firewall<br/>on the server, and your own network"]
```

The VPC **Reachability Analyzer** can check the path between two points and tell you which rule blocks it, for a small fee per check.

## Check yourself

??? question "Your app server's IP changes every deployment, and the database rule breaks each time. What's the better rule?"
    Allow the app servers' **security group** as the source. Membership counts then, not the address.

??? question "Your instance is in a subnet named 'public', but isn't reachable. Name two things the name doesn't guarantee."
    That its route table has a route to an internet gateway, and that the instance has a public IP address.

## Related
[Networking basics](networking-basics.md) · [EC2](ec2.md) · [RDS](rds.md) · [SSH](../tools/ssh.md) · [Processes & ports](../linux/processes.md) · [Client/server & localhost](../web/client-server-localhost.md)

## Sources
- AWS: [What is Amazon VPC?](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html) · [VPC security groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html) · [EC2 security groups](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-security-groups.html) · [VPC CIDR blocks](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-cidr-blocks.html)
