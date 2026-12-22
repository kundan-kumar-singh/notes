# Cloud computing: the NIST definition, service models & AWS

!!! abstract "Definition"
    **Cloud computing** is **renting computing resources over the internet, on demand, and paying for what you use**, instead of buying and running your own machines.

    - **IaaS:** rent machines. **PaaS:** rent a platform for your code. **SaaS:** rent finished software.
    - **Region:** a geographic area. **Availability Zone:** one or more separate data centres inside it.
    - **Shared responsibility:** the provider secures the cloud itself; you secure what you put in it.

??? quote "Official wording"
    **NIST SP 800-145.** "Cloud computing is a model for enabling ubiquitous, convenient, on-demand network
    access to a shared pool of configurable computing resources (e.g., networks, servers, storage, applications, and
    services) that can be rapidly provisioned and released with minimal management effort or service provider interaction."
    ([NIST SP 800-145](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf))

??? quote "Official wording: AWS's short version"
    "Cloud computing is the on-demand delivery of IT resources over the Internet with pay-as-you-go
    pricing." ([AWS: What is cloud computing?](https://aws.amazon.com/what-is-cloud-computing/))

!!! tip "In plain words"
    You don't build a power station to switch on a lamp. You plug in, use what you need, and pay the meter. Cloud computing does that for computers. And like electricity, you pay for the lights you forgot to turn off.

## The five essential characteristics (NIST)

| Characteristic | NIST wording (abridged) | AWS example |
|----------------|-------------------------|-------------|
| **On-demand self-service** | provision "as needed automatically without requiring human interaction with each service provider" | launch an [EC2](ec2.md) instance from the console in a minute |
| **Broad network access** | available "over the network and accessed through standard mechanisms" | console, [CLI](aws-cli.md), SDKs, HTTPS APIs |
| **Resource pooling** | "pooled to serve multiple consumers using a multi-tenant model"; customers have "no control or knowledge over the exact location" but may pick it "at a higher level of abstraction (e.g., country, state, or datacenter)" | you choose a **Region**, not a rack |
| **Rapid elasticity** | "elastically provisioned and released… to scale rapidly outward and inward commensurate with demand" | add instances for a peak, remove them after |
| **Measured service** | usage "monitored, controlled, and reported" | per-second/per-GB billing; [Budgets](aws-account-billing.md) |

<figure class="chart" markdown="0">
<svg viewBox="0 0 720 290" role="img" aria-label="Servers needed through the day vary from 1 to 10, while owned capacity stays at 10">
<line x1="40" x2="600" y1="262.0" y2="262.0" class="grid"/>
<text x="32" y="266.0" text-anchor="end" class="s">0</text>
<line x1="40" x2="600" y1="221.7" y2="221.7" class="grid"/>
<text x="32" y="225.7" text-anchor="end" class="s">2</text>
<line x1="40" x2="600" y1="181.3" y2="181.3" class="grid"/>
<text x="32" y="185.3" text-anchor="end" class="s">4</text>
<line x1="40" x2="600" y1="141.0" y2="141.0" class="grid"/>
<text x="32" y="145.0" text-anchor="end" class="s">6</text>
<line x1="40" x2="600" y1="100.7" y2="100.7" class="grid"/>
<text x="32" y="104.7" text-anchor="end" class="s">8</text>
<line x1="40" x2="600" y1="60.3" y2="60.3" class="grid"/>
<text x="32" y="64.3" text-anchor="end" class="s">10</text>
<line x1="40" x2="600" y1="20.0" y2="20.0" class="grid"/>
<text x="32" y="24.0" text-anchor="end" class="s">12</text>
<rect x="60" y="221.7" width="56" height="40.3" rx="3" class="a"/>
<text x="88" y="280" text-anchor="middle" class="s">00h</text>
<rect x="150" y="241.8" width="56" height="20.2" rx="3" class="a"/>
<text x="178" y="280" text-anchor="middle" class="s">04h</text>
<rect x="240" y="161.2" width="56" height="100.8" rx="3" class="a"/>
<text x="268" y="280" text-anchor="middle" class="s">08h</text>
<rect x="330" y="60.3" width="56" height="201.7" rx="3" class="a"/>
<text x="358" y="280" text-anchor="middle" class="s">12h</text>
<rect x="420" y="100.7" width="56" height="161.3" rx="3" class="a"/>
<text x="448" y="280" text-anchor="middle" class="s">16h</text>
<rect x="510" y="141.0" width="56" height="121.0" rx="3" class="a"/>
<text x="538" y="280" text-anchor="middle" class="s">20h</text>
<line x1="40" x2="600" y1="60.3" y2="60.3" class="lb"/>
<text x="608" y="64" text-anchor="start">what you buy</text>
<text x="608" y="161" text-anchor="start">what you need</text>
</svg>
<figcaption>Servers needed over one day.</figcaption>
</figure>

