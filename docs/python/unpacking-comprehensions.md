# Unpacking, Comprehensions, Slicing & Dict Operations

!!! abstract "Definition"
    - **Unpacking** spreads a container into separate values: `*` for sequences, `**` for dictionaries.
    - **A comprehension** builds a list, dict or set from a loop in one expression: `[f(x) for x in xs if ok(x)]`.
    - **Slicing** takes part of a sequence: `items[start:stop:step]`, with `stop` left out.

The plain-Python tools that appear in almost every API handler. Drill them until
they're automatic.

## 1. Dictionary unpacking `**`

`**mapping` inside a dict display spreads its key/value pairs into the new dict
([PEP 448](https://peps.python.org/pep-0448/), Python 3.5). Later keys win.

```python
concert = {"artist": "Blue Lanterns", "venue": "Harbour Hall", "price": 3500}
record = {"id": 42, "status": "draft", **concert}
# {'id': 42, 'status': 'draft', 'artist': 'Blue Lanterns', 'venue': 'Harbour Hall', 'price': 3500}

{**{"a": 1}, **{"a": 2}}     # {'a': 2}  ← right-most wins
merged = d1 | d2             # Python 3.9+: same result for two dicts
```

In function calls, `**` passes a dict as **keyword arguments**: `f(**{"x": 1})` ≡ `f(x=1)`, and `*seq` passes positional
arguments. In a definition, `def f(*args, **kwargs)` *collects* them.

Used in: [CRUD](../design/crud-partial-updates.md) (`{"id": new_id, **concert.model_dump()}`).

```mermaid
flowchart LR
  A["id: 42<br/>status: draft"] --> R
  B["concert:<br/>artist, venue, price"] -- "** spreads its pairs" --> R["one new dict<br/>with five keys"]
```

**Order decides who wins, and that can be a security issue.** Suppose a client adds a `price` to its request:

```python
body = {"seat": "F12", "price": 1}

{"price": 3500, **body}      # {'price': 1, ...}     ✘ the client just bought a 35-euro ticket for one cent
{**body, "price": 3500}      # {'price': 3500, ...}  ✔ your value comes last and wins
```

**Copies are shallow.** The new dict is separate, but nested objects are shared:

```python
original = {"tags": ["urgent"]}
copy = {**original}
copy["tags"].append("night")
original["tags"]          # ['urgent', 'night']  ← changed too
```

Use `copy.deepcopy(original)` when nested data must be independent.

**Unpacking sequences** follows the same idea: `first, *rest = [1, 2, 3]` gives `first = 1` and `rest = [2, 3]`.

| Syntax | Where | Result |
|--------|-------|--------|
| `f(*items)` | call | items become positional arguments |
| `f(**options)` | call | keys become keyword arguments |
| `def f(*args, **kwargs)` | definition | collect whatever is left over |
| `def f(a, *, b)` | definition | `b` must be passed by name |
| `def f(a, /, b)` | definition | `a` must be passed by position |
| `[*a, *b]`, `{*a, *b}` | list, set | join them |
| `{**a, **b}`, `a \| b` | dict | merge; the right side wins |
| `x, y = point` | assignment | one name for each item |
| `first, *rest = items` | assignment | the remainder goes into a list |

## 2. Comprehensions

> "List comprehensions provide a concise way to create lists." ([Python tutorial §5.1.3](https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions))

```python
[expression  for item in iterable  if condition]
```

```python
on_sale  = [c for c in concerts.values() if c["status"] == "on_sale"]
artists  = [c["artist"] for c in concerts.values()]
by_id    = {c["id"]: c for c in rows}                        # dict comprehension (PEP 274)
venues   = {c["venue"] for c in rows}                        # set comprehension
seats    = sum(c["seats_left"] for c in rows)                # generator expression
```

To read one: start from `for`, then the `if`, then the expression on the left.

A comprehension is a loop, rearranged:

```python
# The loop
bargains = []
for c in rows:
    if c["price"] < 2000:
        bargains.append(c["artist"])

# The same thing
bargains = [c["artist"] for c in rows if c["price"] < 2000]
```

```mermaid
flowchart LR
  A["for c in rows<br/>take each concert"] --> B{"if price < 2000<br/>keep it?"}
  B -- yes --> C["c['artist']<br/>transform it"] --> D[(new list)]
  B -- no --> X[skip]
```

**Two different `if`s.** A filter goes at the end. A choice between values goes at the front and needs an `else`:

```python
[n for n in nums if n > 0]              # filter: fewer items
[n if n > 0 else 0 for n in nums]       # choose: same number of items
```

**List or generator?** Square brackets build the whole list in memory. Round brackets make a generator, which produces one item at a time. For a
sum or an `any(...)` over a million rows, use the generator. For something you'll loop over twice, use the list, because a generator is empty after one pass.

If a comprehension needs two `for`s *and* an `if`, write a normal loop. It'll be easier to read.

## 3. Slicing

`seq[start:stop:step]`: `start` is included, `stop` is **excluded**, and indexes past the end are clamped (no error).

```python
items = [10, 11, 12, 13, 14, 15, 16]
items[:3]      # [10, 11, 12]     first 3
items[2:5]     # [12, 13, 14]
items[5:100]   # [15, 16]         no IndexError
items[-2:]     # [15, 16]         last 2
```

| Slice | Gives |
|-------|-------|
| `items[2:]` / `items[:2]` | from the third on / the first two |
| `items[-1]` | the last item (an index, not a slice) |
| `items[:-1]` | everything except the last |
| `items[::2]` | every second item |
| `items[::-1]` | reversed copy |
| `items[:]` | a shallow copy |

**Pagination** is slicing: `items[offset : offset + limit]`. `limit` is a *count*, not an end index.
See [Pagination](../design/pagination.md).

Think of the indexes as marking the gaps **between** items:

```text
   items:    10    11    12    13    14    15    16
index:    0     1     2     3     4     5     6     7
         -7    -6    -5    -4    -3    -2    -1

items[2:5]  →  from gap 2 to gap 5  →  [12, 13, 14]
```

This is why `stop` is excluded, why `items[2:5]` has 5 − 2 = 3 items, and why `items[:3] + items[3:]` rebuilds the list exactly.

## 4. Dictionary operations used in APIs

| Operation | Behaviour | Typical use |
|-----------|-----------|-------------|
| `d[k]` | raises `KeyError` if missing | when absence is a bug |
| `d.get(k)` / `d.get(k, default)` | returns `None` / the default if missing | look up, then `if x is None: raise HTTPException(404)` |
| `k in d` | membership test on **keys** | existence check before update/delete |
| `d.values()` / `d.keys()` / `d.items()` | live *views* | `list(d.values())` to get a sliceable list |
| `d.update(other)` | overwrite/add keys from `other` | apply a PATCH |
| `del d[k]` / `d.pop(k, None)` | remove a key | DELETE |

```mermaid
flowchart TD
  A{Could the key<br/>be missing?} -- "no, that would be a bug" --> B["d[k]<br/>fails loudly"]
  A -- "yes, that's normal" --> C{What do you need?}
  C -- "a fallback value" --> D["d.get(k, default)"]
  C -- "to know if it's there" --> E["k in d"]
  C -- "to create it if missing" --> F["d.setdefault(k, [])<br/>or defaultdict(list)"]
```

**A trap with `.get()`:** it can't tell "missing" from "stored as `None`", and `if not d.get(k)` also treats `0` and `""` as missing. Use `is None` or `k in d` when that matters.

**Grouping** comes up constantly:

```python
from collections import defaultdict, Counter

by_venue = defaultdict(list)
for c in rows:
    by_venue[c["venue"]].append(c)

Counter(c["genre"] for c in rows)      # Counter({'jazz': 2, 'rock': 1})
```

## 5. String methods

| Method | Result |
|--------|--------|
| `s.strip()` / `s.removeprefix("M-")` | trims whitespace / removes that start |
| `s.lower()`, `s.upper()`, `s.title()` | changes case |
| `s.casefold()` | best for comparing without regard to case |
| `s.split(",")` / `",".join(parts)` | text → list / list → text |
| `s.splitlines()` | one item per line |
| `s.partition("=")` | `(before, "=", after)`: splits once, never fails |
| `s.replace("a", "b")` | replaces every match |
| `s.startswith("M-")`, `s.endswith(".csv")` | `True` or `False` |
| `s.find("x")` / `s.index("x")` | position; when missing, `-1` / `ValueError` |
| `s.isdigit()` | digits only? |
| `f"Order {id:05d} costs {price:.2f}"` | formatted text: `Order 00042 costs 19.99` |

Strings can't be changed. Every method returns a **new** string.

## 6. `global`

Assigning to a module-level variable inside a function needs `global name`. Otherwise Python creates a new local
variable. (A mutable global counter is fine for a demo, but it isn't safe with multiple workers. Real APIs let the database generate IDs.)

## Put it together

One realistic function that uses most of this page:

```python
def search(concerts: dict[int, dict], q: str = "", offset: int = 0, limit: int = 10) -> dict:
    matches = [
        {**c, "title": f"{c['artist']} at {c['venue']}"}       # copy and add a field
        for c in concerts.values()
        if c["seats_left"] > 0 and q.casefold() in c["artist"].casefold()
    ]
    matches.sort(key=lambda c: c["starts_at"])                 # soonest first
    return {"total": len(matches), "items": matches[offset : offset + limit]}
```

`total` is counted **before** slicing. Count afterwards and every page claims there are at most `limit` results.

## Check yourself

??? question "What's in `x` after `x = {'a': 1, **{'a': 2, 'b': 3}, 'b': 4}`?"
    `{'a': 2, 'b': 4}`. Reading left to right, the last value for each key wins.

??? question "What does `[1, 2, 3][5:10]` return?"
    `[]`. Slices never raise IndexError, which is why asking for a page past the end returns an empty list. `[1, 2, 3][5]` does raise.

## Related
[Pagination](../design/pagination.md) · [CRUD & partial updates](../design/crud-partial-updates.md) · [Query parameters](../fastapi/query-parameters.md) · [Decorators](decorators.md)

## Sources
- Python tutorial, [Data Structures](https://docs.python.org/3/tutorial/datastructures.html) (comprehensions, dicts)
- Python reference, [Expressions](https://docs.python.org/3/reference/expressions.html) (dict displays, `**`)
- [PEP 448: Additional Unpacking Generalizations](https://peps.python.org/pep-0448/) · [PEP 202](https://peps.python.org/pep-0202/) · [PEP 274](https://peps.python.org/pep-0274/)
