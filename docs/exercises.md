# Exercises

Each exercise names the topic pages it practises. Do the **dry-run** exercises on paper first: predict the output, *then* run the code.

## A. Concept checks (no code)

1. Label every component of `https://api.example.com:8443/v1/venues/12/concerts?genre=jazz&limit=5#top`. Which part never reaches the server? → [URL](web/url.md)
2. For GET, POST, PUT, PATCH and DELETE: safe? idempotent? typical success code? → [HTTP methods](web/http-methods.md)
3. A client sends a valid token, but the user may not delete. Which status code, and why not the other one? → [Status codes](web/status-codes.md#401-vs-403)
4. Name Fielding's six REST constraints and say which one most "REST" APIs skip. → [REST](web/rest.md)
5. Explain why a client may retry a timed-out PUT automatically but not a POST. → [Idempotency](web/idempotency.md)
6. Does `def f(x: int)` stop `f("5")` from running? What does FastAPI do differently? → [Type hints](python/type-hints.md)
7. For each, say required or optional, and its value when omitted: `a: str`, `b: int = 3`, `c: str | None = None`. → [Query parameters](fastapi/query-parameters.md#required-optional-and-defaults)

??? success "Answers to A"
    1. Scheme `https`, host `api.example.com`, port `8443`, path `/v1/venues/12/concerts`, query `genre=jazz&limit=5`, fragment `top`. The **fragment** never reaches the server.
    2. GET: safe, idempotent, 200. POST: neither, 201. PUT: idempotent, 200 or 204. PATCH: neither by definition, 200. DELETE: idempotent, 204.
    3. **403.** The token proves who they are, so 401 ("I don't know you") would be wrong.
    4. Client–server, stateless, cache, uniform interface, layered system, code-on-demand (optional). Most APIs skip HATEOAS, which is part of the uniform interface.
    5. Repeating a PUT leaves the same final state. Repeating a POST may create a second item, and after a timeout the client can't know whether the first one worked.
    6. No, Python ignores the hint. FastAPI reads it and converts `"5"` to `5` before calling the function, or returns 422.
    7. `a`: required. `b`: optional, `3`. `c`: optional, `None`.

## B. Dry runs

1. Stored concert: `{"starts_at": "2027-09-12T19:30", "price": 3500, "status": "on_sale"}`. A PATCH body `{"price": 4000}` is applied with `model_dump()` and then with `model_dump(exclude_unset=True)`. Write both results. → [Pydantic](fastapi/pydantic.md#exclude_unset-precisely)
2. 23 items; `offset=20, limit=10`. Which slice is returned, and how many items? What about `offset=25`? → [Pagination](design/pagination.md)
3. Predict the status code: `GET /concerts/abc`, `/concerts/0` (with `gt=0`), `/concerts/999` (not stored). → [Path parameters](fastapi/path-parameters.md) · [Data validation](fastapi/data-validation.md)
4. In which order does FastAPI call `get_store`, `pagination`, `require_delete_key` and your handler for `DELETE /concerts/42?offset=0` with no header? What is returned? → [Dependency injection](fastapi/dependency-injection.md#how-fastapi-resolves-a-request)

??? success "Answers to B"
    1. With `model_dump()`, assuming the update model has those three fields: `{"starts_at": None, "price": 4000, "status": None}`, so data is lost. With `exclude_unset=True`: `{"starts_at": "2027-09-12T19:30", "price": 4000, "status": "on_sale"}`.
    2. The slice is `[20:30]`, which returns **3** items (20, 21, 22). With `offset=25` it returns an empty list and no error.
    3. `abc` → 422 (not an integer). `0` → 422 (`gt=0` excludes 0 itself). `999` → 404 (valid, but not stored).
    4. `get_store` runs, then `require_delete_key`, which raises **401**. Your handler never runs. `pagination` isn't called at all, because the DELETE endpoint doesn't declare it, so `offset=0` is simply ignored.

## C. Build

Start from a small concerts API of your own, built by following the [FastAPI pages](fastapi/fastapi.md).

1. Add `GET /concerts/summary` returning how many concerts there are per genre. Make sure it isn't shadowed by `/concerts/{id}`. → [Path parameters → order matters](fastapi/path-parameters.md#order-matters)
2. Add `PUT /concerts/{id}` (full replace) next to PATCH, and show with curl how the two behave differently. → [CRUD](design/crud-partial-updates.md)
3. Return `Location` with the 201 from POST. → [CRUD](design/crud-partial-updates.md#create-post)
4. Add a `@field_validator` that upper-cases and checks `currency`, and a `@model_validator` that makes doors open before the start. → [Pydantic](fastapi/pydantic.md#6-custom-validators)
5. Replace the dict pagination dependency with a `Pagination` class dependency. → [Dependency injection](fastapi/dependency-injection.md)
6. Protect PATCH and DELETE with an `X-API-Key` header dependency (401 when missing, 403 when not allowed). → [Authn vs authz](design/authentication-authorization.md)
7. Support an `Idempotency-Key` on POST. → [Idempotency](web/idempotency.md)
8. Write the curl command for every endpoint, for your own shell. → [curl](tools/curl.md)

??? tip "Stuck on C?"
    The [booking API project](project.md) solves several of these in a different setting: `Location` headers, API keys, idempotency and tests. For exercise 1, the fixed path must be declared **above** `/concerts/{id}`.

## D. Python drills (if any page above felt slow)

Practise: string methods; list slicing; dict `get/update/pop/in`; list and dict
comprehensions with conditions; `*args/**kwargs`; writing a decorator with arguments.
→ [Unpacking & comprehensions](python/unpacking-comprehensions.md) · [Decorators](python/decorators.md)

## E. Python concurrency
1. For each task, choose sequential, threads, processes or asyncio, and say why: (a) call 50 REST APIs, (b) resize 500 images in pure Python, (c) serve 10,000 idle WebSocket clients, (d) one 50 ms DB query. → [Processes & threads](concurrency/processes-threads.md#io-bound-vs-cpu-bound-choose-the-right-tool)
2. **Dry run:** three threads each `time.sleep(1)`. Predict the total time when you (a) `start()` all and then `join()` all, (b) `start(); join()` inside one loop, (c) never call `join()`, and say what prints first. → [threading](concurrency/threading.md)
3. Run [`c2_race_condition.py`](examples.md#c2_race_condition) three times. Why does the "unsafe" number change? Move the `with lock:` so it covers only the write. Is that enough? → [Race conditions](concurrency/threading.md#race-conditions-and-locks)
4. Remove the `if __name__ == "__main__":` guard from [`c3_multiprocessing_primes.py`](examples.md#c3_multiprocessing_primes) and run it on macOS or Windows. Explain the error. → [multiprocessing](concurrency/multiprocessing.md#why-if-__name__--__main__)
5. Rewrite [`c4_pool_executors.py`](examples.md#c4_pool_executors) so that one service raises an exception. Compare what happens with `map` and with `submit` + `as_completed`. → [concurrent.futures](concurrency/concurrent-futures.md#map-vs-submit)
6. In a FastAPI app, write an `async def` endpoint that calls `time.sleep(2)`. Hit it with 5 parallel `curl` requests and time them. Fix it twice: with `asyncio.to_thread` and by changing it to plain `def`. → [asyncio](concurrency/asyncio.md#why-this-matters-for-fastapi) · [Blocking code](concurrency/asyncio-executors.md)

??? success "Answers to E"
    1. (a) Threads or asyncio, because it's nearly all waiting. (b) Processes, because it's pure calculation. (c) asyncio: 10,000 threads would be far too many. (d) Just call it. Nothing overlaps, so concurrency has nothing to gain.
    2. (a) About 1 s. (b) About 3 s, because each thread is finished before the next one starts. (c) The main thread's next line prints first. The program still takes about 1 s, because Python waits for normal (non-daemon) threads before exiting.
    3. It depends on when the threads switch, which changes on every run. Locking only the write is **not** enough: two threads can still read the same old value. The read and the write must be inside the same lock.
    4. Each child imports the script and tries to start more children. Python stops this with a `RuntimeError` about the bootstrapping phase.
    5. With `map`, the exception appears when you reach that result, and the loop ends. With `submit` and `as_completed`, you catch it for that one job and carry on.
    6. Broken: about 10 s for all five, one after another. After either fix: about 2 s.

## F. Linux (do these inside a Linux VM)
1. Create `~/demo-linux/{data,logs,scripts}` with **one** command. Create `notes.txt` in `data`, then list everything 2 levels deep. → [Filesystem](linux/filesystem.md)
2. Create the user `alice` and the group `ai-engineering`, add `alice` to the group **without** removing her other groups, and prove it with `id alice`. → [Users & groups](linux/users-groups.md)
3. Make `report.txt` readable and writable by you, readable by the group, and inaccessible to others. Give the answer in both symbolic and octal form. → [Permissions](linux/permissions.md)
4. Start `python3 -m http.server 8000 &`. Find its PID three different ways and the port it listens on with `ss`, then stop it with SIGTERM. → [Processes](linux/processes.md) · [Signals](linux/jobs-signals.md)
5. Run [`graceful_worker.py`](examples.md#graceful_worker) with `nohup … > app.log 2>&1 < /dev/null &`, follow the log with `tail -f`, then compare `kill -TERM` with `kill -9`. Which one prints "cleanup done"? → [Jobs & signals](linux/jobs-signals.md#graceful-shutdown-in-python)
6. Explain the difference between `cmd > f 2>&1` and `cmd 2>&1 > f`. → [Redirection](linux/redirection-logs.md#redirection-operators)
7. Write `health_check.sh URL`: retry `curl -fsS URL` up to 5 times with a 2-second sleep, print a timestamped result and exit non-zero on failure. Run ShellCheck on it. → [Shell scripting](linux/shell-scripting.md)
8. Set `APP_ENV=staging` without `export` and run a Python script that prints `os.getenv("APP_ENV")`. Then fix it three ways (`export`, a per-command prefix, `set -a; source .env`). → [Environment variables](linux/environment-variables.md)

??? success "Answers to F"
    1. `mkdir -p ~/demo-linux/{data,logs,scripts} && touch ~/demo-linux/data/notes.txt && find ~/demo-linux -maxdepth 2`
    2. `sudo adduser alice`, `sudo addgroup ai-engineering`, `sudo usermod -aG ai-engineering alice`, `id alice`. The `-a` is what keeps her other groups.
    3. `chmod u=rw,g=r,o= report.txt` or `chmod 640 report.txt`.
    4. `jobs -l`, `pgrep -af http.server` and `sudo ss -tlpn 'sport = :8000'` all show it. Then `kill <PID>`.
    5. Only SIGTERM leads to "cleanup done". SIGKILL can't be caught, so no code gets to run.
    6. In the first, both streams go to `f`. In the second, stderr is copied to the *old* stdout (the terminal) before stdout moves to `f`.
    7. One solution:

        ```bash
        #!/usr/bin/env bash
        set -euo pipefail
        url="${1:?usage: $0 URL}"

        for attempt in 1 2 3 4 5; do
          if curl -fsS --max-time 5 -o /dev/null "$url"; then
            echo "$(date '+%F %T') OK $url (attempt $attempt)"
            exit 0
          fi
          (( attempt < 5 )) && sleep 2
        done
        echo "$(date '+%F %T') FAILED $url" >&2
        exit 1
        ```

    8. It prints `None`, because the variable was never exported. Fixes: `export APP_ENV=staging`; `APP_ENV=staging python3 script.py`; or put it in `.env` and run `set -a; source .env; set +a`.

## G. Cloud & AWS (stay within your budget, and clean up at the end)
1. Classify as IaaS, PaaS or SaaS: EC2, RDS, Gmail, Elastic Beanstalk, S3. Name one thing *you* are responsible for in each under the shared responsibility model. → [Cloud computing](cloud/cloud-computing.md)
2. Your public IP is `203.0.113.77`. Write the SSH security-group source for (a) only you, (b) your ISP's /24 range. What does `0.0.0.0/0` allow? → [Networking basics](cloud/networking-basics.md#cidr-notation)
3. Create a $5 monthly **cost budget** with alerts at 80 % actual and 100 % forecasted. → [Account & billing](cloud/aws-account-billing.md#budgets-and-alerts)
4. Create a group `developers` with `ReadOnlyAccess`, an IAM user in it with MFA, and an access key. Configure a CLI **profile** for it and prove who you are with `aws sts get-caller-identity`. Try to create a bucket and read the `AccessDenied` error. → [IAM](cloud/iam.md) · [AWS CLI](cloud/aws-cli.md)
5. Write an IAM policy that allows `s3:GetObject` only under `reports/` in one bucket. → [IAM policies](cloud/iam.md#policies-the-json)
6. Launch a free-tier Ubuntu EC2 instance, SSH in with your key, run `uvicorn main:app --host 0.0.0.0 --port 8000` with your API, open port 8000 to **your IP only**, and call it with `curl` from your laptop. Then **terminate** it. → [EC2](cloud/ec2.md) · [Security groups](cloud/vpc-security-groups.md) · [SSH](tools/ssh.md)
7. Create a bucket, enable versioning, upload the same file twice, and list both versions. Apply [`lifecycle.json`](examples.md#lifecycle). Explain why deleting a `GLACIER` object after 10 days still costs 90 days. → [S3](cloud/s3.md)
8. Use `aws s3 sync` to back up a local folder, change one file and sync again. What was uploaded the second time? → [S3 CLI](cloud/s3.md#working-from-the-cli)
9. Create a free-tier RDS PostgreSQL instance, allow 5432 from your IP, and run [`rds_test_db.py`](examples.md#rds_test_db) with `sslmode=verify-full`. Then delete the instance. → [RDS](cloud/rds.md)

??? success "Answers to G"
    1. EC2: IaaS (you patch the operating system). RDS: managed, close to PaaS (you control who can connect). Gmail: SaaS (you manage accounts and sharing). Elastic Beanstalk: PaaS (you own the code). S3: usually counted as IaaS storage, although there's no server to manage (you control access to the bucket).
    2. (a) `203.0.113.77/32`. (b) `203.0.113.0/24`. `0.0.0.0/0` allows every IPv4 address in the world.
    5. The path goes into the resource:

        ```json
        {
          "Version": "2012-10-17",
          "Statement": [{
            "Effect": "Allow",
            "Action": "s3:GetObject",
            "Resource": "arn:aws:s3:::demo-concert-media/reports/*"
          }]
        }
        ```

    7. `GLACIER` has a minimum storage time of 90 days. Delete after 10, and you're charged for the remaining 80.
    8. Only the changed file, but the *whole* file: S3 can't update part of an object.

    Exercises 3, 4, 6 and 9 are hands-on. You're done when the check named in the exercise works **and** you've cleaned up.

## H. AI risk
1. For an LLM feature that extracts fields from invoices, write one GOVERN, MAP, MEASURE and MANAGE item each. → [NIST AI RMF](ai/nist-ai-rmf.md)
2. A phishing filter produces 40 true positives, 10 false positives and 20 false negatives. Compute precision and recall. Which matters more to the security team, which to users, and how would you change the threshold? → [NIST AI RMF → worked example](ai/nist-ai-rmf.md#worked-example-a-phishing-email-filter)

??? success "Answers to H"
    1. For example. GOVERN: the finance lead owns it and approves changes. MAP: it reads supplier invoices in three languages, and a wrong amount could lead to a wrong payment. MEASURE: the share of correct amounts, per language, on 200 checked invoices. MANAGE: a person approves anything above a set amount, or anything that doesn't match the order.
    2. Precision = 40 / (40 + 10) = **80%**. Recall = 40 / (40 + 20) = **67%**. The security team cares most about recall (missed attacks), and users about precision (lost mail). Lowering the threshold raises recall and lowers precision.
