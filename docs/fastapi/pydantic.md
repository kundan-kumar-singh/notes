# Pydantic

!!! abstract "Definition"
    **Pydantic** is a **Python library that validates and converts data using type hints**. You describe the shape as a class, and it gives you a correct object or a list of errors.

    - **Model:** a class based on `BaseModel`. **Field:** one typed attribute. **Validator:** your own extra rule.
    - **In:** `Model.model_validate(data)`. **Out:** `model.model_dump()`.

??? quote "Official wording"
    "Pydantic is the most widely used data validation library for Python." ([Pydantic docs](https://pydantic.dev/docs/validation/latest/))

    "One of the primary ways of defining schema in Pydantic is via models. Models are simply classes which inherit from
    `BaseModel` and define fields as annotated attributes. You can think of models as similar to structs in languages
    like C, or as the requirements of a single endpoint in an API." ([Pydantic: Models](https://pydantic.dev/docs/validation/latest/concepts/models/))

Pydantic v2 (2023) has a validation core written in Rust (`pydantic-core`). FastAPI uses it for every
[request body](request-body.md), [response model](response-model.md) and parameter conversion. It's also the standard
way to define [LLM structured outputs](../design/llm-structured-output.md).

!!! tip "In plain words"
    A Pydantic model is a form with rules. Hand it messy data and you get back either a clean, fully typed object or a precise list of what's wrong. You never get something half-valid.

```mermaid
flowchart TD
  R["Raw input<br/>dict or JSON"] --> B["before validators<br/>tidy raw values"]
  B --> T["type conversion<br/>and constraints"]
  T --> A["after validators<br/>your field rules"]
  A --> M["model validators<br/>rules across fields"]
  M --> O["Model object"]
  B -. any failure .-> E["ValidationError<br/>listing the problems"]
  T -.-> E
  A -.-> E
  M -.-> E
```

## 1. `BaseModel`

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

class ConcertCreate(BaseModel):
    artist: str = Field(min_length=2, max_length=100)           # required (no default)
    starts_at: datetime                                         # required; ISO text is converted
    price: int = Field(ge=0)                                    # required; in cents, so 3500 = 35.00
    genre: Literal["rock", "jazz", "classical"] = "rock"        # optional, default "rock"
```

Inheriting from `BaseModel` gives the class parsing, validation, serialization and JSON Schema generation. A field
**without a default is required**.

Reading an error is a skill worth practising. This input has two problems:

```python
from pydantic import ValidationError

try:
    ConcertCreate(artist="Blue Lanterns", starts_at="tomorrow evening", price=-5)
except ValidationError as e:
    for err in e.errors():
        print(err["loc"], err["type"], "→", err["msg"])

# ('starts_at',) datetime_from_date_parsing → Input should be a valid datetime or date, invalid character in year
# ('price',) greater_than_equal → Input should be greater than or equal to 0
```

## 2. `Field()`: constraints, defaults, docs

> "The `Field()` function … behaves the same way as the standard library `field()` function for dataclasses – by
> assigning to the annotated attribute." ([Pydantic: Fields](https://pydantic.dev/docs/validation/latest/concepts/fields/))

| Group | Arguments |
|-------|-----------|
| default | `default=…`, `default_factory=list` (for mutable defaults) |
| numeric | `gt`, `ge`, `lt`, `le`, `multiple_of` |
| string / collection | `min_length`, `max_length`, `pattern` |
| docs | `title`, `description`, `examples` |
| naming | `alias="startsAt"` (accept camelCase JSON) |
| behaviour | `frozen=True`, `exclude=True`, `strict=True` |

`Field` works on **model attributes**. `Path`, `Query` and `Header` are FastAPI's equivalents for **request parameters**.

**Aliases** let JSON use `seatCount` while your Python stays `seat_count`:

```python
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

class Venue(CamelModel):
    seat_count: int
    opened_on: str | None = None

v = Venue.model_validate({"seatCount": 1200})   # reads camelCase
v.seat_count                                    # 1200
v.model_dump(by_alias=True)                     # {'seatCount': 1200, 'openedOn': None}
```

## 3. Restricting values: `Literal` and `Enum`

`genre: Literal["rock", "jazz", "classical"]` accepts exactly those strings ([Annotated & Literal](../python/annotated-literal.md#literal)).

### Ready-made types

| Type | Accepts |
|------|---------|
| `PositiveInt`, `NonNegativeInt`, `NegativeInt` | integers with that sign |
| `Decimal` | exact numbers, for money |
| `date`, `datetime`, `time`, `timedelta` | ISO 8601 text or Python objects |
| `AwareDatetime`, `PastDate`, `FutureDate` | must have a time zone / be in the past / be in the future |
| `UUID` | UUID text |
| `EmailStr` | email addresses (needs `pydantic[email]`) |
| `HttpUrl`, `AnyUrl`, `PostgresDsn` | URLs of that kind |
| `IPvAnyAddress` | IPv4 or IPv6 addresses |
| `SecretStr` | text that prints as `**********` |
| `FilePath`, `DirectoryPath` | a path that exists |
| `Json` | text containing JSON, parsed for you |
| `list[X]`, `dict[K, V]`, `set[X]`, `X \| None` | containers, with every item checked |

## 4. Creating and validating instances

```python
data = {"artist": "Blue Lanterns", "starts_at": "2027-09-12T19:30", "price": 3500}

ConcertCreate(**data)                                # from keyword arguments
ConcertCreate.model_validate(data)                   # from a dict
ConcertCreate.model_validate_json('{"artist": "Blue Lanterns", "starts_at": "2027-09-12T19:30", "price": 3500}')  # from JSON text
```

Invalid data raises `pydantic.ValidationError`, which lists every error. FastAPI turns it into a [422 response](data-validation.md#the-422-error-format).

**Validation happens when the object is created, not afterwards.** Assigning to a field later isn't checked unless you ask for it:

```python
concert = ConcertCreate(artist="Blue Lanterns", starts_at="2027-09-12T19:30", price=3500)
concert.price = -100             # no error! Would you pay people to come?

class Checked(ConcertCreate):
    model_config = ConfigDict(validate_assignment=True)     # now assignments are checked too
```

`model_copy(update={...})` doesn't validate either, so pass it only values you've already checked.

## 5. Serializing: `model_dump`

| Method | Returns |
|--------|---------|
| `m.model_dump()` | `dict` |
| `m.model_dump_json()` | JSON `str` |
| `m.model_dump(exclude_unset=True)` | only fields **explicitly set** at creation |
| `m.model_dump(exclude_none=True)` | drop fields whose value is `None` |
| `m.model_dump(exclude_defaults=True)` | drop fields equal to their default |
| `m.model_dump(include={...}, exclude={...})` | pick fields |
| `m.model_copy(update={...})` | a copy with some fields changed |

### `exclude_unset`, precisely

> "Pydantic keeps track of fields that were *explicitly* set during instantiation (using the `model_fields_set`
> property). Using `exclude_unset`, any field that was not explicitly provided will be excluded." ([Pydantic: Serialization](https://pydantic.dev/docs/validation/latest/concepts/serialization/))

```python
class ConcertUpdate(BaseModel):
    starts_at: datetime | None = None
    price: int | None = Field(default=None, ge=0)
    genre: Literal["rock", "jazz", "classical"] | None = None

patch = ConcertUpdate.model_validate({"price": 4000})
patch.model_dump()                    # {'starts_at': None, 'price': 4000, 'genre': None}
patch.model_dump(exclude_unset=True)  # {'price': 4000}
patch.model_fields_set                # {'price'}
```

This is what makes HTTP **PATCH** work: apply only what the client sent, so stored values aren't overwritten with defaults.
See [CRUD & partial updates](../design/crud-partial-updates.md).

Edge case: a client that explicitly sends `{"price": null}` *has* set `price`, so it is included.

**Computed fields** add values to the output that aren't stored:

```python
from pydantic import BaseModel, computed_field

class Line(BaseModel):
    quantity: int
    unit_price_cents: int

    @computed_field
    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents

Line(quantity=3, unit_price_cents=250).model_dump()
# {'quantity': 3, 'unit_price_cents': 250, 'total_cents': 750}
```

## 6. Custom validators

For rules that `Field` constraints can't express, use the validator decorators ([Pydantic: Validators](https://pydantic.dev/docs/validation/latest/concepts/validators/)):

```python
from datetime import datetime
from pydantic import BaseModel, field_validator, model_validator

class ConcertCreate(BaseModel):
    artist: str
    currency: str = "EUR"
    doors_at: datetime
    starts_at: datetime

    @field_validator("currency")              # one field ("after" mode by default)
    @classmethod
    def normalise_currency(cls, v: str) -> str:
        v = v.strip().upper()
        if len(v) != 3 or not v.isalpha():
            raise ValueError("currency must be a 3-letter code such as EUR")
        return v                              # the returned value is what gets stored

    @model_validator(mode="after")            # rules that span several fields
    def doors_open_first(self):
        if self.doors_at >= self.starts_at:
            raise ValueError("doors must open before the concert starts")
        return self
```

Validator modes: **before** (raw input, before type coercion), **after** (typed value), **plain** (replaces the built-in
validation) and **wrap** (around it). Raise `ValueError` to signal failure.

### Reusing a rule in several models

Copying the same validator into five models means five places to fix. Attach the rule to a **type** instead:

```python
from typing import Annotated
from pydantic import AfterValidator, BaseModel

def normalise(v: str) -> str:
    v = v.strip().upper()
    if len(v) != 3 or not v.isalpha():
        raise ValueError("must be a 3-letter code such as EUR")
    return v

Currency = Annotated[str, AfterValidator(normalise)]

class ConcertCreate(BaseModel):
    currency: Currency

class RefundCreate(BaseModel):
    amount: int
    currency: Currency
```

!!! warning "Don't do slow or outside work in a validator"
    No database queries or web requests. Validators run on every request, they can't be async, and they make the model impossible to test alone. Check stored data in your service code.

## 7. JSON Schema

`ConcertCreate.model_json_schema()` returns a [JSON Schema](../web/json.md#json-schema) dict. FastAPI puts these into
[OpenAPI](openapi-swagger.md), and LLM APIs accept them for [structured output](../design/llm-structured-output.md).

## 8. Model design: one model per role

| Model | Purpose |
|-------|---------|
| `XCreate` | POST body: required fields only |
| `XUpdate` | PATCH body: every field optional |
| `XOut` / `XPublic` | response: only public fields |
| `XInDB` | internal: everything, including secrets |

Shared fields can live in a base class (`class ConcertBase(BaseModel)`) that the others inherit from.

```mermaid
classDiagram
  class ConcertBase {
    artist
    starts_at
    price
    genre
  }
  class ConcertCreate {
    nothing extra
  }
  class ConcertOut {
    id
    status
    seats_left
  }
  class ConcertUpdate {
    every field optional
  }
  ConcertBase <|-- ConcertCreate
  ConcertBase <|-- ConcertOut
```

`ConcertUpdate` stands apart because its fields have different types (`int | None`). Inheriting would mean overriding every one.

## 9. Configuration

```python
from pydantic import BaseModel, ConfigDict

class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")   # no coercion; unknown keys → error
```

`extra="forbid"` rejects unexpected fields. The default `"ignore"` silently drops them.

| Setting | What it does | Typical use |
|---------|--------------|-------------|
| `extra="forbid"` | unknown fields are errors | request bodies |
| `str_strip_whitespace=True` | trims text | anything typed by people |
| `from_attributes=True` | reads from object attributes, not only dicts | database (ORM) objects: `Out.model_validate(row)` |
| `frozen=True` | objects can't be changed | values used as dict keys or shared between threads |
| `validate_assignment=True` | checks later assignments | long-lived objects |

### Settings from environment variables

The companion package `pydantic-settings` applies the same idea to configuration, so a missing or malformed setting stops the app at startup rather than at 3 a.m.:

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    database_url: SecretStr            # printed as '**********'
    debug: bool = False                # DEBUG=true becomes True

settings = Settings()
```

See [Environment variables](../linux/environment-variables.md).

### Model, dataclass or dict?

| Use | When |
|-----|------|
| **Pydantic model** | data crosses a boundary: requests, files, settings, LLM output |
| **dataclass** | objects your own code creates and trusts; lighter and faster |
| **dict** | keys aren't known in advance |

## Check yourself

??? question "A PATCH body is `{\"price\": null}`. What does `model_dump(exclude_unset=True)` return?"
    `{'price': None}`. The client did set it, to null. If null isn't allowed for that field, reject it explicitly.

??? question "Why `default_factory=list` rather than building the default by hand?"
    It creates a new list for each object. Pydantic copies simple mutable defaults for you, but a factory makes the intent clear, and it's required for values such as the current time that must be calculated each time.

??? question "Your model has a field `x: int` and you receive `'7'`. Is `x` the text or the number?"
    The number 7. Pydantic converts sensible input by default. In strict mode it would be an error.

## Related
[Request body](request-body.md) · [Response model](response-model.md) · [Data validation](data-validation.md) · [CRUD & partial updates](../design/crud-partial-updates.md) · [LLM structured output](../design/llm-structured-output.md)

## Sources
- Pydantic, [Models](https://pydantic.dev/docs/validation/latest/concepts/models/) · [Fields](https://pydantic.dev/docs/validation/latest/concepts/fields/) · [Serialization](https://pydantic.dev/docs/validation/latest/concepts/serialization/) · [Validators](https://pydantic.dev/docs/validation/latest/concepts/validators/) · [JSON Schema](https://pydantic.dev/docs/validation/latest/concepts/json_schema/)
- FastAPI, [Body – Updates](https://fastapi.tiangolo.com/tutorial/body-updates/)
