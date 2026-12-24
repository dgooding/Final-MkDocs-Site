# Visual user guide

This walkthrough explains the main screens and controls in Docs to Markdown. The
screenshots were captured from the local app using synthetic test documents. They do
not show real customer or employee records.

## Knowledge Hub

### 1. Home page and quick actions

![Home page showing the product introduction, search, topic cards, recent documents, and overview.](screenshots/01-home-hub.png)

The home page is the starting point. Use **Search all documentation** to search the
library, **Convert a document** to open the single-file converter, or **Browse
library** to view published Markdown. Topic cards open the pages in each section.

### 2. Browse a topic

![Document conversion topic opened as a directory dialog.](screenshots/02-topic-directory.png)

Select a topic card to see its pages in a focused directory. Choose a page to navigate
to it, or use the close button or Escape to return to the hub.

### 3. Product overview

![Expanded Docs to Markdown overview with links to both converter modes and library details.](screenshots/03-overview-section.png)

Expand **Docs to Markdown overview** for a short explanation of the app, its converter
options, and its local library.

### 4. Search panel

![Documentation search panel opened over the home page.](screenshots/04-search-panel.png)

Open search from the large home-page search button or press `/`. Type a term to find
matching documentation; select a result to open the relevant page.

### 5. About the library

![About page describing how to search and contribute to the local library.](screenshots/05-library-about.png)

The About page explains the searchable library and links to the converter, Markdown
list, and original-file list.

## Single-document conversion

### 6. Converter starting screen

![Single-document converter before a file is selected.](screenshots/06-single-converter-start.png)

The single-document converter accepts one DOCX or PDF at a time. Use the upload area
to choose a file or drag one onto the page. The warning reminds users to use approved
test documents, not sensitive material.

### 7. Selected source file

![Converter with a synthetic DOCX selected and ready to convert.](screenshots/07-single-file-selected.png)

After selection, the upload area shows the filename and size. **Convert document**
becomes available; choose another file here if needed.

### 8. Conversion complete

![Completed conversion showing its status, Download Markdown, Publish to library, and result panels.](screenshots/08-conversion-complete.png)

When conversion succeeds, the green status message confirms completion. Check the
Markdown against the original before downloading or publishing. Publishing saves the
original source file alongside its Markdown.

### 9. Markdown editor

![Markdown source text in the editable result panel.](screenshots/09-markdown-editor.png)

The left editor contains the generated Markdown. Edit it to correct headings, wording,
lists, or tables before downloading or publishing.

### 10. Live preview

![Rendered preview of the converted Markdown.](screenshots/10-live-preview.png)

The right panel renders the editor contents so you can check formatting while you
work. The preview updates as the Markdown changes.

### 11. Download and publish actions

![Actions enabled after conversion, with a reminder that publishing includes the original file.](screenshots/11-download-publish-actions.png)

**Download Markdown** saves the current edited text. **Publish to library** stores the
Markdown and original document in the local library; review both before publishing.

## Batch conversion

### 12. Batch converter starting screen

![Batch converter before any files have been selected.](screenshots/12-batch-converter-start.png)

Batch mode accepts up to 25 DOCX or PDF files and 100 MB total. It is useful when the
same conversion workflow needs to be run for several approved documents.

### 13. Selected batch files

![Three synthetic DOCX files selected, each marked Ready.](screenshots/13-batch-files-selected.png)

Review the selected filenames and sizes before starting. **Clear selection** removes
the current set; **Replace files** lets you choose a different set.

### 14. Batch results

![Three files converted successfully, with an outcome shown beside each file.](screenshots/14-batch-results.png)

After processing, the status summarizes how many files converted. Each row also shows
its own outcome, so a failed file can be identified without losing the successful
results.

### 15. Batch download and publish

![Batch actions for downloading a ZIP or publishing three converted documents.](screenshots/15-batch-download-publish-actions.png)

**Download ZIP** saves the converted Markdown and a report. **Publish** adds the
successful documents and their originals to the local library. Confirm the count and
document selection before publishing.

## Local document library

### 16. Published Markdown list

![Published Markdown library in its empty state.](screenshots/16-published-markdown-library.png)

Published Markdown appears on this page. The initial empty state links back to the
converter; after documents are published, the page provides the document list and
management controls.

### 17. Original source files

![Original-files library in its empty state.](screenshots/17-original-files-library.png)

This page lists the DOCX and PDF sources paired with published Markdown. Use it to
open an original for comparison or return to the Markdown list.

## Technical reference

### Application architecture

The app is a Python web service with a browser-based frontend. FastAPI serves the UI,
accepts uploads, dispatches format-specific converters, and returns Markdown. MkDocs
Material provides the searchable documentation and library pages.

