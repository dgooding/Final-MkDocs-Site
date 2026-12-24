import re
from urllib.parse import urljoin

from fastapi.testclient import TestClient

from docs_to_markdown import convert_docx, convert_pdf
from docs_to_markdown.api import app
from test_converter import make_docx, make_pdf


client = TestClient(app)


def test_health_endpoints_respond_for_platform_probes() -> None:
    for path in ("/health", "/healthz"):
        response = client.get(path)

        assert response.status_code == 200, path
        assert response.json() == {"status": "ok"}


def test_serves_mkdocs_home_page() -> None:
    with TestClient(app) as lifespan_client:
        response = lifespan_client.get("/")

    assert response.status_code == 200
    assert "Docs to Markdown overview" in response.text
    assert 'id="docs-to-markdown-overview"' in response.text
    assert "Converter" in response.text
    assert "mermaid.min.js" not in response.text

    navigation = set(re.findall(r'<a href="([^"#]+/)" class="md-nav__link"', response.text))
    directories = re.findall(r"<dialog\b.*?</dialog>", response.text, re.DOTALL)
    topics = re.findall(r'<a href="([^"]+)"', "".join(directories))
    assert navigation
    assert sorted(topics) == sorted(navigation)


def test_library_links_resolve_from_both_roots_and_converter_shortcuts() -> None:
    with TestClient(app) as lifespan_client:
        targets = set()
        for path in ("/", "/mkdocs/", "/markdown/", "/mkdocs/markdown/", "/backups/", "/converter", "/converter/", "/batch"):
            page = lifespan_client.get(path)
            assert page.status_code == 200, path
            for href in re.findall(r'<a\s[^>]*?href="([^"#]+)"', page.text):
                target = urljoin(page.url.path, href)
                if target.startswith("/") and not target.startswith("//"):
                    targets.add(target)

        assert targets
        broken = [target for target in sorted(targets) if lifespan_client.get(target).status_code != 200]
        assert not broken


def test_serves_standalone_converter_page() -> None:
    response = client.get("/app/converter")

    assert response.status_code == 200
    assert 'id="conversion-form"' in response.text
    assert 'accept=".docx,.pdf"' in response.text
    assert 'id="markdown"' in response.text
    assert 'id="preview"' in response.text
    assert 'id="download"' in response.text
    assert 'id="selected-file"' in response.text
    assert 'id="conversion-progress-panel"' in response.text
    assert 'id="conversion-progress"' in response.text
    assert "How to use" in response.text
    assert "Download Markdown" in response.text
    assert 'href="/mkdocs/"' in response.text
    assert "Upload to MkDocs" in response.text


def test_serves_themed_converter_pages() -> None:
    with TestClient(app) as lifespan_client:
        response = lifespan_client.get("/converter")
        batch = lifespan_client.get("/batch")
        alternate = lifespan_client.get("/mkdocs/contributor-resources/batch/")

    assert response.status_code == 200
    assert "Convert a document" in response.text
    assert "Drop a DOCX or PDF here" in response.text
    assert batch.url.path == "/contributor-resources/batch/"
    for page in (batch, alternate):
        assert page.status_code == 200
        assert 'id="batch-drop-zone"' in page.text
        assert 'src="/static/batch.js' in page.text
        assert 'href="/converter"' in page.text


def test_serves_mkdocs_site_during_app_lifespan() -> None:
    with TestClient(app) as lifespan_client:
        response = lifespan_client.get("/mkdocs/")

    assert response.status_code == 200
    assert "Docs to Markdown" in response.text


def test_serves_generic_project_documentation_page() -> None:
    with TestClient(app) as lifespan_client:
        response = lifespan_client.get("/contributor-resources/about/")
        assert response.status_code == 200
        assert "About the document library" in response.text


def test_serves_contributor_resources_page_from_nested_path() -> None:
    with TestClient(app) as lifespan_client:
        response = lifespan_client.get("/contributor-resources/about/")

    assert response.status_code == 200


def test_serves_mkdocs_root_assets() -> None:
    with TestClient(app) as lifespan_client:
        home = lifespan_client.get("/")
        assert home.status_code == 200
        match = re.search(r"assets/stylesheets/[\w.]+\.css", home.text)
        assert match, "expected a Material theme stylesheet reference on the home page"
        asset = lifespan_client.get("/" + match.group(0))

    assert asset.status_code == 200
    assert "html" in asset.text


def test_serves_upload_page_script() -> None:
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert 'fetch("/api/convert"' in response.text
    assert 'fetch("/api/render"' in response.text
    assert "text/markdown" in response.text
    assert "function setStatus" in response.text
    assert "outputFilename = result.filename" in response.text
    assert "download.disabled = false" in response.text
    assert "Approximate timing only" not in response.text
    assert "estimateSeconds" in response.text
    assert "/mkdocs/markdown/" in response.text


def test_serves_responsive_preview_styles() -> None:
    response = client.get("/static/app.css")

    assert response.status_code == 200
    assert ".preview img" in response.text
    assert "max-width: 100%" in response.text


def test_renders_markdown_preview() -> None:
    response = client.post(
        "/api/render",
        json={"markdown": "# Preview\n\n| Name | Status |\n| --- | --- |\n| Alpha | Ready |"},
    )

    assert response.status_code == 200
    assert "<h1>Preview</h1>" in response.json()["html"]
    assert "<table>" in response.json()["html"]


def test_renders_embedded_raster_image() -> None:
    response = client.post(
        "/api/render",
        json={"markdown": "![image](data:image/png;base64,iVBORw0KGgo=)"},
    )

    assert response.status_code == 200
    assert '<img src="data:image/png;base64,iVBORw0KGgo="' in response.json()["html"]


