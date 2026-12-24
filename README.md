# Docs to Markdown

[![Windows and Linux tests](https://github.com/dgooding/Final-MkDocs-Site/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/dgooding/Final-MkDocs-Site/actions/workflows/tests.yml)

**Turn Word documents and PDFs into a searchable personal library.** Edit Markdown
next to a live preview, take a plain text copy anywhere, or keep the original and
the finished page together on your own computer.

[Get started](#get-started-on-windows) · [See the editor](#convert-one-document) · [Conversion comparison](#what-survives-conversion) · [Technical guide](docs/USER_GUIDE.md#technical-reference)

![Docs to Markdown studio with single and batch conversion, search and a local library.](docs/screenshots/01-home-hub.png)

Take a PDF off the shelf, turn a Word draft into a README, or move a folder of notes
into a searchable site. The converter runs on your computer. No account or external
conversion service required.

| Bring the document | Shape the result | Take it anywhere |
| --- | --- | --- |
| Extract headings, tables, links and images. Use OCR for scans and convert supported Word equations to LaTeX. | Edit raw Markdown next to a live preview. Copy the exact text you see, including your edits. | Save a `.md` file, download a ZIP of up to 25 conversions, or publish to your local MkDocs library. |

## Get started on Windows

1. [Download the project](https://github.com/dgooding/Final-MkDocs-Site/archive/refs/heads/main.zip) and extract it.
2. Double-click `LAUNCH.bat`. If [uv](https://docs.astral.sh/uv/getting-started/installation/) is missing, you can approve installing it with winget. The first run needs internet access to set up Python 3.12 and the locked dependencies.
3. Choose **Try a demo** on the home page. Change *Crescent Lake* in the editor and watch the preview update.

The browser opens after startup. If it doesn't, use the address printed in the
terminal (port 8000 or 8011). Keep that window open while using the app. Press
Ctrl+C there to stop. If winget or PowerShell is unavailable, install uv manually
and reopen the launcher.

> Use non-sensitive test documents. **Publish** saves both the Markdown and the
> original on disk. [How local storage works](#what-happens-to-your-files)

## See it in action

All 17 screenshots come from the running app. **Convert a document** has three
examples: a journal with formatted text, a planetary data table and an image-only
PDF for OCR. Each example goes through the normal conversion pipeline.

### Home page, shortcuts and search

| Studio shortcuts | Product overview |
| --- | --- |
| ![Document conversion topic opened as a directory.](docs/screenshots/02-topic-directory.png) | ![Expanded Docs to Markdown product overview.](docs/screenshots/03-overview-section.png) |
| **Pick a tool.** Jump to single or batch conversion. | **Get oriented.** See how conversion and the local library fit together. |

| Full-text search | Library guide |
| --- | --- |
| ![Three search results for converter.](docs/screenshots/04-search-panel.png) | ![About the library page with links to the converter and document lists.](docs/screenshots/05-library-about.png) |
| **Press `/` to search.** Find a phrase inside a page, even if you forgot the title. | **Find your files.** See where published pages and their originals live. |

### Convert one document

![Planet explorer with Markdown beside the original Word table and a conversion report.](docs/screenshots/08-conversion-complete.png)

**See what made it across.** Choose **Compare original** to check a table against
the Word text and table view, or read a scanned PDF page beside your Markdown.
The report compares Word structure with the first conversion and flags likely PDF
scans where OCR returned no text. It measures structure, not accuracy.

Switch back to **Show live preview** to watch headings, list items, tables and
images update as you edit. Turn on **Sync scrolling** for long documents, or go
full screen to focus.

#### Select, edit and save a document

| Choose a file | Check the selected file |
| --- | --- |
| ![Single-document converter, ready for a DOCX or PDF upload.](docs/screenshots/06-single-converter-start.png) | ![Synthetic DOCX selected and ready to convert.](docs/screenshots/07-single-file-selected.png) |
| **Start with DOCX or PDF.** Choose a file or drag it onto the upload area. | **Confirm your input.** Check the file name and size before conversion. |

| Edit the Markdown | Review the preview |
| --- | --- |
| ![Generated Markdown in the editable text panel.](docs/screenshots/09-markdown-editor.png) | ![Live rendered preview of the converted Markdown.](docs/screenshots/10-live-preview.png) |
| **Make it yours.** Edit the text, then use **Copy Markdown** to paste it into another project. | **Check the presentation.** Preview formatting as you edit. |

![Download and publish controls enabled after conversion.](docs/screenshots/11-download-publish-actions.png)

**Choose what happens next.** Download the Markdown, or explicitly publish the
Markdown and original source file to the local library.

### Convert a batch

**Convert once, publish the results.** For ZIPs up to 100 MB, the local app
verifies the ZIP against the successful originals and publishes the same Markdown
without running conversion or OCR again. Failed files stay out of the library.

| Start a batch | Review selected files |
| --- | --- |
| ![Batch converter with no files selected.](docs/screenshots/12-batch-converter-start.png) | ![Three synthetic DOCX files selected and marked Ready.](docs/screenshots/13-batch-files-selected.png) |
| **Scale up without changing tools.** Add up to 25 files and 100 MB total. | **Check the batch first.** Review every file and clear or replace the selection. |

| See per-file results | Download or publish |
| --- | --- |
| ![Three batch conversions completed successfully with per-file outcomes.](docs/screenshots/14-batch-results.png) | ![Batch ZIP download and publish actions.](docs/screenshots/15-batch-download-publish-actions.png) |
| **Know what worked.** The summary and each row show conversion outcomes. | **Take results with you.** Download a ZIP with Markdown and a conversion report, or publish successful files. |

### Browse the local library

| Published Markdown | Original source files |
| --- | --- |
| ![Published night sky journal with title filter and sort controls.](docs/screenshots/16-published-markdown-library.png) | ![The original night sky DOCX paired with its Markdown.](docs/screenshots/17-original-files-library.png) |
| **Search the generated pages.** Published Markdown appears in the searchable site. | **Keep the source close.** Published originals are listed separately for comparison. |

For all screenshot explanations and the conversion/API architecture, see the
[17-screenshot visual and technical guide](docs/USER_GUIDE.md).

## What survives conversion?

We tested four generated documents against **MarkItDown 0.1.7** with plugins
disabled. Both tools received the same bytes. Each check looks for a specific
element in the rendered Markdown, or an exact LaTeX expression in the source.

| Example | Checks | Docs to Markdown | MarkItDown |
| --- | --- | ---: | ---: |
| Journal DOCX | Heading, bold phrase, list item | 3/3 | 3/3 |
| Planets DOCX | Header cell, data cell | 2/2 | 2/2 |
| Equations DOCX | Inline fraction, display equation | 2/2 | 2/2 |
| Layout PDF | Heading, link target, table cell, embedded image | 4/4 | 0/4 |

The PDF baseline recovered plain text, but not those four structural elements.
This small example set **does not measure overall accuracy, OCR quality or speed**.
The app itself uses MarkItDown as a PDF fallback. Review the
[checks](src/tests/compare_conversion.py) or reproduce them from the repository root:

```powershell
Set-Location .\src
uv run --locked --all-extras python tests\compare_conversion.py
```

## Run manually

From the repository root:

```powershell
Set-Location .\src
uv sync --locked --all-extras
uv run --locked --all-extras uvicorn docs_to_markdown.api:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. The standalone converter and batch pages are also
available at `/app/converter` and `/app/batch`.

## What happens to your files?

- **Convert:** the app processes the upload and returns Markdown; the download action
  saves it in your browser.
- **Publish:** only when you choose this action, the app writes the Markdown and
  original DOCX/PDF to its local MkDocs library and rebuilds the searchable site.
- **Batch:** the app returns a ZIP with successful Markdown conversions and a
  per-file `manifest.json` report.

Git ignores the local library, its indexes, the generated site, and DOCX/PDF
files by default. This does not encrypt files or remove anything already tracked.

The app has no sign-in or authorization. The launcher binds to `127.0.0.1` for local
use; do not expose an instance that accepts uploads or publication requests to an
untrusted network without adding appropriate access controls.

## Tests

```powershell
Set-Location .\src
uv run --locked --all-extras pytest -q
uv run --locked --all-extras mkdocs build --strict -f .\mkdocs-site\mkdocs.yml
```

Tests create their own documents. OCR can misread scans, and Markdown cannot
reproduce every source document's exact page layout.

## Project layout

- `src/docs_to_markdown/` — FastAPI application, DOCX/PDF conversion, OCR, and browser assets.
- `src/mkdocs-site/` — searchable documentation templates and local publication library.
- `src/tests/` — automated tests.
- `docs/USER_GUIDE.md` — annotated screenshots and technical reference.
