# OpenAPI & Swagger UI (`/docs`)

!!! abstract "Definition"
    - **OpenAPI** is a **standard format for describing an HTTP API** in JSON or YAML: every path, parameter, body, response and login method.
    - **Swagger UI** is a **web page built from that description**, where you can read the API and try it. FastAPI serves it at `/docs`.
    - **In short:** OpenAPI is the *document*, and Swagger UI is a *viewer*.

## OpenAPI

??? quote "Official wording"
    "The OpenAPI Specification (OAS) defines a standard, language-agnostic interface to HTTP APIs which
    allows both humans and computers to discover and understand the capabilities of the service without access to source
    code, documentation, or through network traffic inspection." ([OpenAPI Specification 3.1](https://swagger.io/specification/))

An OpenAPI document (JSON or YAML) is the **machine-readable [API](../web/api.md) contract**. It lists every path, method,
parameter, request body, response, status code and security scheme. Data shapes are described with
[JSON Schema](../web/json.md#json-schema).

> "An OpenAPI definition can then be used by documentation generation tools to display the API, code generation tools
> to generate servers and clients in various programming languages, testing tools, and many other use cases."

History: it started as the **Swagger Specification** (2011, SmartBear). It was donated to the **OpenAPI Initiative**
(Linux Foundation) in 2015 and renamed OpenAPI. "Swagger" now names SmartBear's *tools* (Swagger UI, Swagger Editor).

!!! tip "In plain words"
    OpenAPI is a blueprint of your API that both people and programs can read. Swagger UI is one of many things that can be built from the blueprint.

## What FastAPI generates

FastAPI builds the OpenAPI document **from your code**: paths and methods, [type hints](../python/type-hints.md),
`Path`/`Query`/`Header` constraints, [Pydantic models](pydantic.md), [response models](response-model.md), `status_code`
and docstrings.

| URL | What |
|-----|------|
| `/openapi.json` | the raw OpenAPI document |
| **`/docs`** | **Swagger UI**: interactive, with "Try it out" |
| `/redoc` | ReDoc: read-only, three-panel reference |

```mermaid
flowchart LR
  C["Your code<br/>routes, hints, models"] --> O["/openapi.json"]
  O --> D["/docs<br/>try it in the browser"]
  O --> R["/redoc<br/>reference pages"]
  O --> G["Generated clients<br/>TypeScript, Python, Java"]
  O --> T["Contract tests"]
  O --> A["AI agent tools"]
  O --> P["Postman import"]
```

Because it's generated from the code that actually runs, it can't fall behind the way a hand-written document does.

A shortened example of what `/openapi.json` contains:

```json
{
  "openapi": "3.1.0",
  "info": {"title": "Box Office API", "version": "1.0.0"},
  "paths": {
    "/concerts/{concert_id}": {
      "get": {
        "operationId": "get_concert_concerts__concert_id__get",
        "parameters": [{
          "name": "concert_id", "in": "path", "required": true,
          "schema": {"type": "integer", "exclusiveMinimum": 0}
        }],
        "responses": {"200": {"description": "Successful Response"}}
      }
    }
  }
}
```

**The top-level parts of an OpenAPI document:**

| Part | Contains |
|------|----------|
| `openapi` | the version of the format, such as `3.1.0` |
| `info` | title, version, description, contact |
| `servers` | base URLs: production, staging |
| `paths` | every path and its methods |
| `components` | reusable schemas, parameters, responses and security schemes |
| `security` | which login method applies by default |
| `tags` | groups shown in the docs |
| `webhooks` | calls that the API makes to *you* |

| Parameter `in` | FastAPI | | Security scheme `type` | FastAPI helper |
|----------------|---------|-|------------------------|----------------|
| `path` | `Path()` | | `http` (basic, bearer) | `HTTPBasic`, `HTTPBearer` |
| `query` | `Query()` | | `apiKey` | `APIKeyHeader`, `APIKeyQuery`, `APIKeyCookie` |
| `header` | `Header()` | | `oauth2` | `OAuth2PasswordBearer`, `OAuth2AuthorizationCodeBearer` |
| `cookie` | `Cookie()` | | `openIdConnect` | `OpenIdConnect` |

Compare it with `concert_id: Annotated[int, Path(gt=0)]`: the type became `integer` and `gt` became `exclusiveMinimum`.

## Using Swagger UI

1. Run the server, then open `http://127.0.0.1:8000/docs`.
2. Expand an operation and click **Try it out**.
3. Fill in path, query, header and body fields. The body comes pre-filled with an example built from your model.
4. Click **Execute**. You see the equivalent **curl command**, the request URL, the response body, the response headers and the status code.
5. **Schemas** at the bottom shows every Pydantic model.

Swagger UI is a client like any other ([Client & server](../web/client-server-localhost.md)). It sends real HTTP requests,
so it's a quick way for testers and front-end developers to exercise your API without writing code.

## Making the docs better

```python
app = FastAPI(title="Box Office API", version="1.0.0",
              description="Find concerts and buy tickets.")

@app.get("/concerts/{concert_id}",
         summary="Get one concert", tags=["concerts"],
         response_model=ConcertOut,
         responses={404: {"description": "Concert not found"}})
def get_concert(concert_id: Annotated[int, Path(gt=0, description="Concert ID")]):
    """Longer description in **Markdown**."""
```

See [Metadata and Docs URLs](https://fastapi.tiangolo.com/tutorial/metadata/). The better your type hints and
descriptions, the better the docs.

### What generation can't do for you

The tool knows types, not meaning. Add these yourself:

| Add | Because |
|-----|---------|
| Descriptions that explain **units and rules**: "weight in grams" | `weight: int` doesn't say |
| Every error you raise, in `responses=` | FastAPI documents 422 on its own, but not your 404 or 409 |
| Realistic `examples` | people copy the example first and read later |
| `deprecated=True` on old endpoints | tells clients to move before you remove them |
| Tidy `operation_id` values | they become function names in generated clients |

```python
class ConcertCreate(BaseModel):
    artist: str = Field(description="Name as printed on the poster", examples=["Blue Lanterns"])
    price: int = Field(ge=0, description="Price of one ticket in cents", examples=[3500])
```

## Beyond docs

- **Client generation:** `openapi-generator` / `openapi-typescript` produce typed clients from `/openapi.json`.
- **Contract testing:** tools such as Schemathesis generate test requests from the schema.
- **LLM tool calling:** endpoint schemas can be turned into tool definitions for agents.

### Should the docs be public?

For an internal API, `/docs` gives a stranger a full list of endpoints. You can turn it off in production:

```python
app = FastAPI(openapi_url=None if settings.environment == "production" else "/openapi.json")
```

That removes `/docs` and `/redoc` as well. Hiding docs only reduces curiosity, though; each endpoint still needs its own permission checks.

### Catch breaking changes automatically

Save `/openapi.json` in your repository. In CI, generate it again and compare it with a tool such as `oasdiff`. If a field was removed or became required, the build fails before a client does.

## Check yourself

??? question "The endpoint works, but isn't listed in `/docs`. Give two reasons."
    It was declared with `include_in_schema=False`, or the browser is showing an old page. If the endpoint *also* gave 404, its router was never included.

??? question "What's the difference between Swagger and OpenAPI?"
    OpenAPI is the specification (the format). Swagger is a family of tools that work with it. The format used to be called Swagger, which is where the confusion comes from.

## Related
[curl](../tools/curl.md) · [Pydantic](pydantic.md) · [Response model](response-model.md) · [JSON Schema](../web/json.md#json-schema) · [API](../web/api.md)

## Sources
- [OpenAPI Specification v3.1](https://swagger.io/specification/) · [OpenAPI Initiative](https://www.openapis.org/)
- [Swagger UI](https://swagger.io/tools/swagger-ui/)
- FastAPI, [First Steps → OpenAPI](https://fastapi.tiangolo.com/tutorial/first-steps/) · [Metadata and Docs URLs](https://fastapi.tiangolo.com/tutorial/metadata/)
