# AWS account, root user & billing safety

!!! abstract "Definition"
    - **AWS account:** the container for your resources, permissions and bill, with a 12-digit ID.
    - **Root user:** the account's first login, with **unlimited** power. Lock it away with MFA and don't use it daily.
    - **Budget:** a spending limit that **sends alerts**. It doesn't stop spending by itself.

??? quote "Official wording: Root user"
    "When you first create an Amazon Web Services (AWS) account, you begin with a single sign-in identity
    that has complete access to all AWS services and resources in the account." "We strongly recommend that you don't use
    the root user for your everyday tasks." ([AWS account root user](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_root-user.html))

??? quote "Official wording: AWS Budgets"
    "You can use AWS Budgets to track and take action on your AWS costs and usage."
    ([Managing your costs with AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html))

!!! tip "In plain words"
    The root user is the deed to the house. You keep it in a safe and use a normal key every day. A budget alert is a smoke detector: it makes a noise, but it doesn't put out the fire.

## Two URLs, two kinds of sign-in
- `aws.amazon.com`: the marketing site, docs and pricing.
- `console.aws.amazon.com`: the **Management Console**. Sign in either as the **root user** (account email) or as an
  **IAM user** (12-digit account ID or alias, then username).

## Day-1 checklist for a new account
1. **Secure root**: a strong unique password and **MFA** on the root user. Don't create access keys for root.
2. **Create an admin IAM identity** for daily work (an IAM user in a group with admin rights for personal projects; IAM Identity
   Center in companies). Then sign out of root. See [IAM](iam.md).
3. **Set a budget with alerts** (below), before launching anything.
4. **Choose a home Region** and stay in it.
5. **Tag** what you create (e.g. `project=demo-lab`) so that costs can be traced.

Use root **only** for account-level tasks: changing the account email or support plan, closing the account, some billing settings, restoring
locked-out IAM admins.

```mermaid
flowchart TD
  A["1. MFA on root"] --> B["2. Daily identity<br/>for yourself"] --> C["3. Budget<br/>and alerts"] --> D["4. Choose<br/>a Region"] --> E["5. Tag things"] --> F["Now launch<br/>something"]
```

The order matters. Steps 1 to 3 take about 15 minutes and protect you against the two worst outcomes: a stolen account and a surprise bill.

| MFA type | How it works | Strength |
|----------|--------------|----------|
| **Passkey or security key** | the device signs a challenge | strongest: can't be phished |
| **Authenticator app** | a new 6-digit code every 30 seconds | good |
| **Hardware code token** | a small device showing codes | good |

## Budgets and alerts
Billing and Cost Management → **Budgets** → *Create budget* → **Cost budget** (tracks dollars):

- Amount: e.g. **$5/month** for learning.
- Alert thresholds: e.g. 50 %, 80 % and 100 % of **actual** spend, plus 100 % of **forecasted** spend → email.
- Optional **actions** (e.g. apply a deny policy, stop EC2/RDS instances). Without actions, a budget only **notifies**.

⚠ A budget doesn't stop anything by default, and billing data can lag by hours. The real protection is **turning things off**.

<figure class="chart" markdown="0">
<svg viewBox="0 0 720 300" role="img" aria-label="Spending reaches the 50 percent alert on day 12 and the full 5 dollar budget on day 21">
<line x1="40" x2="600" y1="262.0" y2="262.0" class="grid"/>
<text x="32" y="266.0" text-anchor="end" class="s">$0</text>
<line x1="40" x2="600" y1="221.7" y2="221.7" class="grid"/>
<text x="32" y="225.7" text-anchor="end" class="s">$1</text>
<line x1="40" x2="600" y1="181.3" y2="181.3" class="grid"/>
<text x="32" y="185.3" text-anchor="end" class="s">$2</text>
<line x1="40" x2="600" y1="141.0" y2="141.0" class="grid"/>
<text x="32" y="145.0" text-anchor="end" class="s">$3</text>
<line x1="40" x2="600" y1="100.7" y2="100.7" class="grid"/>
<text x="32" y="104.7" text-anchor="end" class="s">$4</text>
<line x1="40" x2="600" y1="60.3" y2="60.3" class="grid"/>
<text x="32" y="64.3" text-anchor="end" class="s">$5</text>
<line x1="40" x2="600" y1="20.0" y2="20.0" class="grid"/>
<text x="32" y="24.0" text-anchor="end" class="s">$6</text>
<text x="116.4" y="280" text-anchor="middle" class="s">3</text>
<text x="192.7" y="280" text-anchor="middle" class="s">6</text>
<text x="269.1" y="280" text-anchor="middle" class="s">9</text>
<text x="345.5" y="280" text-anchor="middle" class="s">12</text>
<text x="421.8" y="280" text-anchor="middle" class="s">15</text>
<text x="498.2" y="280" text-anchor="middle" class="s">18</text>
<text x="574.5" y="280" text-anchor="middle" class="s">21</text>
<line x1="40" x2="600" y1="161.2" y2="161.2" class="lb dash"/>
<text x="608" y="165" text-anchor="start">50% alert</text>
<line x1="40" x2="600" y1="100.7" y2="100.7" class="lb dash"/>
<text x="608" y="105" text-anchor="start">80% alert</text>
<line x1="40" x2="600" y1="60.3" y2="60.3" class="lb dash"/>
<text x="608" y="64" text-anchor="start">budget</text>
<polyline class="la" points="40.0,262.0 116.4,249.9 192.7,233.8 269.1,213.6 345.5,161.2 421.8,124.9 498.2,96.6 574.5,60.3"/>
<circle cx="345.5" cy="161.2" r="5" class="a"/>
<text x="40" y="296" text-anchor="start" class="s">day of the month</text>
</svg>
<figcaption>An example month with a $5 budget.</figcaption>
</figure>

