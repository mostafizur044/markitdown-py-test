MarkItDown FastAPI Test Project (uv)
===================================

This is a minimal FastAPI service to test the `markitdown` library without any AI-related features.

Requirements
------------
- Python 3.12+ (repo sets `.python-version` to 3.12)
- `uv` package manager (`pip install uv` or see docs)

Setup
-----
```bash
cd "J:/Selise_Projects/python test work"
uv venv
uv sync
```

Run
---
```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# or
uv run python main.py
```

API Docs: `http://localhost:8000/docs`

Test Conversion
---------------
- Single file: `POST /convert` with `multipart/form-data` field `file`
- Raw markdown: `POST /convert-raw` with `file`
- Batch: `POST /convert-batch` with multiple `file` fields
- URL: `POST /convert-url` with form field `url` (supports web pages and YouTube)

Notes
-----
- MarkItDown docs and features: see `microsoft/markitdown` on GitHub.


