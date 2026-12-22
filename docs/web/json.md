# JSON & Message Bodies

!!! abstract "Definition"
    **JSON** (JavaScript Object Notation) is a **text format for structured data**, built from objects, arrays, strings, numbers, booleans and `null`. It's the usual language of web APIs.

    - **Serialization:** object → text. **Deserialization:** text → object.
    - The **body** of an HTTP message is where the JSON travels, labelled `Content-Type: application/json`.

!!! tip "In plain words"
    Objects in memory can't travel over a network; only bytes can. JSON is an agreed way to write a structure down as text so that a Python program can send it and a JavaScript, Java or Go program can rebuild it.

```mermaid
flowchart TD
  A["Python dict<br/>in the client"] -- "serialize<br/>json.dumps" --> B["JSON text"]
  B -- "encode UTF-8" --> C["bytes on<br/>the network"]
  C -- decode --> D["JSON text"]
  D -- "deserialize<br/>json.loads" --> E["Python dict<br/>in the server"]
  E -- validate --> F["Typed object<br/>you can trust"]
```

The last step is separate, and people often forget it. Parsing proves the text *is JSON*. It doesn't prove it's *the JSON you expected*.

## Message body (content)

The body is the optional payload of an HTTP message, sent after the [headers](headers.md) (RFC 9110 §6.4).

> "A **request** body is data sent by the client to your API. A **response** body is the data your API sends to the
> client." ([FastAPI: Request Body](https://fastapi.tiangolo.com/tutorial/body/))

| Method | Request body? |
|--------|---------------|
| POST, PUT, PATCH | yes: this is how you send data |
| GET, DELETE | usually not. A GET body "has no generally defined semantics" (RFC 9110 §9.3.1), and many proxies drop it. |

## JSON

??? quote "Official wording"
    "JavaScript Object Notation (JSON) is a text format for the serialization of structured data …
    JSON can represent four primitive types (strings, numbers, booleans, and null) and two structured types (objects
    and arrays)." ([RFC 8259 §1](https://www.rfc-editor.org/rfc/rfc8259.html))

| JSON | Python (`json` module) |
|------|------------------------|
| object `{"a": 1}`: "an unordered collection of zero or more name/value pairs" | `dict` |
| array `[1, 2]`: "an ordered sequence of zero or more values" | `list` |
| string `"text"` (always double quotes) | `str` |
| number `1`, `2.5` | `int` / `float` |
| `true` / `false` | `True` / `False` |
| `null` | `None` |

Media type: **`application/json`** (sent in `Content-Type`). Text must be UTF-8 (RFC 8259 §8.1).

### What JSON can't represent

JSON has no type for dates, exact decimals, binary data or sets. You have to agree on a convention:

| You have | Send it as | Why |
|----------|-----------|-----|
| Date and time | text in ISO 8601 with a time zone: `"2026-01-31T09:30:00Z"` | sorts correctly and is unambiguous; `01/02/26` isn't |
| Money | text `"19.99"`, or whole cents `1999` | JSON numbers usually become floats, and `0.1 + 0.2` is `0.30000000000000004` |
| Very large IDs | text `"9007199254740993"` | JavaScript numbers lose precision above 2^53 |
| Images, files | a URL to the file (or base64 text if small) | base64 makes data about a third larger |
| Set, tuple | array | JSON only has arrays |

```python
import json
from datetime import datetime, timezone

json.dumps({"at": datetime.now(timezone.utc)})
# TypeError: Object of type datetime is not JSON serializable

json.dumps({"at": datetime.now(timezone.utc)}, default=str)   # works: str() is used as a fallback
json.loads(json.dumps({1: "a", "t": (1, 2)}))                  # {'1': 'a', 't': [1, 2]}
```

The last line shows a quiet trap: a round trip **isn't always identical**. Integer keys become text, and tuples become lists.

### Missing, null and empty are three different things

| JSON | Meaning |
|------|---------|
| `{}` | the sender said nothing about `notes` |
| `{"notes": null}` | the sender says there is no value |
| `{"notes": ""}` | the value is known and is empty text |

This matters most for [partial updates](../design/crud-partial-updates.md), where "didn't mention it" must leave the data alone and `null` must clear it.

### Common JSON mistakes
- Single quotes: `{'a': 1}` is a Python dict literal, **not JSON**.
- Trailing commas: `{"a": 1,}` is invalid.
- Comments aren't allowed.
- Object names should be unique.

