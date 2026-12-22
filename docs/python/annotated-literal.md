# `Annotated` and `Literal`

!!! abstract "Definition"
    - **`Annotated[T, extra]`** means **"type `T`, plus extra information for tools"**. FastAPI reads it to know where a value comes from and which limits apply.
    - **`Literal["a", "b"]`** means **"exactly one of these values"**. Pydantic and FastAPI reject anything else.

Two special forms from the `typing` module that FastAPI and Pydantic use heavily.

---

## `Annotated`

??? quote "Official wording"
    "Special typing form to add context-specific metadata to an annotation. Add metadata `x` to a given
    type `T` by using the annotation `Annotated[T, x]`. … If a library or tool encounters an annotation
    `Annotated[T, x]` and has no special logic for the metadata, it should ignore the metadata and simply treat the
    annotation as `T`." ([Python docs: typing.Annotated](https://docs.python.org/3/library/typing.html#typing.Annotated); [PEP 593](https://peps.python.org/pep-0593/), Python 3.9)

Read `Annotated[int, Path(gt=0)]` as **"an `int`, plus a note for whichever tool cares: comes from the path and must be > 0."**

- **Type checkers and Python** see only `int`.
- **FastAPI** reads the metadata (`Path(...)`, `Query(...)`, `Header(...)`, `Depends(...)`) and acts on it.
- **Pydantic** reads metadata such as `Field(...)` or `annotated_types.Gt(0)`.

```mermaid
flowchart LR
  A["Annotated[int, Path(gt=0)]"] --> T["int<br/>the type"]
  A --> M["Path(gt=0)<br/>the note"]
  T --> C[Type checkers, editor, Python]
  M --> F[FastAPI: read it from the path,<br/>reject 0 or less]
```

You can see the notes yourself. `Annotated` does nothing with them; it just keeps them for whoever asks:

```python
from typing import Annotated, get_type_hints

class Max:
    def __init__(self, n): self.n = n

def set_volume(level: Annotated[int, Max(10)]): ...

hint = get_type_hints(set_volume, include_extras=True)["level"]
hint.__metadata__[0].n      # 10
```

A few more lines turn that note into a real check, which is a tiny version of what FastAPI does:

```python
def checked_call(func, **kwargs):
    for name, hint in get_type_hints(func, include_extras=True).items():
        for note in getattr(hint, "__metadata__", ()):
            if isinstance(note, Max) and kwargs[name] > note.n:
                raise ValueError(f"{name} must be at most {note.n}")
    return func(**kwargs)

checked_call(set_volume, level=11)   # ValueError: level must be at most 10
```

| Extra information | Read by | Effect |
|-------------------|---------|--------|
| `Path()`, `Query()`, `Header()`, `Cookie()`, `Body()`, `Form()`, `File()` | FastAPI | where the value comes from, and its limits |
| `Depends(f)` | FastAPI | call `f` and pass in its result |
| `Field(gt=0)` | Pydantic | limits and documentation |
| `AfterValidator(f)`, `BeforeValidator(f)` | Pydantic | run your own check |
| `PlainSerializer(f)` | Pydantic | how to write the value out |
| plain text or your own class | nobody, unless you write the code | none |

### Why FastAPI recommends it

FastAPI added `Annotated` support in **0.95.0** and now recommends it over the older "default-value" style:

```python
# Old style: the default value is abused to carry metadata
def f(limit: int = Query(default=10, le=50)): ...

# Annotated style: the type says what it is, the default is a real default
def f(limit: Annotated[int, Query(le=50)] = 10): ...
```

Advantages: the function is still a normal Python function (callable outside FastAPI with a real default), and the
metadata can be **reused as a type alias**.

### `Annotated` as a reusable alias

```python
from typing import Annotated
from fastapi import Depends, Path

ConcertId = Annotated[int, Path(gt=0, description="Concert ID")]
StoreDep  = Annotated[dict[int, dict], Depends(get_store)]

@app.get("/concerts/{concert_id}")
def get_concert(concert_id: ConcertId, store: StoreDep): ...
```