The bars are what's needed, and the line is what you'd have to *buy* to survive noon. In your own data centre you pay for the line all day. With elasticity, you pay for something close to the bars.

## Service models: who manages what?

| You manage → | Application | Runtime / OS | Servers, storage, network |
|---|:---:|:---:|:---:|
| **On-premises** | you | you | you |
| **IaaS** (Infrastructure as a Service): EC2, EBS, VPC | you | **you** | provider |
| **PaaS** (Platform as a Service): Elastic Beanstalk, App Runner; RDS is similar | you | provider | provider |
| **SaaS** (Software as a Service): Gmail, Salesforce | provider (you configure) | provider | provider |

NIST on IaaS: the consumer "does not manage or control the underlying cloud infrastructure but has control over operating
systems, storage, and deployed applications." [RDS](rds.md) is the managed-service version of "install Postgres on EC2
yourself": you give up OS access and in exchange get backups, patching and failover.

**Deployment models:** public cloud (AWS, Azure, GCP), private cloud (one organisation), community cloud, and hybrid (a mix).

| Deployment model | Who uses it | Example |
|------------------|-------------|---------|
| **Public** | anyone, on shared hardware | AWS, Azure, Google Cloud |
| **Private** | one organisation | a bank's own OpenStack |
| **Community** | organisations with a common need | a government cloud |
| **Hybrid** | public and private, connected | sensitive data at home, website in AWS |
| **Multi-cloud** (not a NIST term) | several public providers | AWS plus Google Cloud |

| Newer service model | You bring | Example |
|---------------------|-----------|---------|
| **CaaS** (containers) | a container image | ECS with Fargate, Cloud Run |
| **FaaS** (functions, "serverless") | one function | AWS Lambda |
| **DBaaS** (databases) | tables and queries | RDS, DynamoDB |

Think of getting a pizza:

| Model | Pizza version | You bring |
|-------|---------------|-----------|
| On-premises | made at home from scratch | everything |
| IaaS | you rent a kitchen | ingredients, cooking, cleaning |
| PaaS | you bring the toppings, they bake | your toppings (the code) |
| SaaS | restaurant | your appetite |

```mermaid
flowchart TD
  A{Do you need to control<br/>the operating system?} -- yes --> I["IaaS: EC2"]
  A -- no --> B{Is there finished software<br/>that does the job?}
  B -- yes --> S["SaaS: just use it"]
  B -- no --> C{Is it a web app or a<br/>small piece of code?}
  C -- "web app or container" --> P["PaaS: App Runner,<br/>ECS on Fargate"]
  C -- "runs now and then" --> F["Functions: Lambda"]
```

**A sensible default:** use the most managed option that meets your needs. Every layer you manage yourself is a layer you patch, monitor and get woken up for.

## AWS global infrastructure
> "Each Region is a separate geographic area." "Availability Zones are isolated locations within each Region."
> ([AWS Regions and Availability Zones](https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions-availability-zones.html))

- A **Region** (e.g. `ap-south-1` Mumbai, `us-east-1` N. Virginia) is where your resources live. Choose it for latency,
  data-residency law and price. **Most resources are regional**: an instance you created in Mumbai doesn't appear in the
  console while it's set to Ohio. When something seems to have vanished, check the Region first.