def test_preview_blocks_raw_html_and_unsafe_link() -> None:
    response = client.post(
        "/api/render",
        json={"markdown": '<script>alert("unsafe")</script>\n\n[bad](javascript:alert(1))'},
    )

    assert response.status_code == 200
    assert "<script>" not in response.json()["html"]
    assert 'href="javascript:' not in response.json()["html"]
    assert "data:image/svg+xml" not in response.json()["html"]


def test_sample_docx_converts_to_editable_markdown() -> None:
    sample = client.get("/api/sample.docx")
    assert sample.status_code == 200
    result = client.post("/api/convert", files={"file": ("night-sky.docx", sample.content)})
    assert result.status_code == 200
    markdown = result.json()["markdown"]
    assert "# Night sky journal" in markdown
    assert "**Crescent Lake**" in markdown
    assert "## Tonight's highlights" in markdown


def test_planet_demo_has_a_markdown_table_with_column_headers() -> None:
    sample = client.get("/api/planets.docx")
    assert sample.status_code == 200
    markdown = convert_docx(sample.content)
    assert "| Planet | Earth days | Type |\n| --- | --- | --- |" in markdown
    assert "| Mars | 687 | Rocky |" in markdown


def test_review_compares_original_word_structure_with_first_output() -> None:
    from io import BytesIO

    from docx import Document

    source = Document(BytesIO(client.get("/api/planets.docx").content))
    source.add_paragraph("<img src='star'>")
    stream = BytesIO()
    source.save(stream)
    files = {"file": ("planets.docx", stream.getvalue())}
    plain = client.post("/api/convert", files=files).json()
    result = client.post("/api/convert?review=true", files=files).json()
    assert result["markdown"] == plain["markdown"]
    assert "review" not in plain
    review = result["review"]
    assert review["styled_headings"] == review["output_headings"] == 2
    assert review["tables"] == review["output_tables"] == 1
    assert "<td>Mars</td>" in review["word_preview"]
    assert "&lt;img" in review["word_preview"] and "<img" not in review["word_preview"]


def test_pdf_preview_renders_only_the_requested_page() -> None:
    from io import BytesIO

    from PIL import Image

    pdf = BytesIO()
    Image.new("RGB", (80, 100), "red").save(
        pdf, format="PDF", save_all=True, append_images=[Image.new("RGB", (80, 100), "blue")]
    )
    files = {"file": ("example.pdf", pdf.getvalue())}
    response = client.post("/api/pdf-page?page=2", files=files)
    assert response.headers["content-type"] == "image/png"
    assert response.headers["cache-control"] == "no-store"
    with Image.open(BytesIO(response.content)) as rendered:
        assert rendered.getpixel((10, 10))[2] > 240
    for page in (0, 3):
        assert client.post(f"/api/pdf-page?page={page}", files=files).status_code == 404
    assert client.post("/api/pdf-page?page=1", files={"file": ("broken.pdf", b"x")}).status_code == 422


def test_uploads_docx_and_returns_markdown() -> None:
    docx = make_docx()
    response = client.post(
        "/api/convert",
        files={
            "file": (
                "conversion-proof.docx",
                docx,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["filename"] == "conversion-proof.md"
    assert response.json()["markdown"] == convert_docx(docx)


def test_uploads_pdf_and_returns_exact_direct_markdown() -> None:
    pdf = make_pdf()
    response = client.post(
        "/api/convert",
        files={"file": ("conversion-proof.pdf", pdf, "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["filename"] == "conversion-proof.md"
    assert response.json()["markdown"] == convert_pdf(pdf)


def test_uploads_docx_with_ocr_image_and_matches_direct_markdown() -> None:
    from io import BytesIO

    from docx import Document
    from docx.shared import Inches
    from PIL import Image, ImageDraw

    document = Document()
    image = Image.new("RGB", (240, 60), "white")
    ImageDraw.Draw(image).text((10, 20), "Parity Label", fill="black")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    document.add_picture(BytesIO(buffer.getvalue()), width=Inches(2))
    stream = BytesIO()
    document.save(stream)
    docx = stream.getvalue()

    response = client.post(
        "/api/convert",
        files={
            "file": (
                "ocr-proof.docx",
                docx,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 200
    direct_markdown = convert_docx(docx)
    assert response.json()["markdown"] == direct_markdown
    assert "Parity" in direct_markdown


def test_rejects_non_docx_upload() -> None:
    response = client.post(
        "/api/convert",
        files={"file": ("notes.txt", b"Not a DOCX", "text/plain")},
    )

    assert response.status_code == 415
    assert response.json() == {"detail": "Only DOCX and PDF files are supported"}


def test_accepts_multipart_parts_larger_than_one_megabyte() -> None:
    response = client.post(
        "/api/convert",
        files={"file": ("notes.txt", b"x" * (1024 * 1024 + 1), "text/plain")},
    )

    assert response.status_code == 415
    assert response.json() == {"detail": "Only DOCX and PDF files are supported"}


def test_rejects_empty_docx_upload() -> None:
    response = client.post(
        "/api/convert",
        files={"file": ("empty.docx", b"", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Document cannot be empty"}


def test_returns_422_when_converter_fails(monkeypatch) -> None:
    def fail_conversion(content: bytes) -> str:
        raise RuntimeError("forced converter failure")

    monkeypatch.setattr("docs_to_markdown.api.convert_pdf", fail_conversion)

    response = client.post(
        "/api/convert",
        files={"file": ("broken.pdf", make_pdf(), "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Document could not be converted"}