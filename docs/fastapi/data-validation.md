# Data Validation (Input Validation)

!!! abstract "Definition"
    **Data validation** is **checking that input has the right type, format and values before using it**, and rejecting it if not.

    - In FastAPI: **parse → convert → check**. Any failure gives `422` with a list of the problems.
    - **Your function runs only if everything is valid.**
    - Rules that depend on stored data (does it exist? is it taken?) are *your* job, and usually give `404` or `409`.

??? quote "Official wording"
    "Input validation checks whether data meets an application's requirements before the application
    uses it. It reduces the risk of malformed data, invalid business operations, and excessive resource consumption."
    "Validate both **syntax** (the expected type and format) and **semantics** (whether the value makes sense for the
    operation)." ([OWASP Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html))

    OWASP also warns: "Converting text to an integer only establishes a type: it does not establish an acceptable
    quantity." Hence the range checks such as `gt=0` and `le=50` used throughout these notes.

Pydantic uses a slightly broader meaning, and says so:

> "We use the term 'validation' to refer to the process of instantiating a model (or other type) that adheres to
> specified types and constraints." … "Untrusted data can be passed to a model and, after parsing and validation,
> Pydantic guarantees that the fields of the resultant model instance will conform to the field types defined on the
> model." ([Pydantic: Models](https://pydantic.dev/docs/validation/latest/concepts/models/))

So in FastAPI/Pydantic, validation means **parse + convert + check**. `"42"` becomes `42`, and `"abc"` is rejected.

```mermaid
flowchart LR
  O["Outside world<br/>anything is possible"] --> G{{"The boundary:<br/>parse, convert, check"}}
  G -- rejected --> E["422 with reasons"]
  G -- accepted --> I["Inside your app<br/>types and rules are guaranteed"]
  I --> S[Services] --> DB[(Database)]
```

One strict gate means the code behind it stays simple. Without the gate, every function has to wonder whether `quantity` might be text, negative or missing.

## Why validate at the boundary?

1. **Correctness:** the handler only ever sees valid data, so it needs no defensive checks.
2. **Consistency:** stored data always has the same shape (no `price: "35 euros"` mixed with `price: 3500`).
3. **Security:** many injection and abuse bugs start with unchecked input. OWASP: "Define what the application accepts and reject values outside those rules", so use allow-lists (`Literal`, enums, regexes), not deny-lists. It also says to "bind only intended input fields to application objects", which is why `extra="forbid"` and a separate update model are good habits.
4. **Fail fast:** reject bad requests cheaply, before touching the database.
5. **Self-documenting:** the same rules show up in [`/docs`](openapi-swagger.md).

### Three layers of "valid"

A request can pass one layer and fail the next, and each has its own natural home:

| Layer | Question | Example failure | Where it's checked | Status |
|-------|----------|-----------------|--------------------|--------|
| **Syntax** | right type and format? | `quantity: "lots"` | Pydantic types | 422 |
| **Rules within the request** | do the values make sense together? | `end_date` before `start_date` | Pydantic validators | 422 |
| **Rules against stored data** | does it fit the current state? | the concert doesn't exist; the seat is taken | your service code + database constraints | 404 or 409 |

Pydantic can't do the third layer: it sees only the request, not your database. Even if your code checks first, **keep the database constraint too**. Two
requests can both pass a "does this email exist?" check at the same instant, and only a `UNIQUE` constraint stops the second insert.

### Kinds of check

| Check | Question | In Pydantic |
|-------|----------|-------------|
| **Presence** | is it there? | no default value |
| **Type** | is it a number? | `int` |
| **Format** | does it look like an email? | `EmailStr`, `pattern=` |
| **Range** | is it between 1 and 50? | `ge=1, le=50` |
| **Length** | is it short enough? | `max_length=200` |
| **Allowed values** | is it one of these? | `Literal[…]`, `Enum` |
| **Unknown fields** | is there anything extra? | `extra="forbid"` |
| **Cross-field** | is the end after the start? | `@model_validator` |
| **Uniqueness** | is the email already used? | database constraint → 409 |
| **Reference** | does this concert exist? | database lookup → 404 or 422 |

## Where FastAPI validates what

| Input | Declared with | Page |
|-------|---------------|------|
| path segment | `Annotated[int, Path(gt=0)]` | [Path parameters](path-parameters.md) |
| query string | `Annotated[int, Query(le=50)] = 10` | [Query parameters](query-parameters.md) |
| headers | `Annotated[str, Header()]` | [Header parameters](header-parameters.md) |
| JSON body | a Pydantic `BaseModel` with `Field(...)`, `Literal`, validators | [Pydantic](pydantic.md) · [Request body](request-body.md) |
| **output** | `response_model` / return type | [Response model](response-model.md) |

## The request lifecycle

```
request → routing → parse & validate path/query/header/body → resolve dependencies → YOUR FUNCTION → validate/filter output → JSON response
                       │ any failure                               │ HTTPException
                       ▼                                           ▼
                  422 + error list                            your status code
```

Your function runs **only if all input validation passed**.

!!! note "Simplified order"
    The diagram shows the usual flow. In practice, FastAPI resolves dependencies and validates their parameters together, so a dependency such as a login check can run, and raise its own 401, before you ever see a 422 about the body.