- An **Availability Zone (AZ)** is one or more isolated data centres inside a Region. Spreading across AZs (e.g.
  [RDS Multi-AZ](rds.md#high-availability-multi-az)) survives a data-centre failure.
- **Global** services include IAM and Route 53.

```mermaid
flowchart TB
  subgraph R["Region: ap-south-1"]
    subgraph A["AZ a"]
      A1[App server]
      D1[(Primary database)]
    end
    subgraph B["AZ b"]
      B1[App server]
      D2[(Standby database)]
    end
    LB[Load balancer] --> A1
    LB --> B1
    D1 -- copies every write --> D2
  end
  U[Users] --> LB
```

If AZ *a* loses power, the load balancer sends everyone to AZ *b*, and the standby database takes over. A single server in one AZ would simply be gone until power returned.

### What "99.9%" really means

| Availability | Downtime allowed in a year |
|--------------|---------------------------|
| 99% | 3.7 days |
| 99.9% | 8.8 hours |
| 99.99% | 53 minutes |
| 99.999% | 5 minutes |

Parts that depend on each other multiply. An app at 99.9% that needs a database at 99.9% is available about 99.8% of the time. Each extra "9" costs much more than the last, so ask what an hour of downtime actually costs before paying for it.

### Reliability and scaling words

| Term | Definition |
|------|------------|
| **Vertical scaling** (up) | a bigger machine |
| **Horizontal scaling** (out) | more machines |
| **Elasticity** | adding and removing capacity automatically |
| **High availability** | short or no interruption when something fails |
| **Fault tolerance** | no interruption at all when something fails |
| **Disaster recovery** | getting back after a whole site is lost |
| **RTO** (recovery time objective) | how long you may be down |
| **RPO** (recovery point objective) | how much recent data you may lose |

### The same service in three clouds

| Need | AWS | Azure | Google Cloud |
|------|-----|-------|--------------|
| Virtual machine | EC2 | Virtual Machines | Compute Engine |
| Object storage | S3 | Blob Storage | Cloud Storage |
| Managed SQL | RDS, Aurora | Azure SQL, Azure Database for PostgreSQL | Cloud SQL, AlloyDB |
| NoSQL | DynamoDB | Cosmos DB | Firestore, Bigtable |
| Functions | Lambda | Functions | Cloud Run functions |
| Containers | ECS, EKS | Container Apps, AKS | Cloud Run, GKE |
| Private network | VPC | Virtual Network | VPC |
| Identity | IAM | Entra ID + Azure RBAC | Cloud IAM |
| Queue | SQS | Queue Storage, Service Bus | Pub/Sub, Cloud Tasks |
| Monitoring | CloudWatch | Azure Monitor | Cloud Monitoring |

## The shared responsibility model
> "Security and Compliance is a shared responsibility between AWS and the customer." AWS is responsible for "Security
> **of** the Cloud" ("protecting the infrastructure that runs all of the services"), and the customer for security **in**
> the cloud. ([AWS Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/))

You are responsible for your [IAM](iam.md) users and keys, [security group](vpc-security-groups.md) rules, OS patches on
EC2, [S3 bucket](s3.md) access settings and encrypting your data. AWS won't stop you from opening port 5432 to the whole internet.

```mermaid
flowchart TB
  subgraph Y["You: security IN the cloud"]
    y1["Your data and who can see it"]
    y2["Users, keys, permissions"]
    y3["Firewall rules, OS patches on EC2, app code"]
  end
  subgraph W["AWS: security OF the cloud"]
    w1["Hypervisor and managed services"]
    w2["Servers, storage, network"]
    w3["Buildings, power, guards"]
  end
  Y --- W
```

**The line moves with the service.** On EC2 you patch the operating system. On RDS, AWS does. On S3 there's no operating system for you to see. But one thing never moves: **your data and who can reach it are always your job.** Most cloud leaks come from a wrong setting on the customer's side, not from someone breaking into AWS.

## Why cloud instead of your own PC?
Exposing a home PC means a static **public IP**, router **port forwarding**, firewall rules, uptime, power, backups and
security patches, all of which you do yourself. See [Networking basics](networking-basics.md). The cloud rents you all of that by the hour,
and you can cancel at any time. The trade-off is **cost discipline**: you pay for what you leave running.

**When cloud is not cheaper:** steady, predictable load that runs all day for years; very large amounts of data leaving the cloud (transfer out is charged, transfer in usually isn't); or hardware you already own. The savings come from *varying* demand and from people's time.

## Check yourself

??? question "Your EC2 server is hacked through an unpatched web server. Whose responsibility was it?"
    Yours. On IaaS, everything from the operating system up is the customer's side. AWS is responsible for the hardware and the virtualisation underneath.

??? question "You created a server yesterday, and today the console shows none. What do you check first?"
    The Region selector, top right. Most resources appear only in the Region where they were created.

## Related
[Networking basics](networking-basics.md) · [AWS account & billing](aws-account-billing.md) · [IAM](iam.md) · [EC2](ec2.md) · [S3](s3.md) · [RDS](rds.md) · [Linux & VMs](../linux/linux-vms.md)

## Sources
- NIST, [SP 800-145: The NIST Definition of Cloud Computing](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf)
- AWS: [What is cloud computing?](https://aws.amazon.com/what-is-cloud-computing/) · [Regions and Availability Zones](https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions-availability-zones.html) · [Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/)
