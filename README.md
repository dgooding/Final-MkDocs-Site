# Docs to Markdown

## Turn DOCX and PDF documents into editable Markdown

Stop rebuilding documents from scratch. Upload a Word document or PDF, get readable
Markdown, and review the result beside a live preview. Fix anything that needs human
judgment, download your Markdown, or publish it to the app's searchable local library.

![Docs to Markdown home page, showing search, quick actions, and the document library.](docs/screenshots/01-home-hub.png)

**One document or a whole batch. Clear output. You stay in control.**

- **Convert DOCX and PDF** into Markdown you can edit, reuse, and version.
- **See what you are getting:** inspect the Markdown and rendered preview side by side.
- **Handle batches:** convert up to 25 files (100 MB total) and download the results in one ZIP.
- **Keep originals with their conversions:** explicitly publish both to the local MkDocs library.
- **Find published content:** browse and search the generated documentation site.

> The default launcher runs the app on your computer. Conversion alone returns a
> download result; files are saved in the local library only when you choose Publish.
> Screenshots use synthetic examples. Do not upload sensitive documents.

## See it in action

The screens below show the actual app using synthetic test documents.

### Find your way around

| Knowledge Hub | Topic directory |
| --- | --- |
| ![Home page with search, topic cards, recent publications, and quick actions.](docs/screenshots/01-home-hub.png) | ![Document conversion topic opened as a directory.](docs/screenshots/02-topic-directory.png) |
| **Start here.** Search documentation, open the converter, browse the library, or choose a topic. | **Browse by topic.** Open a focused list of pages and jump straight to the one you need. |

| Product overview | Search panel |
| --- | --- |
| ![Expanded Docs to Markdown product overview.](docs/screenshots/03-overview-section.png) | ![Documentation search panel ready for a query.](docs/screenshots/04-search-panel.png) |
| **Understand the flow.** See how conversion and the local library fit together. | **Find information quickly.** Search page titles and documentation text. |

![About the library page with links to the converter and document lists.](docs/screenshots/05-library-about.png)

**Know where things go.** The library overview explains how to search and contribute.

### Convert one document

| Choose a file | Check the selected file |
| --- | --- |
| ![Single-document converter, ready for a DOCX or PDF upload.](docs/screenshots/06-single-converter-start.png) | ![Synthetic DOCX selected and ready to convert.](docs/screenshots/07-single-file-selected.png) |
| **Start with DOCX or PDF.** Choose a file or drag it onto the upload area. | **Confirm your input.** Check the file name and size before conversion. |

![Completed conversion with editable Markdown and a live rendered preview.](docs/screenshots/08-conversion-complete.png)

**Get an immediate result.** The completion status, Markdown editor, preview, and
next-step actions appear together. Compare the output with the original before sharing.

| Edit the Markdown | Review the preview |
| --- | --- |
| ![Generated Markdown in the editable text panel.](docs/screenshots/09-markdown-editor.png) | ![Live rendered preview of the converted Markdown.](docs/screenshots/10-live-preview.png) |
| **Make it yours.** Correct wording, headings, lists, and tables in the source. | **Check the presentation.** Preview formatting as you edit. |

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
| ![Published Markdown library in its initial empty state.](docs/screenshots/16-published-markdown-library.png) | ![Original DOCX and PDF library in its initial empty state.](docs/screenshots/17-original-files-library.png) |
| **Search the generated pages.** Published Markdown appears in the searchable site. | **Keep the source close.** Published originals are listed separately for comparison. |

For all screenshot explanations and the conversion/API architecture, see the
[17-screenshot visual and technical guide](docs/USER_GUIDE.md).

## Get started on Windows

1. Install Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Run `LAUNCH.bat`. It installs the locked dependencies and starts the app at
   <http://127.0.0.1:8000/>.

To install Python and uv with winget, run `INSTALL_AND_LAUNCH.ps1`.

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

The app has no sign-in or authorization. The launcher binds to `127.0.0.1` for local
use; do not expose an instance that accepts uploads or publication requests to an
untrusted network without adding appropriate access controls.

## Tests

```powershell
Set-Location .\src
uv run pytest -q
```

The `sample-docs/it-service-desk` files are synthetic examples for conversion and OCR
testing. They do not represent real incidents. Compare conversions with their source:
OCR can misread scans, and Markdown cannot reproduce every source document's exact
page layout.

## Project layout

- `src/docs_to_markdown/` — FastAPI application, DOCX/PDF conversion, OCR, and browser assets.
- `src/mkdocs-site/` — searchable documentation templates and local publication library.
- `src/sample-docs/` — synthetic DOCX/PDF test inputs.
- `src/tests/` — automated tests.
- `docs/USER_GUIDE.md` — annotated screenshots and technical reference.
