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

## Smaller screens

### 18. Home page on a phone

![Responsive home page displayed at a narrow mobile viewport.](screenshots/18-mobile-home.png)

The topic cards and quick actions reflow for a narrow screen. The navigation menu
remains available in the header.

### 19. Converter on a phone

![Responsive converter page displayed at a narrow mobile viewport.](screenshots/19-mobile-converter.png)

The upload control and converter links remain usable on mobile. Review longer
Markdown and previews by scrolling through the page.
