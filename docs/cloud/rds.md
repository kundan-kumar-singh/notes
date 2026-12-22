# Amazon RDS: managed relational databases

!!! abstract "Definition"
    **Amazon RDS** is a **managed service for relational databases**: AWS handles installation, backups, patches and failover, and you handle tables, queries and access.

    - **Multi-AZ:** a standby copy, for **survival**. **Read replica:** a readable copy, for **speed**.
    - **Endpoint:** the host name your app connects to.

??? quote "Official wording"
    "Amazon Relational Database Service (Amazon RDS) is a web service that makes it easier to set up,
    operate, and scale a relational database in the AWS Cloud." "A DB instance is an isolated database environment in the
    AWS Cloud." ([What is Amazon RDS?](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html))

!!! tip "In plain words"
    Running your own database is owning a car: you service it, insure it and fix it at midnight. RDS is a lease with servicing included. You still drive, and you're still responsible for where you go: your tables, queries and passwords.

## Self-managed vs managed

| Task | Postgres on your laptop or [EC2](ec2.md) | RDS |
|------|------------------------------------|-----|
| Install, upgrade, OS patches | you | AWS (in your maintenance window) |
| Backups, point-in-time restore | you (cron + scripts) | automatic, configurable retention |
| Standby replica + failover | you (hard) | Multi-AZ checkbox |
| Monitoring | you | CloudWatch metrics, Performance Insights |
| OS / superuser access | yes | **no** (you get a master user, not `root` on the host) |
| Cost | instance only | a bit more; you pay for the operations work AWS does |

