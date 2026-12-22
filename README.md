# My engineering notebook

A static site built with [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/mkdocs serve        # preview at http://127.0.0.1:8000
.venv/bin/mkdocs build --strict
```

Pages are in `docs/`, scripts shown on the Example scripts page are in `examples/`, and tooltips are in `includes/glossary.md`.

Edit the pages in `docs/` directly.