```text
Browser
  |-- POST /api/convert ------> DOCX or PDF converter ------> Markdown
  |-- POST /api/render -------> safe Markdown rendering ----> HTML preview
  |-- POST /api/publish ------> local files + MkDocs build
  `-- POST /api/convert/batch -> ZIP + per-file manifest
```

The single-file and batch interfaces are JavaScript clients of the same FastAPI
conversion functions. The current package requires Python 3.12 or newer; dependency
versions are recorded in `src/pyproject.toml` and `src/uv.lock`.

### DOCX conversion

1. The API checks that the uploaded file has a `.docx` suffix and non-empty content.
2. `python-docx` inspects paragraphs. Existing heading styles are retained, and
   selected fully bold paragraphs can be normalized to heading styles.
3. `docx_math.py` reads Office Math XML (OMML) in the document, footnotes, and endnotes
   and converts supported equations to inline or display LaTeX.
4. Mammoth converts the DOCX structure to HTML. `markdownify` converts that HTML into
   Markdown, preserving document structure such as headings, lists, links, and tables.
5. Images are embedded in the Markdown as data URIs. When OCR returns text for an
   image at least 40 pixels wide and high, the text is added as an OCR footnote.

The converter is in `src/docs_to_markdown/converter.py`; math preprocessing is in
`src/docs_to_markdown/docx_math.py`.

### PDF conversion

The native path in `pdf_converter.py` uses `pdfplumber` to read text, character
styling, links, and tables, and `pypdfium2` to render pages. It groups text into
paragraphs, headings, and lists; removes repeated header/footer lines; crops and
deduplicates page images; and preserves those images as embedded PNG data URIs.

For scan detection, a page is considered image-based when it has fewer than 40
non-whitespace native characters and its largest image covers more than 55 percent
of the page area. If OCR is available, the rendered page is OCR'd. Embedded images
can also be OCR'd individually; extracted text is added in Markdown footnotes. If
native extraction fails or produces no Markdown, the converter falls back to
MarkItDown.

OCR selection is in `ocr_adapter.py`. The app tries its RapidOCR/ONNX Runtime adapter
first and Tesseract second. Before recognition it converts the image to grayscale,
increases contrast, doubles its dimensions, and sharpens it. OCR results are
best-effort and should be checked against the source.

### Preview and browser behavior

The browser sends edited Markdown to `POST /api/render`. `renderer.py` uses
Markdown-it with CommonMark, tables, and footnotes enabled; raw HTML and link
autodetection are disabled. The preview is generated from the current editor contents.
The Download action creates a Markdown file in the browser; it does not save that
file on the server.

### Batch conversion

`POST /api/convert/batch` accepts up to 25 files and 100 MB total. Each file is
dispatched through the same DOCX or PDF converter as a single upload. The response is
a ZIP containing successful Markdown outputs and `manifest.json`; the
`X-Batch-Results` header reports each file's outcome in upload order. Duplicate
output names receive numeric suffixes. The UI shows per-file results and enables
publishing only when at least one file converted successfully.

### Local library and persistence

Conversion alone returns a response and does not publish an upload. Publishing is a
separate, explicit operation:

- `POST /api/publish` stores edited Markdown and its original DOCX/PDF.
- `POST /api/publish/batch` converts and publishes successful batch inputs.
- `GET /api/published` lists documents by reading the library's Markdown source files.
- `POST /api/published/delete` removes selected Markdown, paired originals, index
  entries, and matching generated artifacts.

`mkdocs_publish.py` generates timestamped safe filenames and updates the library
indexes. Publishing rebuilds the MkDocs site so pages and search results include the
new documents. The library is file-backed under `src/mkdocs-site/docs/markdown/` and
`src/mkdocs-site/docs/backups/`; there is no database.

### API reference and operating limits

| Route | Purpose |
| --- | --- |
| `GET /health`, `GET /healthz` | Readiness probes |
| `POST /api/convert` | Convert one DOCX or PDF to Markdown |
| `POST /api/render` | Render Markdown for the live preview |
| `POST /api/publish` | Publish one edited conversion and its original |
| `POST /api/convert/batch` | Convert up to 25 files / 100 MB total to a ZIP |
| `POST /api/publish/batch` | Convert and publish selected batch files |
| `GET /api/published` | List published Markdown/source-file pairs |
| `POST /api/published/delete` | Delete selected published documents |

The launcher binds to `127.0.0.1` for local use. The application does not implement
sign-in or authorization; do not expose an instance that accepts uploads or
publication requests to an untrusted network without adding appropriate access
controls. Markdown cannot reproduce every source document's exact page layout, and
OCR may misread scanned text, so review conversions against their originals.
