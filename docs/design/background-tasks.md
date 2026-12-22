# Background Tasks

!!! abstract "Definition"
    A **background task** is work the server does **after, or separately from, the response**, so the client doesn't wait for it.

    - **Small and can be lost:** run it in the same process (`BackgroundTasks`).
    - **Slow, heavy or must not be lost:** put it in a **queue** and let a separate **worker** do it.
    - **The client needs the result:** return `202 Accepted` and a URL to check.

??? quote "Official wording"
    "You can define background tasks to be run *after* returning a response. This is useful for
    operations that need to happen after a request, but that the client doesn't really have to be waiting for the
    operation to complete before receiving the response. This includes, for example: Email notifications sent after
    performing an action … Processing data." ([FastAPI: Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/))

## Why
The client shouldn't wait for work it doesn't need the result of. Buying a ticket should return **201 as soon as the
payment and the seat are saved**. Drawing the PDF ticket and emailing it can happen a moment later.

```mermaid
sequenceDiagram
  participant C as Client
  participant A as API
  participant M as Mail server
  Note over C,M: Without a background task: 3.1 s
  C->>A: POST /purchases
  A->>A: save (0.1 s)
  A->>M: email the ticket (3 s)
  M-->>A: ok
  A-->>C: 201
  Note over C,M: With a background task: 0.1 s
  C->>A: POST /purchases
  A->>A: save (0.1 s)
  A-->>C: 201
  A->>M: email the ticket (3 s)
```

There's a second benefit: if the mail server is down, the fan still has their seat. The main action no longer depends on a side effect.

## Kinds of background work

| Kind | Example | Typical tool |
|------|---------|--------------|
| **Fire and forget** | write an audit entry | `BackgroundTasks` |
| **Queued job** | convert a video | Celery, RQ, Dramatiq, Arq, Amazon SQS + a worker |
| **Scheduled** | the report at 02:30 every day | cron, Celery beat, Amazon EventBridge |
| **Delayed** | a reminder 24 hours later | a queue with a delay |
| **Event-driven** | several services react to "tickets sold" | Kafka, RabbitMQ, Amazon SNS |
| **Workflow** | charge → ship → email, with undo steps | Temporal, AWS Step Functions |

## FastAPI `BackgroundTasks`

```python
from fastapi import BackgroundTasks

def email_ticket(purchase_id: int, email: str) -> None:
    ...  # draw the PDF and send it (slow)

@app.post("/purchases", status_code=201)
def buy(purchase: PurchaseCreate, background: BackgroundTasks):
    record = save(purchase)
    background.add_task(email_ticket, record["id"], record["email"])
    return record          # response is sent first, then email_ticket runs
```

- Declare a parameter of type `BackgroundTasks`, and FastAPI injects it, much like a [dependency](../fastapi/dependency-injection.md).
- `add_task(func, *args, **kwargs)`; `func` may be `def` or `async def`.
- Tasks can also be added from inside dependencies.
- The class "comes directly from `starlette.background`".

!!! warning "The client never hears about failures"
    The response has already gone. An exception in a background task appears only in your log, so catch it, log it with the record's ID, and consider saving a status such as `email_sent = false`.

Pass **IDs and simple values** to the task, not a database session or object from the request. The session may be closed by the time the task runs, so open a new one inside it.

## Limits, and when to use a real queue

> "If you need to perform heavy background computation and you don't necessarily need it to be run by the same process
> … you might benefit from using other bigger tools like Celery. They tend to require more complex configurations, a
> message/job queue manager, like RabbitMQ or Redis, but they allow you to run background tasks in multiple processes,
> and especially, in multiple servers." (FastAPI docs, *Caveat*)

| | `BackgroundTasks` | Thread / thread pool | Task queue (Celery, RQ, Arq, Dramatiq) |
|-|-------------------|----------------------|----------------------------------------|
| Runs in | the same process, after the response | the same process | separate worker processes or machines |
| Survives a server restart/crash | ✘ (the task is lost) | ✘ | ✔ (messages persisted in the broker) |
| Retries, scheduling, monitoring | ✘ | ✘ | ✔ |
| Setup | none | small | broker + workers |
| Good for | small, best-effort jobs (emails, logs) | blocking I/O inside a request | heavy, long or must-not-lose jobs |