The alias pattern is how [dependency injection](../fastapi/dependency-injection.md) is usually written in FastAPI.

---

## `Literal`

??? quote "Official wording"
    "Special typing form to define 'literal types'. `Literal` can be used to indicate to type checkers
    that the annotated object has a value equivalent to one of the provided literals." ([Python docs: typing.Literal](https://docs.python.org/3/library/typing.html#typing.Literal); [PEP 586](https://peps.python.org/pep-0586/), Python 3.8)

```python
from typing import Literal

TicketKind = Literal["standing", "seated", "vip"]

def set_kind(kind: TicketKind) -> None: ...
set_kind("vip")          # ok
set_kind("balcony")      # type checker error (plain Python still runs it)
```

With **Pydantic or FastAPI**, `Literal` becomes a **runtime check**: any other value is rejected with a validation
error (422 in FastAPI). It is the simplest way to restrict a field to a fixed set of values.

Why not just use `str`? Because text accepts every typo, and you find out much later:

```python
def needs_seat_number(kind: str) -> bool:
    return kind == "seated"

needs_seat_number("Seated")      # False: a silent bug
needs_seat_number("seatde")      # False: a silent bug
```

With `Literal["low", "medium", "high"]`, both calls are flagged in the editor, and a FastAPI endpoint rejects them with a clear message.

**What may go inside `Literal`:** strings, bytes, integers, booleans, enum members and `None`. Not allowed: floats, variables, or expressions such as `1 + 2`.

### Making sure every case is handled

`Literal` also lets a checker prove that you covered every option:

```python
from typing import Literal, assert_never

SaleStatus = Literal["draft", "on_sale", "sold_out"]

def button_text(status: SaleStatus) -> str:
    match status:
        case "draft":    return "Coming soon"
        case "on_sale":  return "Buy tickets"
        case "sold_out": return "Join the waiting list"
        case _:          assert_never(status)
```

Add `"cancelled"` to `Status` later, and the type checker points at this function until you handle it.

### `Literal` vs `Enum`

| | `Literal["standing", "seated", "vip"]` | `class TicketKind(str, Enum): ...` |
|-|------------------------------------|----------------------------------|
| Definition | inline, one line | a class |
| Value in code | a plain `str` | an enum member (`TicketKind.VIP`) |
| Reuse / iterate values | via alias / `typing.get_args` | `list(TicketKind)` |
| OpenAPI | `enum` in the schema | `enum` in the schema |

Both validate the same way. Use `Enum` when the values are used in many places in the code.

```mermaid
flowchart TD
  A{Is the set of values<br/>known in advance?} -- no --> S["str, with a pattern<br/>or length limit"]
  A -- yes --> B{Does it change<br/>while the app runs?}
  B -- yes --> D["str, checked against<br/>the database"]
  B -- no --> C{Used in many places,<br/>or needs methods?}
  C -- yes --> E[Enum]
  C -- no --> L[Literal]
```

## Check yourself

??? question "What does plain Python do with `Annotated[int, Path(gt=0)]` if you call the function yourself with 5?"
    Nothing: the function runs with 5. The rule is enforced only when FastAPI handles a real request.

??? question "Your product categories live in a database table. Literal, Enum or str?"
    `str`, checked against the table. `Literal` and `Enum` are fixed in the code, so adding a category would need a new release.

## Related
[Type hints](type-hints.md) · [Path parameters](../fastapi/path-parameters.md) · [Query parameters](../fastapi/query-parameters.md) · [Pydantic](../fastapi/pydantic.md) · [Dependency injection](../fastapi/dependency-injection.md)

## Sources
- Python docs, [`typing.Annotated`, `typing.Literal`](https://docs.python.org/3/library/typing.html)
- [PEP 593: Flexible function and variable annotations](https://peps.python.org/pep-0593/) · [PEP 586: Literal Types](https://peps.python.org/pep-0586/)
- FastAPI, [Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/) (Annotated)
