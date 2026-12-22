# Glossary (A–Z)

One-line definitions. Follow the link for the full topic page.

| Term | Definition | Page |
|------|------------|------|
| **201 / 204 / 404 / 422 …** | three-digit codes describing a response's result | [Status codes](web/status-codes.md) |
| **2>&1** | redirect stderr to wherever stdout currently points | [Logs & redirection](linux/redirection-logs.md) |
| **ABAC / RBAC** | attribute- / role-based authorization models | [Authn vs authz](design/authentication-authorization.md#authorization-models) |
| **Access key** | long-term AWS credential (ID + secret) for CLI/SDK; never commit it | [IAM](cloud/iam.md#mfa-and-access-keys) |
| **ACID** | the promises of a database transaction: atomic, consistent, isolated, durable | [RDS](cloud/rds.md#database-words) |
| **AMI** | Amazon Machine Image: the OS + software an EC2 instance boots from | [EC2](cloud/ec2.md) |
| **Annotated** | `Annotated[T, meta]`: type `T` plus metadata that tools such as FastAPI read | [Annotated & Literal](python/annotated-literal.md) |
| **API** | a contract that lets software interact with an application | [API](web/api.md) |
| **API key** | a long secret identifying a calling application, sent in a header | [Authn vs authz](design/authentication-authorization.md) |
| **as_completed** | yields futures in the order they finish | [concurrent.futures](concurrency/concurrent-futures.md) |
| **ASGI** | async interface between Python web servers and apps: `app(scope, receive, send)` | [ASGI & Uvicorn](fastapi/asgi-uvicorn.md) |
| **asyncio** | library for single-threaded concurrency with `async`/`await` | [asyncio](concurrency/asyncio.md) |
| **Authentication** | establishing *who* the caller is (failure → 401) | [Authn vs authz](design/authentication-authorization.md) |
| **Authorization** | deciding *whether* the caller may act (failure → 403) | [Authn vs authz](design/authentication-authorization.md) |
| **Authorization header** | `Authorization: <scheme> <credentials>` | [Headers](web/headers.md) |
| **Availability Zone (AZ)** | an isolated location (data centres) inside an AWS Region | [Cloud computing](cloud/cloud-computing.md#aws-global-infrastructure) |
| **Awaitable** | an object usable in `await`: coroutine, Task, Future | [asyncio](concurrency/asyncio.md) |
| **AWS CLI** | command-line tool that calls AWS APIs (`aws s3 ls`) | [AWS CLI](cloud/aws-cli.md) |
| **Background task** | work run after the response is sent | [Background tasks](design/background-tasks.md) |
| **BaseModel** | the Pydantic base class for validated data models | [Pydantic](fastapi/pydantic.md) |
| **Bearer token** | `Authorization: Bearer <token>`; whoever holds it is authorised | [Authn vs authz](design/authentication-authorization.md) |
| **Blocking call** | a call that doesn't return until its work is done, stalling the calling thread | [Processes & threads](concurrency/processes-threads.md#blocking-calls) |
| **Body (content)** | the payload of an HTTP message, usually JSON | [JSON & bodies](web/json.md) |
| **Bucket (S3)** | a container for objects; globally unique name | [S3](cloud/s3.md) |
| **chmod / chown** | change permission bits / change owner and group | [Permissions](linux/permissions.md) |
| **CIDR** | `address/prefix` notation for IP ranges (`10.0.0.0/16`, `/32` = one IP) | [Networking basics](cloud/networking-basics.md#cidr-notation) |
| **Claim** | one statement inside a token, such as the user ID or expiry | [Authn vs authz](design/authentication-authorization.md) |
| **Client** | the party that starts an HTTP exchange | [Client & server](web/client-server-localhost.md) |
| **Cloud computing** | on-demand network access to a shared pool of configurable resources (NIST) | [Cloud computing](cloud/cloud-computing.md) |
| **Concurrency** | making progress on several tasks over the same period by switching between them | [Processes & threads](concurrency/processes-threads.md#concurrency-vs-parallelism) |
| **Content-Type** | header giving the body's media type, e.g. `application/json` | [Headers](web/headers.md#content-type) |
| **Coroutine** | the object an `async def` function returns; runs when awaited | [asyncio](concurrency/asyncio.md) |
| **CPU-bound** | work limited by computation → use processes | [Processes & threads](concurrency/processes-threads.md#io-bound-vs-cpu-bound-choose-the-right-tool) |
| **CRUD** | Create, Read, Update, Delete | [CRUD](design/crud-partial-updates.md) |
| **CSRF** | an attack where another site makes your browser send a logged-in request | [Authn vs authz](design/authentication-authorization.md) |
| **curl** | command-line tool to "transfer a URL" | [curl](tools/curl.md) |
| **Cursor pagination** | paging by "items after this key" | [Pagination](design/pagination.md#strategy-2-cursor--keyset) |
| **Dead-letter queue (DLQ)** | where jobs go after failing too many times | [Background tasks](design/background-tasks.md) |
| **Decorator** | a function that transforms or registers another function (`@…`) | [Decorators](python/decorators.md) |
| **Dependency injection** | code declares what it needs; a framework supplies it | [Dependency injection](fastapi/dependency-injection.md) |
| **Depends** | FastAPI marker that makes a function a dependency | [Dependency injection](fastapi/dependency-injection.md) |
| **Deserialization / parsing** | text → in-memory object | [JSON](web/json.md#serialization-and-deserialization) |
| **EC2** | AWS virtual servers ("instances") | [EC2](cloud/ec2.md) |
| **Elastic IP** | a static public IPv4 address for an EC2 instance | [EC2](cloud/ec2.md#elastic-ip) |
| **Environment variable** | `NAME=value` passed from a process to its children | [Environment variables](linux/environment-variables.md) |
| **Event loop** | the asyncio scheduler that runs tasks and I/O callbacks | [asyncio](concurrency/asyncio.md) |
| **exclude_unset** | `model_dump` option that keeps only fields explicitly provided | [Pydantic](fastapi/pydantic.md#exclude_unset-precisely) |
| **Executor / pool** | a reusable set of worker threads or processes | [concurrent.futures](concurrency/concurrent-futures.md) |
| **Exit status** | a command's result code: `0` success, non-zero failure (`$?`) | [Shell scripting](linux/shell-scripting.md#exit-codes-and-set--euo-pipefail) |
| **export** | mark a shell variable to be inherited by child processes | [Environment variables](linux/environment-variables.md) |
| **False negative / false positive** | a missed real event / an alarm with no real event | [NIST AI RMF](ai/nist-ai-rmf.md) |
| **FastAPI** | Python framework for APIs based on type hints (Starlette + Pydantic) | [FastAPI](fastapi/fastapi.md) |
| **`&` / `fg` / `bg` / `jobs`** | run in background / bring to foreground / resume in background / list this shell's jobs | [Jobs & signals](linux/jobs-signals.md) |
| **Field()** | Pydantic function to attach defaults, constraints and docs to a model attribute | [Pydantic](fastapi/pydantic.md#2-field-constraints-defaults-docs) |
| **Fragment** | the `#…` part of a URL; never sent to the server | [URL](web/url.md) |
| **Future** | a placeholder for the result of work that is still running | [concurrent.futures](concurrency/concurrent-futures.md) |
| **GIL** | CPython lock letting only one thread run Python bytecode at a time | [The GIL](concurrency/gil.md) |
| **Govern / Map / Measure / Manage** | the four functions of the NIST AI RMF Core | [NIST AI RMF](ai/nist-ai-rmf.md) |
| **HATEOAS** | REST constraint: responses link to the next possible actions | [REST](web/rest.md) |
| **Header (field)** | name/value metadata on an HTTP message; names are case-insensitive | [Headers](web/headers.md) |
| **Horizontal / vertical scaling** | more machines / a bigger machine | [Cloud computing](cloud/cloud-computing.md#reliability-and-scaling-words) |
| **HTTP** | stateless, application-level request/response protocol | [HTTP](web/http.md) |
| **HTTPException** | FastAPI exception that becomes an HTTP error response | [Error handling](fastapi/error-handling.md) |
| **Identity provider (IdP)** | the system that performs the login for other apps | [Authn vs authz](design/authentication-authorization.md) |
| **I/O-bound** | work that mostly waits for network/disk → threads or asyncio | [Processes & threads](concurrency/processes-threads.md#io-bound-vs-cpu-bound-choose-the-right-tool) |
| **IaaS / PaaS / SaaS** | you manage OS+apps / only apps / nothing but configuration | [Cloud computing](cloud/cloud-computing.md#service-models-who-manages-what) |
| **IAM** | AWS service controlling who can do what on which resource | [IAM](cloud/iam.md) |
| **IAM role** | an assumable identity with temporary credentials (EC2, Lambda, cross-account) | [IAM](cloud/iam.md) |
| **Idempotency-Key** | header that lets a server deduplicate retried POSTs | [Idempotency](web/idempotency.md#making-post-safe-to-retry-the-idempotency-key-pattern) |
| **Idempotent** | repeating the request has the same effect as doing it once | [Idempotency](web/idempotency.md) |
| **JSON** | text format: objects, arrays, strings, numbers, booleans, null | [JSON](web/json.md) |
| **JSON Schema** | vocabulary describing valid JSON documents | [JSON](web/json.md#json-schema) |
| **Key pair** | public + private key used to prove identity for SSH | [SSH](tools/ssh.md) |
| **Least privilege** | grant each identity only the permissions it needs | [IAM](cloud/iam.md#rbac-and-least-privilege) |
| **Lifecycle rule (S3)** | automatic transition between storage classes and expiry of objects | [S3](cloud/s3.md#lifecycle-rules) |
| **Limit / offset** | page size / number of items to skip | [Pagination](design/pagination.md) |
| **Literal** | type that allows only the listed values | [Annotated & Literal](python/annotated-literal.md#literal) |
| **localhost / 127.0.0.1** | loopback: "this machine" | [Client & server](web/client-server-localhost.md) |
| **Lock** | lets only one thread into a critical section at a time | [threading](concurrency/threading.md#race-conditions-and-locks) |
| **LTS** | Long-Term Support release (Ubuntu: 5 years of standard security maintenance) | [Linux & VMs](linux/linux-vms.md) |
| **`__main__` guard** | `if __name__ == "__main__":` runs code only when executed directly | [multiprocessing](concurrency/multiprocessing.md#why-if-__name__--__main__) |
| **Method (verb)** | GET/POST/PUT/PATCH/DELETE: the request's purpose | [HTTP methods](web/http-methods.md) |
| **MFA** | multi-factor authentication: password + a second factor | [IAM](cloud/iam.md#mfa-and-access-keys) |
| **model_dump** | Pydantic model → dict | [Pydantic](fastapi/pydantic.md#5-serializing-model_dump) |
| **model_validate(_json)** | dict / JSON text → validated model | [Pydantic](fastapi/pydantic.md#4-creating-and-validating-instances) |
| **Mount** | attach a storage location or folder into the directory tree | [Linux & VMs](linux/linux-vms.md#sharing-files-between-host-and-vm) |
| **mTLS** | TLS where both sides present certificates | [Authn vs authz](design/authentication-authorization.md) |
| **Multi-AZ** | RDS synchronous standby in another AZ with automatic failover | [RDS](cloud/rds.md#high-availability-multi-az) |
| **Multipass** | tool for launching Ubuntu VMs locally | [Linux & VMs](linux/linux-vms.md) |
| **NAT** | router rewrites private addresses to one public IP | [Networking basics](cloud/networking-basics.md#private-vs-public-and-nat) |
| **nohup** | run a command immune to SIGHUP (survives logout) | [Jobs & signals](linux/jobs-signals.md) |
| **Object (S3)** | a file plus its metadata, addressed by a key | [S3](cloud/s3.md) |
| **OIDC (OpenID Connect)** | a login layer on top of OAuth 2.0 | [Authn vs authz](design/authentication-authorization.md) |
| **OpenAPI** | standard machine-readable description of an HTTP API | [OpenAPI & Swagger](fastapi/openapi-swagger.md) |
| **OSI model** | seven numbered layers describing how networks work | [Networking basics](cloud/networking-basics.md) |
| **Pagination** | returning large lists in pages | [Pagination](design/pagination.md) |
| **Parallelism** | tasks executing at the same instant on different cores | [Processes & threads](concurrency/processes-threads.md#concurrency-vs-parallelism) |
| **Passkey** | a login key kept on your device; it can't be phished | [Authn vs authz](design/authentication-authorization.md) |
| **PATCH** | partial update (RFC 5789) | [HTTP methods](web/http-methods.md) · [CRUD](design/crud-partial-updates.md) |
| **Path operation** | FastAPI term for path + method + handler function | [FastAPI](fastapi/fastapi.md#path-operations) |
| **Path parameter** | variable segment of the URL path, `/items/{id}` | [Path parameters](fastapi/path-parameters.md) |
| **PID / PPID** | process ID / parent's process ID | [Processes](linux/processes.md) |
| **Policy (IAM)** | JSON document of Allow/Deny statements: Action, Resource, Condition | [IAM](cloud/iam.md#policies-the-json) |
| **Port** | number selecting the program on a host (0–65535) | [Client & server](web/client-server-localhost.md#port) |
| **Precision / recall** | of alerts, share that were real / of real events, share caught | [NIST AI RMF](ai/nist-ai-rmf.md) |
| **Prefix (S3)** | the "folder-looking" start of a flat object key | [S3](cloud/s3.md#keys-prefixes-and-the-folder-illusion) |
| **Private IP** | RFC 1918 address (10/8, 172.16/12, 192.168/16), not routable on the internet | [Networking basics](cloud/networking-basics.md) |
| **Process** | a running program with its own memory and PID | [Processes & threads](concurrency/processes-threads.md) |
| **PUT** | replace the resource's whole state | [HTTP methods](web/http-methods.md#put-vs-patch) |
| **Pydantic** | Python data-validation library behind FastAPI | [Pydantic](fastapi/pydantic.md) |
| **QUERY** | a safe, idempotent HTTP method with a request body (RFC 10008) | [HTTP methods](web/http-methods.md) |
| **Query parameter** | `?key=value` pair after the path | [Query parameters](fastapi/query-parameters.md) |
| **Queue (multiprocessing)** | process-safe FIFO for passing results between processes | [multiprocessing](concurrency/multiprocessing.md) |
| **Race condition** | the result depends on thread timing, e.g. lost updates | [threading](concurrency/threading.md#race-conditions-and-locks) |
| **Rate limiting** | limiting requests per client per time window (429) | [Rate limiting](design/rate-limiting.md) |
| **RDS** | AWS managed relational databases (Postgres, MySQL…) | [RDS](cloud/rds.md) |
| **ReBAC** | access decided by relationships, such as "owner of the folder" | [Authn vs authz](design/authentication-authorization.md) |
| **Region** | a separate geographic area hosting AWS services | [Cloud computing](cloud/cloud-computing.md#aws-global-infrastructure) |
| **Representation** | the bytes plus metadata transferred to describe a resource's state | [REST](web/rest.md) |
| **Resource** | anything that can be named and identified by a URI | [HTTP](web/http.md#resources) · [REST](web/rest.md#what-is-a-resource) |
| **Response model** | declared output schema that validates and filters responses | [Response model](fastapi/response-model.md) |
| **REST** | architectural style: client–server, stateless, cache, uniform interface, layered, code-on-demand | [REST](web/rest.md) |
| **root (Linux)** | the superuser, UID 0 | [Users & groups](linux/users-groups.md) |
| **Root user (AWS)** | the account's original identity with complete access; use only for account tasks | [AWS account & billing](cloud/aws-account-billing.md) |
| **RTO / RPO** | how long you may be down / how much data you may lose | [Cloud computing](cloud/cloud-computing.md#reliability-and-scaling-words) |
| **run_in_executor** | run a sync function on a thread or process pool from asyncio | [Blocking code in asyncio](concurrency/asyncio-executors.md) |
| **S3** | AWS object storage | [S3](cloud/s3.md) |
| **Safe method** | read-only by definition (GET, HEAD, OPTIONS) | [HTTP methods](web/http-methods.md#two-properties-safe-and-idempotent) |
| **SAML** | XML-based single sign-on used by companies | [Authn vs authz](design/authentication-authorization.md) |
| **Scope** | the limit on what an app may do for a user | [Authn vs authz](design/authentication-authorization.md) |
| **Security group** | stateful virtual firewall for instances and databases (allow rules) | [VPC & security groups](cloud/vpc-security-groups.md) |
| **Serialization** | object → text/bytes (e.g. JSON) | [JSON](web/json.md#serialization-and-deserialization) |
| **Server** | the party that listens and responds | [Client & server](web/client-server-localhost.md) |
| **Shared responsibility** | AWS secures *of* the cloud; you secure what you put *in* it | [Cloud computing](cloud/cloud-computing.md#the-shared-responsibility-model) |
| **Shebang** | first line `#!/usr/bin/env bash` naming the script's interpreter | [Shell scripting](linux/shell-scripting.md) |
| **Signal** | asynchronous notification the kernel delivers to a process | [Jobs & signals](linux/jobs-signals.md) |
| **SIGTERM / SIGKILL / SIGINT / SIGHUP** | polite stop / forced kill / Ctrl-C / terminal hang-up | [Jobs & signals](linux/jobs-signals.md#signals) |
| **SSH** | encrypted remote login protocol (port 22) | [SSH](tools/ssh.md) |
| **SSO** | one login for many apps | [Authn vs authz](design/authentication-authorization.md) |
| **Starlette** | the ASGI toolkit FastAPI is built on | [FastAPI](fastapi/fastapi.md) |
| **Stateless** | each request carries everything needed to understand it | [HTTP](web/http.md) · [REST](web/rest.md) |
| **stdin / stdout / stderr** | file descriptors 0 / 1 / 2 | [Logs & redirection](linux/redirection-logs.md) |
| **Storage class (S3)** | price/latency tier: Standard, IA, Glacier, Deep Archive | [S3](cloud/s3.md#storage-classes-hot-vs-cold) |
| **Structured output** | constraining or validating LLM output against a schema | [LLM structured output](design/llm-structured-output.md) |
| **Subnet** | a range of IP addresses in a VPC, in one AZ | [VPC & security groups](cloud/vpc-security-groups.md) |
| **sudo** | run one command as the superuser, per policy | [Users & groups](linux/users-groups.md) |
| **Swagger UI** | interactive docs page at `/docs` | [OpenAPI & Swagger](fastapi/openapi-swagger.md) |
| **Thread** | a flow of execution inside a process; shares its memory | [threading](concurrency/threading.md) |
| **Time slicing** | OS gives each runnable thread short CPU turns | [Processes & threads](concurrency/processes-threads.md#concurrency-vs-parallelism) |
| **to_thread** | `await asyncio.to_thread(f, …)`: run a blocking function in a thread | [Blocking code in asyncio](concurrency/asyncio-executors.md) |
| **Trustworthy AI** | valid & reliable, safe, secure & resilient, accountable & transparent, explainable, privacy-enhanced, fair | [NIST AI RMF](ai/nist-ai-rmf.md#what-trustworthy-means) |
| **Type hint** | annotation of an expected type; not enforced by Python | [Type hints](python/type-hints.md) |
| **UID / GID** | numeric user / group ID | [Users & groups](linux/users-groups.md) |
| **URI / URL** | identifier / locator of a resource | [URL](web/url.md) |
| **Uvicorn** | ASGI web server that runs FastAPI apps | [ASGI & Uvicorn](fastapi/asgi-uvicorn.md) |
| **Validation** | parse + convert + check data against types and constraints | [Data validation](fastapi/data-validation.md) |
| **Versioning (S3)** | keep multiple variants of an object in a bucket | [S3](cloud/s3.md#versioning) |
| **VPC** | logically isolated virtual network in AWS | [VPC & security groups](cloud/vpc-security-groups.md) |
| **WSGI** | older synchronous server/app interface (PEP 3333) | [ASGI & Uvicorn](fastapi/asgi-uvicorn.md) |