Engines: PostgreSQL, MySQL, MariaDB, Oracle, SQL Server, Db2, and **Aurora** (AWS's own MySQL- and Postgres-compatible engine).
RDS is the *service*; Aurora and PostgreSQL are *engines* inside it.

## Creating one (the choices that matter)

| Setting | Meaning | Learning default |
|---------|---------|------------------|
| Engine & version | e.g. PostgreSQL 17 | latest standard-support version (extended support costs extra) |
| Template | Production / Dev-Test / **Free tier** | Free tier |
| DB instance identifier | name of the instance (not of the database) | `demolab-rds-postgres` |
| Master username / password | admin login | `postgres` + a strong password (or Secrets Manager) |
| Instance class | CPU/RAM, e.g. `db.t4g.micro` | smallest free-tier eligible |
| Storage | GB of gp3, autoscaling | 20 GB |
| **Connectivity** | VPC, subnet group, **Public access**, [security group](vpc-security-groups.md) | default VPC, Public access **Yes** *for the lab only* |
| Port | 5432 for Postgres | 5432 |
| Initial database name | if empty, no app database is created (only the default `postgres` DB) | `demolab` |

## High availability: Multi-AZ
> "In a Multi-AZ DB instance deployment, Amazon RDS automatically provisions and maintains a synchronous standby replica in
> a different Availability Zone." ([Multi-AZ DB instance deployments](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html))

If the primary's AZ fails, RDS **fails over** to the standby and repoints the same endpoint DNS name, usually within a minute or two. It roughly
doubles the instance cost. Use it in production and leave it off for labs. (Read replicas are a separate feature, for scaling reads.)

```mermaid
flowchart LR
  A["App<br/>uses one name:<br/>mydb.abc.rds.amazonaws.com"] --> P
  subgraph Z1["AZ a"]
    P[("Primary<br/>reads and writes")]
  end
  subgraph Z2["AZ b"]
    S[("Standby<br/>not readable")]
  end
  P == "synchronous copy" ==> S
  P -. "asynchronous copy" .-> R[("Read replica<br/>separate name, reads only")]
```

| | Multi-AZ standby | Read replica |
|-|------------------|--------------|
| Purpose | **survive** a failure | **share** the reading load |
| Copy | synchronous: nothing committed is lost | asynchronous: can be seconds behind |
| Can you query it? | no (in the classic two-instance setup) | yes |
| Takes over by itself | yes | no, you promote it |

During a failover, open connections are cut. Your app must **reconnect and retry**; it doesn't happen by magic. And because a replica lags, a user may not see something they've just saved if you read it from there.

| Deployment | Copies | Standby readable? | For |
|------------|--------|:-----------------:|-----|
| **Single-AZ** | 1 | — | learning, tests |
| **Multi-AZ instance** | 1 + 1 standby | no | normal production |
| **Multi-AZ cluster** | 1 writer + 2 readers in three zones | yes | production that also needs reading capacity |
| **Read replicas** | several, can be in other Regions | yes | many reads, reports |
| **Aurora** | storage copied across three zones, up to 15 replicas | yes | high load, fast failover |
| **Aurora Serverless v2** | capacity follows the load | yes | changing load |

### Database words

| Term | Definition |
|------|------------|
| **Transaction** | several changes that succeed or fail together |
| **ACID** | the promises of a transaction: **a**tomic, **c**onsistent, **i**solated, **d**urable |
| **Primary key** | the column that identifies each row |
| **Foreign key** | a column that points to a row in another table |
| **Index** | a sorted lookup that avoids reading the whole table |
| **Replication lag** | how far a replica is behind |
| **Failover** | switching to the standby |
| **Point-in-time recovery** | restoring to a chosen second |
| **Parameter group** | the database settings you may change |
| **Migration** | a versioned change to the table structure |

## Connecting
> "The DB instance endpoint, which serves as the host name (DNS name) for the instance." ([Connecting to RDS for PostgreSQL](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ConnectToPostgreSQLInstance.html))

You need: **endpoint** (e.g. `demolab-rds-postgres.abc123.ap-south-1.rds.amazonaws.com`), **port** 5432, **user**, **password** and **database name**.

1. Status = *Available*.
2. The security group has an **inbound** rule: PostgreSQL TCP 5432 from **your IP**/32 (or from your app's SG).
3. Public access = Yes, if you connect from outside the VPC. Otherwise connect from EC2 or through an [SSH tunnel](../tools/ssh.md#tunnelling-port-forwarding).
4. Use a client: `psql`, **DBeaver**, pgAdmin, the VS Code PostgreSQL extension, or Python.

```mermaid
flowchart LR
  A[Connection fails] --> B{Which message?}
  B -- "timeout" --> C["Security group, or no public access<br/>from outside the VPC"]
  B -- "could not translate host name" --> D["Typo in the endpoint"]
  B -- "password authentication failed" --> E["Network is fine:<br/>wrong user or password"]
  B -- "database ... does not exist" --> F["The instance name isn't the<br/>database name: try 'postgres'"]
  B -- "no pg_hba.conf entry, no encryption" --> G["Encryption is required:<br/>add sslmode"]
  B -- "too many clients already" --> H["Too many connections:<br/>use a pool"]
```

### TLS/SSL
RDS supports encrypted connections, and you can require them with the `rds.force_ssl` parameter. "The `rds.force_ssl` parameter default value is 1 (on) for RDS for PostgreSQL version 15 and later."
Verify the server certificate with AWS's CA bundle:
```bash
curl -o global-bundle.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
psql "host=<endpoint> port=5432 dbname=postgres user=postgres sslmode=verify-full sslrootcert=global-bundle.pem"
```
> "If `sslmode` is set to `verify-full`, libpq will also verify that the server host name matches the name stored in the
> server certificate." ([PostgreSQL: SSL support](https://www.postgresql.org/docs/current/libpq-ssl.html))

### From Python (psycopg 3)
```python
import os, psycopg
with psycopg.connect(
        host=os.environ["PGHOST"], port=5432, dbname="postgres",
        user=os.environ["PGUSER"], password=os.environ["PGPASSWORD"],
        sslmode="verify-full", sslrootcert="global-bundle.pem") as conn:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO notes (body) VALUES (%s) RETURNING id", ("hello",))   # %s placeholders
        print(cur.fetchone()[0])
```
Full script: [`examples/aws/rds_test_db.py`](../examples.md#rds_test_db). Credentials come from [environment variables](../linux/environment-variables.md),
and values are always passed as **parameters** (`%s`), never with f-strings. The psycopg docs comment: "let Psycopg perform the correct
conversion (no SQL injections!)".

### Use a connection pool

Opening a connection costs several network round trips plus a new process on the server, and a small instance allows only around a hundred. A **pool** keeps a few open and lends them out:

```mermaid
flowchart LR
  R1[Request 1] --> P
  R2[Request 2] --> P
  R3[Request 3] -- waits briefly --> P
  P["Pool<br/>max 10 connections"] --> D[(PostgreSQL)]
```

```python
import os
from psycopg_pool import ConnectionPool          # package: psycopg[binary,pool]

pool = ConnectionPool(os.environ["DATABASE_URL"], min_size=1, max_size=10, open=False)
# at startup: pool.open()        at shutdown: pool.close()

def take_seats(concert_id: int, wanted: int) -> bool:
    with pool.connection() as conn:              # borrow; commit on success, roll back on error
        cur = conn.execute(
            "UPDATE concerts SET seats_left = seats_left - %s WHERE id = %s AND seats_left >= %s",
            (wanted, concert_id, wanted))        # check and update in one step, so two buyers can't both win
        return cur.rowcount == 1                 # False: not enough seats left
```

Do the sum: servers × workers × pool size must stay below `max_connections`. Three servers with 4 workers and a pool of 10 can open **120**. For functions such as Lambda, which can start hundreds of copies, use **RDS Proxy**.

### Slow query? Ask the database

```sql
EXPLAIN ANALYZE SELECT * FROM tickets WHERE customer_id = 7;
-- Seq Scan on tickets  (… rows=12 …)          reads the whole table: slow when it's large
--   Rows Removed by Filter: 499988

CREATE INDEX CONCURRENTLY ON tickets (customer_id);
-- Index Scan using tickets_customer_id_idx    goes straight to the 12 rows
```

`CONCURRENTLY` builds the index without blocking writes. Indexes make reading faster and writing a little slower, so add them for queries you really run.

## Cost and cleanup
Stopping an instance pauses compute charges for up to 7 days; after that RDS starts it again automatically. Storage and backups are still billed.
When you finish a lab, **delete** the instance. You can skip the final snapshot if you don't need the data.

## Backups you can trust

| | Automated backups | Manual snapshots |
|-|-------------------|------------------|
| Made | daily, plus a continuous log | when you ask |
| Restore to | any second in the retention period (up to 35 days) | that exact moment |
| Kept after you delete the instance | only if you choose to | yes, until you delete them |

A restore always creates a **new instance with a new endpoint**. It never rewinds the existing one, so your app has to be pointed at the new address.

**Multi-AZ isn't a backup.** If someone runs `DELETE` without a `WHERE`, the standby faithfully deletes everything too. Only a backup helps, and a backup you've never restored is only a hope. Practise it once and write down how long it took.

## Before going to production

- [ ] Public access **off**, and the security group allows only the app's security group
- [ ] Multi-AZ on, deletion protection on
- [ ] Backup retention set, and a restore tested
- [ ] The app uses its **own database user** with limited rights, not `postgres`
- [ ] Password in Secrets Manager with rotation, or IAM database authentication
- [ ] Alarms for free storage, CPU and number of connections

## Check yourself

??? question "The site is slow because of heavy reporting queries. Does Multi-AZ help?"
    No. The classic standby can't be queried. Send the reports to a read replica.

??? question "What's wrong with `f\"SELECT * FROM users WHERE name = '{name}'\"`?"
    A name such as `' OR '1'='1` changes the meaning of the query and returns every user. Pass values separately: `execute("… WHERE name = %s", (name,))`.

## Related
[EC2](ec2.md) · [VPC & security groups](vpc-security-groups.md) · [Cloud computing (IaaS vs managed)](cloud-computing.md) · [Environment variables](../linux/environment-variables.md) · [CRUD](../design/crud-partial-updates.md) · [SSH tunnels](../tools/ssh.md)

## Sources
- AWS RDS User Guide: [What is Amazon RDS?](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html) · [Multi-AZ](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html) · [Connecting to PostgreSQL](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ConnectToPostgreSQLInstance.html) · [SSL with PostgreSQL](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.SSL.html) · [Access scenarios](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.Scenarios.html)
- [PostgreSQL docs: libpq SSL support](https://www.postgresql.org/docs/current/libpq-ssl.html) · [Psycopg 3: basic usage](https://www.psycopg.org/psycopg3/docs/basic/usage.html)
