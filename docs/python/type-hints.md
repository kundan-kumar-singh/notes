# Type Hints

!!! abstract "Definition"
    A **type hint** is a **note in the code that says what type a value should be**: `def f(n: int) -> str`.

    - **Python ignores it at runtime.** `f("x")` still runs.
    - **Tools use it:** editors for autocomplete, mypy and pyright to find bugs, FastAPI and Pydantic to validate.

??? quote "Official wording"
    A type hint is "an annotation that specifies the expected type for a variable, a class attribute,
    or a function parameter or return value. Type hints are optional and are **not enforced by Python** but they are
    useful to static type checkers. They can also aid IDEs with code completion and refactoring." ([Python glossary](https://docs.python.org/3/glossary.html))

!!! tip "In plain words"
    A type hint is a label on a box: "this should hold a number". Python doesn't open the box to check. Your editor, your tests and frameworks like FastAPI do.

## Syntax

```python
def greeting(name: str) -> str:      # parameter type, then return type after ->
    return "Hello " + name

count: int = 0                        # variable annotation (PEP 526)
concerts: dict[int, dict] = {}        # generic built-in types (Python 3.9+)
```

## The key fact: Python does not enforce them

> "While these annotations are available at runtime through the usual `__annotations__` attribute, **no type checking
> happens at runtime**." … "Python will remain a dynamically typed language, and the authors have no desire to ever
> make type hints mandatory, even by convention." ([PEP 484](https://peps.python.org/pep-0484/))

```python
def add(a: int, b: int) -> int:
    return a + b

add("1", "2")      # returns "12". No error; your editor just underlines it.
```

Type hints are not **type casting**. `int("42")` *converts* a value. `x: int` only *declares* what you expect.
Unlike Java or C#, where a wrong type is a compile error, Python ignores the hint at runtime.

## Who uses type hints?

| Consumer | What it does with them |
|----------|------------------------|
| You and other developers | documentation you can't forget to update |
| IDEs (VS Code/Pylance, PyCharm) | autocomplete, red squiggles |
| Static checkers (mypy, pyright) | find type bugs **before** running the code |
| **Libraries at runtime** (FastAPI, Pydantic, Typer, SQLModel) | read the hints with `typing.get_type_hints()` and **act on them**: parse, convert, validate, document |

The last row is the reason they matter here. **[FastAPI](../fastapi/fastapi.md) reads `concert_id: int` and converts
`"42"` to `42`, returning [422](../web/status-codes.md) if it can't.** Python itself does nothing; the framework does
it. See [Data validation](../fastapi/data-validation.md).

```mermaid
flowchart LR
  H["def get(id: int)"] --> P[Python itself]
  H --> E[Your editor]
  H --> M["mypy or pyright"]
  H --> F["FastAPI and Pydantic"]
  P --> P1["stores it, never checks it"]
  E --> E1["autocomplete and warnings<br/>while you type"]
  M --> M1["finds mistakes before running"]
  F --> F1["converts and rejects bad input<br/>while running"]
```

### What a checker catches for you

The bug here is easy to miss when reading:

```python
def find_concert(concert_id: int) -> dict | None:
    return CONCERTS.get(concert_id)

concert = find_concert(42)
print(concert["artist"])
# mypy: Value of type "dict[Any, Any] | None" is not indexable
```

`find_order` can return `None`, and `None["status"]` crashes. The checker makes you deal with that case now, instead of a user finding it later:

```python
concert = find_concert(42)
if concert is None:
    raise LookupError("no such concert")
print(concert["artist"])      # the checker now knows concert can't be None here
```

This is called **narrowing**: after an `if` check, the checker works out a more precise type.

## Common forms