## The 422 error format

FastAPI raises `RequestValidationError` and by default returns **422** ([Status codes](../web/status-codes.md)) with
one entry per problem:

```json
{
  "detail": [
    {"type": "greater_than", "loc": ["path", "concert_id"],
     "msg": "Input should be greater than 0", "input": "0", "ctx": {"gt": 0}},
    {"type": "literal_error", "loc": ["body", "genre"],
     "msg": "Input should be 'rock', 'jazz' or 'classical'", "input": "polka"}
  ]
}
```

| Key | Meaning |
|-----|---------|
| `type` | machine-readable error code (`missing`, `int_parsing`, `string_too_short`, `literal_error`, …) |
| `loc` | where: `["path", …]`, `["query", …]`, `["header", …]`, `["cookie", …]` or `["body", …]`, then the field name |
| `msg` | human-readable message |
| `input` | the offending value |

You can customise the format with a [custom exception handler](error-handling.md#customising-validation-errors).

### Error `type` values you'll see

| Group | `type` |
|-------|--------|
| missing or extra | `missing`, `extra_forbidden` |
| text that can't be converted | `int_parsing`, `float_parsing`, `bool_parsing`, `uuid_parsing`, `date_from_datetime_parsing`, `url_parsing` |
| the wrong type entirely | `int_type`, `string_type`, `list_type`, `dict_type`, `model_attributes_type` |
| a decimal given for an integer | `int_from_float` |
| numbers out of range | `greater_than`, `greater_than_equal`, `less_than`, `less_than_equal`, `multiple_of` |
| text length and pattern | `string_too_short`, `string_too_long`, `string_pattern_mismatch` |
| list length | `too_short`, `too_long` |
| not an allowed value | `literal_error`, `enum` |
| dates | `date_past`, `date_future`, `timezone_aware` |
| raised by your validator | `value_error` |
| the body isn't JSON | `json_invalid` |

Client code should react to `type` and `loc`, not to `msg`, because the wording may change.

## Constraint cheat sheet

| Type | Constraints |
|------|-------------|
| numbers | `gt`, `ge`, `lt`, `le`, `multiple_of` |
| strings | `min_length`, `max_length`, `pattern` |
| lists | `min_length`, `max_length` |
| fixed set of values | `Literal[...]`, `Enum` |
| formats | `EmailStr`, `HttpUrl`, `UUID`, `datetime`, … (Pydantic types) |
| anything else | [custom validators](pydantic.md#6-custom-validators) |

### Worked example: a booking

This model covers all of the first two layers:

```python
from datetime import date
from typing import Literal, Self
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    guest_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    room_type: Literal["single", "double", "suite"]
    guests: int = Field(ge=1, le=6)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def check_dates_and_capacity(self) -> Self:
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        if self.room_type == "single" and self.guests > 1:
            raise ValueError("a single room takes one guest")
        return self
```

| Input | Result |
|-------|--------|
| `"guest_name": "   "` | rejected: empty after trimming |
| `"start_date": "31/01/2026"` | rejected: not an ISO date |
| `"end_date"` before `"start_date"` | rejected by the validator, with your message |
| `"discount": 100` | rejected: unknown field |

A `model_validator(mode="after")` runs only if every field was valid, so the client sees field errors first and cross-field errors on the next try.

## Lax vs strict

By default Pydantic is **lax**: it coerces sensible inputs (`"5"` → `5` for an `int` field). That's what URL parameters
need, since they always arrive as strings. **Strict mode** (`Field(strict=True)` or `model_config = ConfigDict(strict=True)`)
rejects anything that isn't already the exact type.

| Input for an `int` field | Lax (default) | Strict |
|--------------------------|:-------------:|:------:|
| `5` | 5 | 5 |
| `"5"` | 5 | error |
| `5.0` | 5 | error |
| `5.5` | error | error |
| `"five"` | error | error |

## Common mistakes

- **Validating only in the frontend.** Anyone can call your API directly. Browser checks are for convenience; server checks are for safety.
- **Over-strict patterns for human data.** Names contain apostrophes, spaces and accents. Limit the length and allow the rest.
- **Trying to clean dangerous input** by deleting `<script>` or quotes. Accept or reject on input, use SQL parameters for queries, and escape when displaying.
- **Returning secrets in errors.** The `input` key repeats what was sent, so a failed password check can echo the password into logs. Remove it in a [custom handler](error-handling.md#customising-validation-errors).

## Check yourself

??? question "A request books room 12 for dates that are already taken. Is that a 422?"
    No. The request itself is well-formed; it conflicts with stored data. 409 is the best fit, and a database constraint should back it up.

??? question "Why is `age: int` not enough?"
    It accepts −5 and 40000. A type says what kind of value it is; constraints say which values make sense.

## Related
[Pydantic](pydantic.md) · [Status codes](../web/status-codes.md) · [Error handling](error-handling.md) · [Response model](response-model.md)

## Sources
- OWASP, [Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)
- Pydantic, [Models](https://pydantic.dev/docs/validation/latest/concepts/models/) · [Fields (constraints)](https://pydantic.dev/docs/validation/latest/concepts/fields/)
- FastAPI, [Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)
