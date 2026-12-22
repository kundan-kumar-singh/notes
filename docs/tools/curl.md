# curl

!!! abstract "Definition"
    **curl** is a **command-line program that sends a request to a URL and shows the response**. It's the quickest way to test an API without writing code.

    - `-X` method · `-H` header · `-d` body · `--json` JSON body with the right headers · `-i` show response headers · `-v` show everything.

??? quote "Official wording"
    "curl – transfer a URL." curl is "a tool for transferring data from or to a server using URLs"
    over many protocols, HTTP(S) among them. ([curl man page](https://curl.se/docs/manpage.html))

Written by Daniel Stenberg (first release 1998). It ships with macOS, most Linux distributions and Windows 10 (1803+) as `curl.exe`.
It's the standard way to call an API from a terminal, a script, CI, or a server without a browser.

!!! tip "In plain words"
    curl is a browser without the window. You say exactly what to send, and it shows exactly what came back.

## Ways to call an API

| Client | Strength | Limitation |
|--------|----------|------------|
| Browser address bar | instant GET | GET only; no custom headers or body |
| **curl** | any method, header or body; scriptable; available everywhere | quoting rules differ per shell |
| [Swagger UI `/docs`](../fastapi/openapi-swagger.md) | interactive, shows the schema | only for APIs that publish OpenAPI |
| HTTPie, Postman, Insomnia, VS Code REST Client | friendlier UX | must be installed |
| Python `httpx` / `requests` | full programmatic control | you write code |

## Anatomy of a request in curl

```bash
curl -X POST "http://127.0.0.1:8000/concerts?announce=true" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: $API_KEY" \
     -d '{"artist": "Blue Lanterns", "starts_at": "2027-09-12T19:30", "price": 3500}'
```

| Part of the [HTTP message](../web/http.md#anatomy-of-a-message) | curl option |
|-------------------------------|-------------|
| [method](../web/http-methods.md) | `-X METHOD` (default GET; `-d` implies POST) |
| [URL](../web/url.md) with path + query | the argument (quote it!) |
| [headers](../web/headers.md) | `-H "Name: value"` (repeatable) |
| [body](../web/json.md) | `-d 'data'` or `--data-binary @file.json` |
| JSON shortcut | `--json '{"a":1}'` sets the body and the `Content-Type`/`Accept` JSON headers (curl ≥ 7.82) |

```mermaid
flowchart LR
  A["-X POST"] --> M["POST /concerts?announce=true HTTP/1.1"]
  B["the URL"] --> M
  C["-H 'Content-Type: ...'"] --> H["Content-Type: application/json"]
  D["-d '{...}'"] --> BD["{ 'artist': ... }"]
  M --> R[One HTTP request]
  H --> R
  BD --> R
```

## Options you'll actually use

| Option | Meaning |
|--------|---------|
| `-i` | include response status line + headers |
| `-v` | verbose: shows the raw request and response (best for debugging) |
| `-s` | silent (no progress bar) |
| `-o file` | write the body to a file |
| `-L` | follow redirects |
| `-w "%{http_code}\n"` | print the status code |
| `-u user:pass` | Basic auth |
| `-H "Authorization: Bearer $TOKEN"` | bearer token |

| More options | Meaning |
|--------------|---------|
| `-I` | send `HEAD`: headers only |
| `-O` | save under the remote file's name |
| `-F "photo=@cat.jpg"` | upload a file as a form (`multipart/form-data`) |
| `-d @body.json` | read the body from a file |
| `-G --data-urlencode "q=a b"` | put encoded data in the query string |
| `-b "session=abc"` / `-c cookies.txt` | send a cookie / save received cookies |
| `-A "my-app/1.0"` | set the `User-Agent` |
| `-x http://proxy:3128` | go through a proxy |
| `--resolve example.com:443:127.0.0.1` | pretend DNS returned this address |
| `--compressed` | ask for a compressed response and unpack it |
| `-k` | skip certificate checks; local testing only |
| `-C -` | resume a broken download |

### Reading `-v` output

```text
$ curl -v http://127.0.0.1:8000/concerts/42
*   Trying 127.0.0.1:8000...                 ← * is curl telling you what it's doing
* Connected to 127.0.0.1 (127.0.0.1) port 8000
> GET /concerts/42 HTTP/1.1                  ← > is what you sent
> Host: 127.0.0.1:8000
> User-Agent: curl/8.7.1
> Accept: */*
>
< HTTP/1.1 200 OK                            ← < is what came back
< content-type: application/json
<
{"id":42,"artist":"Blue Lanterns"}           ← the body
```

Read it from the top. If you never see `Connected`, it's a network problem. If you see `>` lines but the wrong status, compare what you *actually* sent with what you meant to send.
`-v` prints your `Authorization` header too, so remove it before sharing the output.

## Recipes for a CRUD API

```bash
B=http://127.0.0.1:8000
curl "$B/concerts?genre=jazz&limit=2"                                              # list (query)
curl "$B/concerts/42"                                                              # read (path)
curl --json '{"artist":"Blue Lanterns","starts_at":"2027-09-12T19:30","price":3500}' "$B/concerts"   # create
curl -X PATCH --json '{"price":4000}' "$B/concerts/42"                             # partial update
curl -i -X DELETE -H "X-API-Key: $API_KEY" "$B/concerts/42"                        # delete
```

## Using curl in scripts

By default, curl exits with success (0) even when the server says 500, so a script carries on as if all is well. These options fix that:

```bash
#!/usr/bin/env bash
set -euo pipefail

body=$(curl --fail-with-body --silent --show-error \
            --connect-timeout 5 --max-time 20 \
            --retry 3 \
            -H "Authorization: Bearer $API_TOKEN" \
            "https://api.example.com/concerts?genre=jazz")

echo "$body" | jq -r '.items[] | "\(.id)\t\(.artist)"'
```

| Option | Why it matters in a script |
|--------|----------------------------|
| `--fail-with-body` | exits with an error on 4xx/5xx, and still shows the message (curl ≥ 7.76) |
| `-sS` | no progress bar, but still prints errors |
| `--connect-timeout`, `--max-time` | without them, a stuck server hangs the script |
| `--retry 3` | retries timeouts and codes such as 429 and 503 |

Keep tokens in an environment variable or a file, not typed in the command, where they'd be saved in your shell history.

### Where is the time going?

```bash
curl -s -o /dev/null -w 'dns %{time_namelookup}s | tcp %{time_connect}s | tls %{time_appconnect}s | first byte %{time_starttransfer}s | total %{time_total}s\n' https://example.com
```

The numbers are cumulative. A large gap between `tls` and `first byte` means the **server** was thinking. A large gap between `first byte` and `total` means the response is big or the connection is slow.

## Quoting across shells

The most common curl failure has nothing to do with curl. **The shell rewrites the command before curl sees it.**

| Character | bash / zsh | Windows cmd | PowerShell |
|-----------|-----------|-------------|------------|
| `&` | run in background | command separator ("'limit' is not recognized…") | reserved |
| `?` `*` | glob (zsh: "no matches found") | — | — |
| line continuation | `\` | `^` | `` ` `` |
| string quotes | `'single'` (literal) or `"double"` | **double only** | single or double |

Rules:

1. **Always quote URLs that contain `?` or `&`.**
2. **bash/zsh:** wrap JSON in single quotes: `-d '{"a": 1}'`.
3. **cmd:** use double quotes and escape the inner ones: `-d "{\"a\": 1}"`. Keep the command on one line or use `^`.
4. **PowerShell:** call `curl.exe`, because plain `curl` is an alias for `Invoke-WebRequest` in Windows PowerShell 5.1.
   Or write the JSON to a file and use `--data-binary "@body.json"`, which works in every shell.

Swagger's "copy as curl" output uses `\` line continuations, which only work in bash/zsh.

## Debugging by exit code

```mermaid
flowchart LR
  A[curl failed] --> B{Exit code?}
  B -- 6 --> C["Name not found<br/>check spelling and DNS"]
  B -- 7 --> D["Couldn't connect<br/>is it running? right port?"]
  B -- 28 --> E["Timed out<br/>firewall or slow server"]
  B -- 35 --> F["TLS handshake failed<br/>http on an https port?"]
  B -- 60 --> G["Certificate not trusted"]
  B -- 22 --> H["Server returned 4xx or 5xx<br/>with a --fail option"]
```

Show the code with `echo $?` straight after the command. For exit code 60, `-k` turns off certificate checking. Use it only for local testing, because it also removes the protection.

| Exit code | Meaning | Look at |
|:---------:|---------|---------|
| 0 | the exchange worked (even if the status was 500) | the status code |
| 3 | the URL is malformed | spelling and quoting |
| 6 | the host name couldn't be resolved | DNS, spelling |
| 7 | couldn't connect | is the server running, and is the port right? |
| 22 | status 400 or higher, with `--fail` | the response body |
| 28 | timed out | firewall, slow server |
| 35 | the TLS handshake failed | `https` used on an `http` port? |
| 47 | too many redirects | a redirect loop |
| 52 | the server sent nothing back | did the app crash? |
| 56 | the connection broke while receiving | network, proxy |
| 60 | the certificate isn't trusted | expired, self-signed, wrong name |

## Check yourself

??? question "`curl http://127.0.0.1:8000/items?a=1&b=2` returns too many results and prints a job number. Why?"
    The unquoted `&` ended the command and ran it in the background, so the server saw only `a=1`. Quote the URL.

??? question "You add `-d` and the request becomes a POST. How do you send `-d` data as a query string instead?"
    Add `-G`. With `--data-urlencode "q=R&B nights"`, it also encodes the value safely: `curl -G --data-urlencode "q=R&B nights" URL`.

## Related
[HTTP](../web/http.md) · [URL](../web/url.md) · [Headers](../web/headers.md) · [OpenAPI & Swagger](../fastapi/openapi-swagger.md)

## Sources
- [curl man page](https://curl.se/docs/manpage.html) · [curl manual](https://curl.se/docs/manual.html) · [curl for Windows](https://curl.se/windows/)
- D. Stenberg, [*Everything curl*](https://everything.curl.dev/) (free book)
- [HTTPie CLI docs](https://httpie.io/docs/cli) (alternative client)
