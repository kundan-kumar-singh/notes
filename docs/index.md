---
hide: [toc]
---

# My engineering notebook

Practical notes on web APIs, Python, FastAPI, Linux and AWS. Each page starts with a short definition and the idea in plain words, shows how it
works with diagrams and worked examples, points out common mistakes, and ends with questions to check yourself.

[Start with APIs](web/api.md){ .md-button .md-button--primary } [Build a project](project.md){ .md-button } [Exercises](exercises.md){ .md-button } [Glossary](glossary.md){ .md-button }

## Topic map

Select a box to open that section.

```mermaid
flowchart LR
  WEB[Web fundamentals] --> FA[FastAPI]
  PY[Python foundations] --> FA
  CC[Python concurrency] --> FA
  FA --> DS[API design]
  LX[Linux] --> AWS[Cloud and AWS]
  DS --> AI[AI risk]
  click WEB "web/api/"
  click PY "python/type-hints/"
  click CC "concurrency/processes-threads/"
  click FA "fastapi/fastapi/"
  click DS "design/crud-partial-updates/"
  click LX "linux/linux-vms/"
  click AWS "cloud/cloud-computing/"
  click AI "ai/nist-ai-rmf/"
```

## Where to start

| You are… | Read in this order |
|----------|--------------------|
| new to APIs | [API](web/api.md) → [HTTP](web/http.md) → [Methods](web/http-methods.md) → [Status codes](web/status-codes.md) → [FastAPI](fastapi/fastapi.md) → [Project](project.md) |
| a Python developer building a service | [Type hints](python/type-hints.md) → [FastAPI](fastapi/fastapi.md) → [Pydantic](fastapi/pydantic.md) → [Dependency injection](fastapi/dependency-injection.md) → [CRUD](design/crud-partial-updates.md) → [Project](project.md) |
| putting an app on a server | [Filesystem](linux/filesystem.md) → [Permissions](linux/permissions.md) → [Processes](linux/processes.md) → [SSH](tools/ssh.md) → [EC2](cloud/ec2.md) → [Security groups](cloud/vpc-security-groups.md) |
| making something faster | [Processes & threads](concurrency/processes-threads.md) → [The GIL](concurrency/gil.md) → [concurrent.futures](concurrency/concurrent-futures.md) → [asyncio](concurrency/asyncio.md) |
| preparing for an interview | the *Check yourself* questions at the end of each page, then the [Exercises](exercises.md) |

<aside class="ask" markdown>
<div markdown>

## Browse by question

**APIs and FastAPI**

- [Where a value in a request comes from](fastapi/fastapi.md#where-does-each-parameter-come-from)
- [Path or query?](web/url.md#path-vs-query-a-design-rule)
- [Why my ID lookup always says "not found"](fastapi/path-parameters.md#type-conversion)
- ["optional" vs "default"](python/type-hints.md#optional--has-a-default)
- [Required or optional query parameters](fastapi/query-parameters.md#required-optional-and-defaults)
- [What a 422 response means](fastapi/data-validation.md#the-422-error-format)
- [Why PATCH wipes my data](fastapi/pydantic.md#exclude_unset-precisely)
- [How to hide a field from clients](fastapi/response-model.md)
- [401 or 403?](web/status-codes.md#401-vs-403)
- [curl fails on Windows](tools/curl.md#quoting-across-shells)
- [How `Depends` actually works](fastapi/dependency-injection.md#how-fastapi-resolves-a-request)
- [How to avoid duplicate POSTs](web/idempotency.md)

**Concurrency**

- [Threads, processes or asyncio?](concurrency/processes-threads.md#io-bound-vs-cpu-bound-choose-the-right-tool)
- [Why threads don't speed up my maths](concurrency/gil.md)
- [Why my counter is wrong with threads](concurrency/threading.md#race-conditions-and-locks)
- [`map` vs `submit` vs `as_completed`](concurrency/concurrent-futures.md#map-vs-submit)
- [Why `time.sleep` freezes my async app](concurrency/asyncio.md#the-one-rule-never-block-the-event-loop)
- [How to call a sync library from async code](concurrency/asyncio-executors.md)

**Linux**

- [`Permission denied` on a script or key](linux/permissions.md#typical-debugging)
- [What `chmod 755` / `400` means](linux/permissions.md#chmod-numeric-octal-form)
- [Which process is using port 8000](linux/processes.md#which-process-is-using-port-8000)
- [Keep my app running after I log out](linux/jobs-signals.md#surviving-logout-nohup--disown)
- [`kill` vs `kill -9`](linux/jobs-signals.md#signals)
- [What `> app.log 2>&1` means](linux/redirection-logs.md#the-production-one-liner-explained)
- [Why Python doesn't see my variable](linux/environment-variables.md#shell-variable-vs-environment-variable)

**Cloud and AWS**

- [IaaS vs PaaS vs SaaS](cloud/cloud-computing.md#service-models-who-manages-what)
- [What `/24` or `0.0.0.0/0` means](cloud/networking-basics.md#cidr-notation)
- [How not to get a surprise AWS bill](cloud/aws-account-billing.md#what-costs-money-while-you-sleep)
- [User vs group vs role vs policy](cloud/iam.md#identities)
- [`Unable to locate credentials` / `AccessDenied`](cloud/aws-cli.md#troubleshooting)
- [SSH or database connection timed out](cloud/vpc-security-groups.md#debugging-connection-timed-out)
- [Why S3 "folders" aren't folders](cloud/s3.md#keys-prefixes-and-the-folder-illusion)
- [Which S3 storage class to use](cloud/s3.md#storage-classes-hot-vs-cold)
- [RDS vs Postgres on EC2](cloud/rds.md#self-managed-vs-managed)

**AI**

- [False positive vs false negative](ai/nist-ai-rmf.md#worked-example-a-phishing-email-filter)

</div>
</aside>

## Primary references
- [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) · [RFC 3986: URI](https://www.rfc-editor.org/rfc/rfc3986.html) · [RFC 5789: PATCH](https://www.rfc-editor.org/rfc/rfc5789.html) · [RFC 8259: JSON](https://www.rfc-editor.org/rfc/rfc8259.html) · [RFC 6585: 429](https://www.rfc-editor.org/rfc/rfc6585.html)
- R. Fielding, [REST (dissertation ch. 5)](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm) · M. Fowler, [Dependency Injection](https://martinfowler.com/articles/injection.html)
- Python docs: [threading](https://docs.python.org/3/library/threading.html) · [multiprocessing](https://docs.python.org/3/library/multiprocessing.html) · [concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html) · [asyncio](https://docs.python.org/3/library/asyncio.html)
- [Linux man pages (man7.org)](https://man7.org/linux/man-pages/) · [GNU Bash manual](https://www.gnu.org/software/bash/manual/bash.html)
- [NIST SP 800-145: Cloud computing](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf) · [NIST AI 100-1: AI RMF](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf) · [AWS documentation](https://docs.aws.amazon.com/)
- [Python docs](https://docs.python.org/3/) · [FastAPI docs](https://fastapi.tiangolo.com/) · [Pydantic docs](https://pydantic.dev/docs/validation/latest/) · [MDN HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP) · [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/)