## Serialization and deserialization

- **Serialization** (also called encoding, marshalling or dumping): in-memory object → bytes/text (`json.dumps`, `model.model_dump_json()`).
- **Deserialization** (parsing, decoding, loading): text → object (`json.loads`, `Model.model_validate_json()`).

In FastAPI, deserialization **plus validation** of the request body is done by [Pydantic](../fastapi/pydantic.md),
and serialization of your return value by the [response model](../fastapi/response-model.md).

```python
import json
data = json.loads('{"artist": "Blue Lanterns", "price": 3500}')     # str → dict
text = json.dumps(data)                                              # dict → str
```

### JSON and its alternatives

| Format | Readable? | Best for | Watch out for |
|--------|:---------:|----------|---------------|
| **JSON** | yes | web APIs | no dates, no comments |
| **JSON Lines** | yes | logs, large exports: one object per line | the file as a whole isn't valid JSON |
| **YAML** | yes | configuration files | indentation errors; `no` may be read as false |
| **TOML** | yes | small configuration (`pyproject.toml`) | clumsy for deep nesting |
| **XML** | fairly | SOAP, documents | long-winded |
| **CSV** | yes | flat tables, spreadsheets | no types, no nesting |
| **Protocol Buffers** | no | gRPC, high volume | both sides need the schema |
| **MessagePack** | no | compact JSON-like data | not readable in a browser |
| **Parquet** | no | analytics on large tables | made for files, not messages |

## JSON Schema

[JSON Schema](https://json-schema.org/) is a vocabulary for describing what valid JSON looks like: types, required
fields, min/max and enums. Pydantic generates JSON Schema from your models (`Model.model_json_schema()`), and
[OpenAPI](../fastapi/openapi-swagger.md) uses it to document request and response bodies. LLM "structured output"
features also take a JSON Schema ([LLM structured output](../design/llm-structured-output.md)).

| Keyword | Meaning |
|---------|---------|
| `type` | `object`, `array`, `string`, `number`, `integer`, `boolean`, `null` |
| `properties`, `required` | the fields, and which must be present |
| `additionalProperties: false` | no unknown fields |
| `enum`, `const` | one of these values / exactly this value |
| `minLength`, `maxLength`, `pattern` | limits for text |
| `minimum`, `maximum`, `exclusiveMinimum`, `multipleOf` | limits for numbers |
| `items`, `minItems`, `maxItems`, `uniqueItems` | rules for arrays |
| `format` | a hint such as `date-time`, `email`, `uuid`; not every validator checks it |
| `anyOf`, `oneOf`, `allOf` | at least one / exactly one / all of several schemas |
| `$ref`, `$defs` | reuse a definition |

### Example: a schema doing its job

```json
{
  "type": "object",
  "properties": {
    "artist": {"type": "string", "minLength": 1},
    "genre": {"enum": ["rock", "jazz", "classical"]}
  },
  "required": ["artist"]
}
```

| JSON sent | Valid JSON? | Matches the schema? |
|-----------|:-----------:|:-------------------:|
| `{"artist": "Blue Lanterns", "genre": "jazz"}` | ✔ | ✔ |
| `{"genre": "jazz"}` | ✔ | ✘ `artist` is required |
| `{"artist": "Blue Lanterns", "genre": 4}` | ✔ | ✘ not one of the allowed values |
| `{'artist': 'Blue Lanterns'}` | ✘ single quotes | never gets that far |

## Check yourself

??? question "Why shouldn't you turn JSON into Python with `eval()`?"
    `eval` runs whatever it's given, so a malicious body could execute code on your server. It also fails on `true` and `null`. `json.loads` only ever builds data.

??? question "A price goes in as 19.99 and a total comes out as 59.970000000000006. What happened?"
    It was stored as a binary float, which can't hold 19.99 exactly. Use `Decimal` or whole cents, and send money as text or as an integer.

## Related
[Headers](headers.md) · [Request body](../fastapi/request-body.md) · [Pydantic](../fastapi/pydantic.md) · [Response model](../fastapi/response-model.md) · [LLM structured output](../design/llm-structured-output.md)

## Sources
- [RFC 8259: The JSON Data Interchange Format](https://www.rfc-editor.org/rfc/rfc8259.html) · [json.org](https://www.json.org/json-en.html)
- [JSON Schema](https://json-schema.org/)
- Python docs, [`json` module](https://docs.python.org/3/library/json.html)
