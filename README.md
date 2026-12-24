# Docs to Markdown

A local-first web app that converts DOCX and PDF documents to Markdown. Review the
conversion in a browser, download the result, or publish it to the local searchable
MkDocs library.

## Run on Windows

1. Install Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Run `LAUNCH.bat`. It installs the locked dependencies and starts the app at
   <http://127.0.0.1:8000/>.

To install Python and uv with winget, run `INSTALL_AND_LAUNCH.ps1`.

For a visual walkthrough and technical reference, see the [17-screenshot user guide](docs/USER_GUIDE.md).

## Run manually

From the repository root:

```powershell
Set-Location .\src
uv sync --locked --all-extras
uv run uvicorn docs_to_markdown.api:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. The standalone converter and batch pages are also
available at `/app/converter` and `/app/batch`.

## Tests

```powershell
Set-Location .\src
uv run pytest -q
```

The `sample-docs/it-service-desk` files are synthetic examples for conversion and OCR
testing. Do not publish private or confidential documents to a shared service.

## Project layout

- `src/docs_to_markdown/` — conversion API, DOCX/PDF converters, and browser assets.
- `src/mkdocs-site/` — the app's searchable documentation and local publication library.
- `src/sample-docs/` — synthetic DOCX/PDF test inputs.
- `src/tests/` — automated tests.