| Hint | Meaning | Since |
|------|---------|-------|
| `int`, `str`, `float`, `bool`, `bytes` | basic types | 3.5 |
| `list[str]`, `dict[str, int]`, `tuple[int, str]`, `set[int]` | generic containers | 3.9 (earlier: `typing.List`, …) |
| `X \| Y` | union: X or Y ([PEP 604](https://peps.python.org/pep-0604/)) | 3.10 |
| `X \| None` ≡ `Optional[X]` | "X or None" | 3.10 / 3.5 |
| `Any` | anything (opts out of checking) | 3.5 |
| `Literal["a", "b"]` | exactly one of these values ([next page](annotated-literal.md)) | 3.8 |
| `Annotated[T, meta]` | type T plus metadata ([next page](annotated-literal.md)) | 3.9 |
| `Callable[[int], str]` | a function taking int and returning str | 3.5 |
| `-> None` | the function returns nothing | |

### More forms, for larger projects

| Hint | Meaning | Since |
|------|---------|-------|
| `object` | anything, but the checker makes you test it before use | 3.5 |
| `Iterable[T]`, `Sequence[T]`, `Mapping[K, V]` | anything you can loop over / index / look up | 3.9 (from `collections.abc`) |
| `Self` | an instance of the current class | 3.11 |
| `Never` / `NoReturn` | the function never returns | 3.11 / 3.6 |
| `Final` | must not be reassigned | 3.8 |
| `ClassVar[T]` | belongs to the class, not to each object | 3.5 |
| `TypedDict`, with `Required`, `NotRequired` | a dict with known keys | 3.8 / 3.11 |
| `Protocol` | anything with these methods, whatever its class | 3.8 |
| `def first[T](xs: list[T]) -> T` | generic: the same type in and out | 3.12 (earlier: `TypeVar`) |
| `type UserId = int` | a named alias | 3.12 |
| `NewType("UserId", int)` | a distinct type, so IDs can't be mixed up | 3.5 |
| `Awaitable[T]`, `AsyncIterator[T]` | something you `await` / `async for` over | 3.9 (from `collections.abc`) |

### Accept broadly, return precisely

For parameters, ask only for the abilities you need. For return values, say exactly what comes back.

```python
from collections.abc import Iterable, Mapping

def total(prices: Iterable[float]) -> float:      # list, tuple, set or generator all work
    return sum(prices)

def describe(concert: Mapping[str, str]) -> str:  # any dict-like object, and we promise not to change it
    return f"{concert['artist']} at {concert['venue']}"
```

### Describing the shape of a dictionary

`dict[str, Any]` tells the reader almost nothing. Three better options:

| Tool | Checks at runtime? | Use it when |
|------|:------------------:|-------------|
| `TypedDict` | No | the data really is a plain dict and you want editor support |
| `@dataclass` | No | you want a simple object inside your own code |
| Pydantic `BaseModel` | **Yes** | the data comes from outside and can't be trusted |

```python
from typing import TypedDict

class Ticket(TypedDict):
    id: int
    seat: str

def move(ticket: Ticket, new_seat: str) -> None:
    ticket["saet"] = new_seat       # the checker flags the typo
```

## "Optional" ≠ "has a default"

```python
def f(q: str | None): ...        # q may be None, but the caller MUST still pass it
def g(q: str = "x"): ...         # q has a default, so it's not required, but it can never be None
def h(q: str | None = None): ... # not required AND may be None ← the usual "optional parameter"
```

`Optional[X]` is a misleading name: it describes the **type** (None allowed), not whether the argument is required.
FastAPI decides whether a parameter is *required* from the **default value**. See [Query parameters](../fastapi/query-parameters.md#required-optional-and-defaults).

```mermaid
flowchart TD
  A{Does the parameter<br/>have a default?} -- no --> R["Required<br/>q: str | None is still required"]
  A -- yes --> N{Does the type<br/>include None?}
  N -- no --> D["Can be left out, never None<br/>q: str = 'x'"]
  N -- yes --> O["Can be left out and may be None<br/>q: str | None = None"]
```

## Timeline

| PEP | Python | Added |
|-----|--------|-------|
| [3107](https://peps.python.org/pep-3107/) | 3.0 | function annotation *syntax* (no meaning attached) |
| [484](https://peps.python.org/pep-0484/) | 3.5 (2015) | type hint semantics + the `typing` module |
| [526](https://peps.python.org/pep-0526/) | 3.6 | variable annotations |
| [585](https://peps.python.org/pep-0585/) | 3.9 | `list[int]` instead of `List[int]` |
| [586](https://peps.python.org/pep-0586/) | 3.8 | `Literal` |
| [593](https://peps.python.org/pep-0593/) | 3.9 | `Annotated` |
| [604](https://peps.python.org/pep-0604/) | 3.10 | `X \| Y` unions |

## Common mistakes

- **Believing the hint.** `data: dict[str, int] = json.loads(text)` converts and checks nothing. If the text came from outside, validate it with [Pydantic](../fastapi/pydantic.md).
- **Mutable defaults.** `def add(item, items: list = [])` shares one list between all calls. Use `items: list | None = None` and create the list inside.
- **Using `Any` to silence a warning.** It switches off checking for everything the value touches. Use `object` if you truly accept anything.

## Check yourself

??? question "What does `def f(n: int): return n * 2` give for `f('ab')`?"
    `'abab'`. Python ignores the hint and multiplies the string. A type checker would have flagged the call.

??? question "Inside FastAPI, the same hint `n: int` rejects 'ab'. What changed?"
    Python didn't change. FastAPI read the hint when it registered the function, and it converts and checks the value *before* calling your function.

## Related
[Annotated & Literal](annotated-literal.md) · [Data validation](../fastapi/data-validation.md) · [Path parameters](../fastapi/path-parameters.md) · [Pydantic](../fastapi/pydantic.md)

## Sources
- Python docs, [Glossary: type hint, annotation](https://docs.python.org/3/glossary.html) · [`typing` module](https://docs.python.org/3/library/typing.html)
- [PEP 484: Type Hints](https://peps.python.org/pep-0484/)
- FastAPI, [Python Types Intro](https://fastapi.tiangolo.com/python-types/)
