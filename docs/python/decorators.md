# Decorators

!!! abstract "Definition"
    A **decorator** is a **function that takes a function and returns a replacement for it**, applied with `@name` above the definition.

    - `@timed` above `def slow()` means exactly `slow = timed(slow)`.
    - **Two uses:** *wrap* a function to add behaviour (timing, retry), or *register* it somewhere (`@app.get`).

??? quote "Official wording"
    A decorator is "a function returning another function, usually applied as a function transformation
    using the `@wrapper` syntax. … The decorator syntax is merely syntactic sugar, the following two function definitions
    are semantically equivalent:" ([Python glossary](https://docs.python.org/3/glossary.html))

    ```python
    def f(arg): ...
    f = staticmethod(f)

    @staticmethod
    def f(arg): ...
    ```

Introduced by [PEP 318](https://peps.python.org/pep-0318/) (Python 2.4).

!!! tip "In plain words"
    A decorator is gift wrap. The present inside is the same function, but now something happens when you open it (before the call) and afterwards. You can wrap any function without changing its code.

## Building one

```python
import functools, time

def timed(func):                       # takes a function…
    @functools.wraps(func)             # keeps func's name/docstring
    def wrapper(*args, **kwargs):      # …defines a new one…
        start = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"{func.__name__} took {time.perf_counter() - start:.4f}s")
        return result
    return wrapper                     # …and returns it

@timed                                 # same as: slow = timed(slow)
def slow(n):
    return sum(range(n))
```

The ingredients are **functions as values** (they can be passed and returned), **closures** (`wrapper` remembers `func`)
and `*args/**kwargs` ([Unpacking](unpacking-comprehensions.md)).

```mermaid
sequenceDiagram
  participant C as Caller
  participant W as wrapper
  participant F as original slow()
  C->>W: slow(1000)
  Note over W: start the timer
  W->>F: func(1000)
  F-->>W: 499500
  Note over W: stop the timer, print
  W-->>C: 499500
```

**Two moments matter.** The decorator itself runs **once, when the function is defined** (usually at import). The wrapper runs **every time the function is called**:

```python
def loud(func):
    print("decorating", func.__name__)      # once, at definition
    def wrapper(*args, **kwargs):
        print("calling", func.__name__)     # on every call
        return func(*args, **kwargs)
    return wrapper

@loud
def hello(): ...        # prints: decorating hello
hello()                 # prints: calling hello
hello()                 # prints: calling hello
```

**Why `functools.wraps`?** Without it, the decorated function forgets who it is: `slow.__name__` becomes `'wrapper'` and its docstring and
signature disappear. That breaks debugging, and it breaks FastAPI, which reads the signature to find your parameters.

## Decorators with arguments

`@app.get("/concerts")` has arguments, so it's a function that **returns a decorator**:

```python
def route(path):                # 1. called with the argument
    def decorator(func):        # 2. receives the function
        ROUTES[path] = func     # 3. registers it
        return func             #    returns it unchanged
    return decorator

@route("/concerts")             # ROUTES["/concerts"] = list_concerts
def list_concerts(): ...
```

### A decorator you'd really use: retry

Three layers: arguments, then the function, then each call.

```python
import functools, time

def retry(times=3, delay=0.1, on=(ConnectionError,)):     # 1. settings
    def decorator(func):                                  # 2. the function
        @functools.wraps(func)
        def wrapper(*args, **kwargs):                     # 3. each call
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except on:
                    if attempt == times:
                        raise                             # out of tries: show the real error
                    time.sleep(delay * 2 ** (attempt - 1))
        return wrapper
    return decorator

@retry(times=3)
def fetch(): ...
```

### Stacking order

Decorators apply from the bottom up, and calls run from the top down:

```python
@a
@b
def f(): ...        # the same as f = a(b(f))
```

```mermaid
flowchart LR
  C[call f] --> A1[a: before] --> B1[b: before] --> F[f runs] --> B2[b: after] --> A2[a: after] --> R[result]
```

In FastAPI, the route decorator must be **on top**. `@app.get` registers whatever it's given, so a decorator placed above it wraps a function FastAPI never calls.

## How FastAPI uses decorators

A FastAPI **path operation decorator** works like `route` above. `@app.get("/concerts/{id}")` **registers** the function
as the handler for `GET` on that path and returns it **unchanged**. When a request arrives, FastAPI finds the
registered function, works out its parameters from their [type hints](type-hints.md), and calls it.

Other decorators you will see: `@app.exception_handler(...)` ([Error handling](../fastapi/error-handling.md)),
Pydantic's `@field_validator` / `@model_validator` ([Pydantic](../fastapi/pydantic.md#6-custom-validators)),
`@classmethod`, `@staticmethod`, `@property`, `@functools.cache`.

```mermaid
flowchart LR
  subgraph I["When the file is imported"]
    D["@app.get('/concerts')"] --> RT[("Route table<br/>GET /concerts → list_concerts")]
  end
  subgraph Q["When a request arrives"]
    RQ[GET /concerts] --> LK[look up the route] --> CALL[call list_concerts]
  end
  RT -.-> LK
```

This explains a common puzzle: if a file containing routes is never imported, its endpoints give 404, because the decorators never ran.

### Decorators that come with Python

| Decorator | What it does |
|-----------|--------------|
| `@property` | call a method as if it were an attribute: `order.total` |
| `@classmethod` | receives the class (`cls`), often for alternative constructors |
| `@staticmethod` | a plain function kept inside a class |
| `@dataclass` | writes `__init__`, `__repr__` and `__eq__` for you |
| `@functools.wraps(f)` | keeps the original name and docstring |
| `@functools.cache` / `@lru_cache(maxsize=128)` | remember results: without limit / the most recent |
| `@functools.cached_property` | compute once for each object |
| `@functools.singledispatch` | choose a version by the first argument's type |
| `@contextlib.contextmanager` | turn a generator into a `with` block |
| `@abc.abstractmethod` | subclasses must implement it |
| `@typing.override` | tells the checker that this replaces a parent method (3.12) |
| `@warnings.deprecated("…")` | warns whoever still uses it (3.13) |

| Kind | Shape | Example |
|------|-------|---------|
| Without arguments | function → function | `@timed` |
| With arguments | settings → decorator → function | `@retry(times=3)` |
| Registering | stores the function and returns it unchanged | `@app.get("/")` |
| Class as decorator | an object with `__call__` keeps state | a call counter |
| On a class | class → class | `@dataclass` |

## Common mistakes

- **Forgetting `return` in the wrapper.** The function appears to return `None`.
- **Wrapping an `async def` with a normal wrapper.** A timer would measure only the creation of the coroutine, about zero seconds. Write `async def wrapper` and `await func(...)`.
- **Using a decorator for per-request checks in FastAPI.** [Dependencies](../fastapi/dependency-injection.md) do that better: they can read headers and they appear in the docs.

## Check yourself

??? question "What's the difference between `@timed` and `@retry(times=3)`?"
    `@timed` passes your function straight to `timed`. `@retry(times=3)` first calls `retry(...)`, which returns the real decorator, and *that* receives your function. Hence the extra layer.

??? question "Is `@app.get` a wrapper like `timed`?"
    No. It registers your function in the route table and returns it unchanged, so you can still call it directly in a test.

## Related
[FastAPI → path operations](../fastapi/fastapi.md#path-operations) · [Unpacking](unpacking-comprehensions.md) · [Pydantic validators](../fastapi/pydantic.md#6-custom-validators)

## Sources
- Python docs, [Glossary: decorator](https://docs.python.org/3/glossary.html) · [Function definitions](https://docs.python.org/3/reference/compound_stmts.html#function-definitions)
- [PEP 318: Decorators for Functions and Methods](https://peps.python.org/pep-0318/)
- Real Python, [Primer on Python Decorators](https://realpython.com/primer-on-python-decorators/)
