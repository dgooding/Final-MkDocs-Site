# Docs to Markdown

**Turn a Word document or PDF into Markdown you can actually work with.**

[Quick start](#get-started-on-windows) · [See the editor](#convert-one-document) · [Batch conversion](#convert-a-batch) · [Under the hood](docs/USER_GUIDE.md#technical-reference)

![Docs to Markdown studio with single and batch conversion, search and a local library.](docs/screenshots/01-home-hub.png)

Take a PDF off the shelf, turn a Word draft into a README, or move a folder of notes
into a searchable site. The converter runs on your computer. No account or external
conversion service required.

| Bring the document | Shape the result | Take it anywhere |
| --- | --- | --- |
| Extract headings, tables, links and images. Use OCR for scans and convert supported Word equations to LaTeX. | Edit raw Markdown next to a live preview. Copy the exact text you see, including your edits. | Save a `.md` file, download a ZIP of up to 25 conversions, or publish to your local MkDocs library. |

## Get started on Windows

1. [Download the project](https://github.com/dgooding/Final-MkDocs-Site/archive/refs/heads/main.zip) and extract it, or clone this repository.
2. Install Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/), then run `LAUNCH.bat`. Alternatively, run `INSTALL_AND_LAUNCH.ps1` to install both with winget.
3. In the browser window the launcher opens, choose **Convert a document**, then **Try the night sky demo**. It uses <http://127.0.0.1:8000/> or, if that port is busy, <http://127.0.0.1:8011/>.

The demo builds a real DOCX in memory and runs it through the same converter as
your files. Change *Crescent Lake* in the editor and watch the preview update.
Nothing enters the library until you choose **Publish**.

> Use non-sensitive test documents. **Publish** saves both the Markdown and the
> original on disk. [How local storage works](#what-happens-to-your-files)

## See it in action

All 17 screenshots come from the running app and use fictional night sky notes.

### Find your way around

| Studio shortcuts | Product overview |
| --- | --- |
| ![Document conversion topic opened as a directory.](docs/screenshots/02-topic-directory.png) | ![Expanded Docs to Markdown product overview.](docs/screenshots/03-overview-section.png) |
| **Pick a tool.** Jump to single or batch conversion. | **Get oriented.** See how conversion and the local library fit together. |

| Full-text search | Library guide |
| --- | --- |
| ![Three search results for converter.](docs/screenshots/04-search-panel.png) | ![About the library page with links to the converter and document lists.](docs/screenshots/05-library-about.png) |
| **Press `/` to search.** Find a phrase inside a page, even if you forgot the title. | **Find your files.** See where published pages and their originals live. |

### Convert one document

| Choose a file | Check the selected file |
| --- | --- |
| ![Single-document converter, ready for a DOCX or PDF upload.](docs/screenshots/06-single-converter-start.png) | ![Synthetic DOCX selected and ready to convert.](docs/screenshots/07-single-file-selected.png) |
| **Start with DOCX or PDF.** Choose a file or drag it onto the upload area. | **Confirm your input.** Check the file name and size before conversion. |

![The night sky journal as editable Markdown alongside the rendered page.](docs/screenshots/08-conversion-complete.png)

**From Word to plain text.** The demo's heading, bold place name and bullet list
become editable Markdown. Check the result against your original before sharing.

| Edit the Markdown | Review the preview |
| --- | --- |
| ![Generated Markdown in the editable text panel.](docs/screenshots/09-markdown-editor.png) | ![Live rendered preview of the converted Markdown.](docs/screenshots/10-live-preview.png) |
| **Make it yours.** Edit the text, then use **Copy Markdown** to paste it into another project. | **Check the presentation.** Preview formatting as you edit. |

![Download and publish controls enabled after conversion.](docs/screenshots/11-download-publish-actions.png)

**Choose what happens next.** Download the Markdown, or explicitly publish the
Markdown and original source file to the local library.

### Convert a batch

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

## Run manually

From the repository root:

```powershell
Set-Location .\src
uv sync --locked --all-extras
uv run uvicorn docs_to_markdown.api:app --host 127.0.0.1 --port 8000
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
uv run pytest -q
```

Tests create their own documents. OCR can misread scans, and Markdown cannot
reproduce every source document's exact page layout.

## Project layout

- `src/docs_to_markdown/` — FastAPI application, DOCX/PDF conversion, OCR, and browser assets.
- `src/mkdocs-site/` — searchable documentation templates and local publication library.
- `src/tests/` — automated tests.
- `docs/USER_GUIDE.md` — annotated screenshots and technical reference.