```mermaid
flowchart LR
  A1[API server 1] -- add job --> Q[("Queue<br/>Redis or RabbitMQ")]
  A2[API server 2] -- add job --> Q
  Q -- take job --> W1[Worker 1]
  Q -- take job --> W2[Worker 2]
  W1 -- "failed? try again" --> Q
  W2 -- "failed 5 times" --> DL[("Dead-letter queue<br/>for a person to check")]
```

The queue separates the speed of *accepting* work from the speed of *doing* it. In a rush, jobs wait instead of failing, and you add workers without touching the API.

### The vocabulary of queues

| Term | Definition |
|------|------------|
| **Producer** | the code that puts a job in the queue (your API) |
| **Broker** | the system that stores the jobs (Redis, RabbitMQ, SQS) |
| **Worker / consumer** | the process that takes jobs and runs them |
| **Acknowledgement (ack)** | the worker saying "done, delete it" |
| **Visibility timeout** | how long a taken job stays hidden before others may retry it |
| **Retry with backoff** | trying again after 1 s, 2 s, 4 s, … |
| **Dead-letter queue (DLQ)** | where jobs go after failing too many times, for a person to look at |

| Delivery guarantee | Meaning | What you must do |
|--------------------|---------|------------------|
| **At most once** | may be lost, never repeated | accept the loss (`BackgroundTasks` behaves this way) |
| **At least once** | never lost, may be repeated | make the job [idempotent](../web/idempotency.md). This is the usual one |
| **Exactly once** | neither | hard to guarantee end to end; use *at least once* plus idempotency |

### Choosing

```mermaid
flowchart TD
  A{Does the client need<br/>the result right away?} -- yes --> S[Do it in the request]
  A -- no --> B{Is losing it on a<br/>restart acceptable?}
  B -- no --> Q[Queue + workers]
  B -- yes --> C{Shorter than a<br/>few seconds?}
  C -- yes --> T[BackgroundTasks]
  C -- no --> Q
```

## Related ideas
- **`async` I/O** handles concurrency *during* a request ([ASGI & Uvicorn](../fastapi/asgi-uvicorn.md#sync-vs-async-path-operations)).
- **202 Accepted**: for long jobs, return 202 with a job ID and let the client poll `GET /jobs/{id}`, or receive a webhook.
- Queues also smooth traffic spikes ([Rate limiting](rate-limiting.md)).

## Worked example: a long job the client can follow

Creating a report takes two minutes, too long to hold a connection open:

```mermaid
sequenceDiagram
  participant C as Client
  participant A as API
  participant W as Worker
  C->>A: POST /reports
  A->>W: job 77 (through the queue)
  A-->>C: 202 Accepted, Location: /jobs/77
  C->>A: GET /jobs/77
  A-->>C: 200, status running, 40%
  W->>A: job 77 finished
  C->>A: GET /jobs/77
  A-->>C: 200, status done, result: /reports/501
```

```python
@app.post("/reports", status_code=202)
def request_report(params: ReportParams, response: Response):
    job_id = jobs.create(status="queued", params=params.model_dump())   # save first
    queue.enqueue("build_report", job_id)                               # then hand over
    response.headers["Location"] = f"/jobs/{job_id}"
    return {"job_id": job_id, "status": "queued"}

@app.get("/jobs/{job_id}")
def job_status(job_id: int):
    if (job := jobs.get(job_id)) is None:
        raise HTTPException(404, "Job not found")
    return job          # {"status": "running", "progress": 40}
```

**Jobs can run twice.** If a worker finishes but crashes before saying so, the queue gives the job to someone else. Write jobs so that repeating them is harmless ([Idempotency](../web/idempotency.md)): check `if purchase.ticket_sent_at: return` before sending.

## Check yourself

??? question "You deploy a new version while 30 `BackgroundTasks` emails are waiting. What happens to them?"
    A graceful shutdown gives running tasks a limited time; anything left is lost, with no record. If that matters, use a queue.

??? question "Can `BackgroundTasks` speed up a CPU-heavy image conversion?"
    The response comes back sooner, but the work still uses the web server's process and slows other requests. Send it to a separate worker.

## Related
[ASGI & Uvicorn](../fastapi/asgi-uvicorn.md) · [Dependency injection](../fastapi/dependency-injection.md) · [Rate limiting](rate-limiting.md) · [Status codes](../web/status-codes.md) · [threading](../concurrency/threading.md) · [concurrent.futures](../concurrency/concurrent-futures.md) · [asyncio](../concurrency/asyncio.md)

## Sources
- FastAPI, [Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- [Celery documentation](https://docs.celeryq.dev/)
- [Starlette](https://starlette.dev/)