The rising line is spending, and the flat lines are alerts at 50% and 80%. The 50% alert on day 12 is the useful one: less than half the month has passed, so you're on course to go over. That's also why the **forecast** alert is worth having. It warns you while there's still time.

## What costs money while you sleep

| Resource | Billed while… | To stop the charges |
|----------|---------------|---------------------|
| EC2 instance | **running** (compute); EBS volume even when **stopped** | stop it; **terminate** when done |
| Public IPv4 / Elastic IP | allocated (public IPv4 addresses are charged hourly) | release unused Elastic IPs |
| RDS instance | running, plus storage and backups always | stop (it auto-starts after 7 days) or **delete** |
| S3 | storage (GB-month) + requests + data out | delete objects; [lifecycle rules](s3.md#lifecycle-rules) |
| NAT gateway, load balancer | every hour they exist | delete |

New accounts get Free Tier offers or credits. Check the current terms on [aws.amazon.com/free](https://aws.amazon.com/free/),
because they change over time, and pick instance types and options labelled *Free tier eligible*.

Find leftovers: **Billing → Bills** (charges per service and Region) and **Cost Explorer**, or from the CLI:
`aws ce get-cost-and-usage …` (see [AWS CLI command sheet](aws-cli-commands.md)).

| Billing tool | Question it answers |
|--------------|---------------------|
| **Bills** | what am I being charged for this month? |
| **Cost Explorer** | how did spending change, and which service caused it? |
| **Budgets** | tell me when I pass this amount |
| **Cost Anomaly Detection** | tell me when something looks unusual |
| **Pricing Calculator** | what would this design cost? |
| **Cost allocation tags** | which project spent it? |
| **Compute Optimizer** | which machines are too big? |

### Estimate before you launch

Most bills are a price per hour multiplied by hours, plus storage. With made-up round prices:

```text
Server     $0.0100 an hour × 730 hours in a month   = $7.30
Public IP  $0.0050 an hour × 730                    = $3.65
Disk       20 GB × $0.10 per GB-month               = $2.00
                                                     -------
Left on all month                                     $12.95

Used 2 hours a day, stopped otherwise (60 hours):
Server  60 × $0.0100 = $0.60, IP 60 × $0.0050 = $0.30, disk $2.00  = $2.90
```

Look up real prices in the [AWS Pricing Calculator](https://calculator.aws/). Notice that the disk costs the same in both cases, and that turning things off saved more than any discount would.

### The classic surprises

| Surprise | Why it happens | Prevention |
|----------|----------------|------------|
| NAT gateway | charged every hour plus per GB, even when idle | don't create one for a lab |
| A forgotten Region | the console shows one Region at a time | check *Bills*, which lists all of them |
| Old snapshots and disks | they stay after the server is deleted | look under EC2 → Volumes and Snapshots |
| Data transfer out | sending data to the internet is charged | keep traffic in one Region; use a CDN |
| Leaked access key | someone else starts large servers | no long-term keys; budget alerts |

### After every lab: a two-minute tidy-up

- [ ] EC2: instances terminated, volumes and Elastic IPs gone
- [ ] RDS: instance deleted, no snapshots left that you don't need
- [ ] VPC: no NAT gateways; no load balancers under EC2
- [ ] S3: test buckets emptied
- [ ] **Look at Bills again the next day**, because charges arrive late

## Check yourself

??? question "You stopped your EC2 instance, but you're still being charged. For what?"
    The disk (EBS) is still stored, and an Elastic IP is charged whether or not it's in use. Terminate the instance and release the address if you no longer need them.

??? question "Your budget is $5 and you've spent $40. Why didn't AWS stop you?"
    A budget only sends messages unless you add actions. And because billing data can be hours old, even actions can't guarantee an exact limit.

## Related
[IAM](iam.md) · [Cloud computing](cloud-computing.md) · [EC2 lifecycle & billing](ec2.md#instance-states-and-billing) · [S3 storage classes](s3.md#storage-classes-hot-vs-cold)

## Sources
- AWS: [AWS account root user](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_root-user.html) · [Managing your costs with AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) · [AWS Free Tier](https://aws.amazon.com/free/)
- AWS: [Security best practices in IAM](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
