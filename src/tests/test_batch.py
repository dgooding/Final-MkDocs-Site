import json
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from docs_to_markdown import convert_docx, convert_pdf, mkdocs_publish
from docs_to_markdown.api import app
from docs_to_markdown.batch_converter import CONVERTERS, convert_batch
from test_converter import make_docx, make_pdf


client = TestClient(app)


def test_batch_reuses_authoritative_converters() -> None:
    docx = make_docx()
    pdf = make_pdf()
    archive, manifest = convert_batch(
        [("proof.docx", docx), ("proof.pdf", pdf), ("empty.docx", b""), ("notes.txt", b"text")]
    )

    assert manifest["total_files"] == 4
    assert manifest["succeeded"] == 2
    assert manifest["empty"] == 1
    assert manifest["unsupported"] == 1

    with ZipFile(archive) as zip_file:
        assert zip_file.read("proof.md").decode("utf-8") == convert_docx(docx)
        assert zip_file.read("proof-2.md").decode("utf-8") == convert_pdf(pdf)
        stored_manifest = json.loads(zip_file.read("manifest.json"))
        assert stored_manifest == manifest
        assert zip_file.namelist() == ["proof.md", "proof-2.md", "manifest.json"]


def test_standalone_batch_page_works_without_a_built_library(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("docs_to_markdown.api.MKDOCS_OUTPUT_ROOT", tmp_path)
    standalone_converter = client.get("/app/converter")
    batch = client.get("/batch")
    script = client.get("/static/batch.js")

    assert standalone_converter.status_code == 200
    assert 'id="conversion-form"' in standalone_converter.text
    assert batch.status_code == 200
    assert batch.url.path == "/app/batch"
    assert 'href="/"' in batch.text
    assert 'href="/converter"' in batch.text
    assert 'id="batch-form"' in batch.text
    assert 'id="batch-progress-panel"' in batch.text
    assert 'id="batch-progress"' in batch.text
    assert 'id="batch-download"' in batch.text
    assert 'id="batch-publish"' in batch.text
    assert 'multiple' in batch.text
    assert script.status_code == 200
    assert 'fetch("/api/convert/batch"' in script.text
    assert "startProgress" in script.text
    assert 'fetch("/api/publish/batch"' in script.text


def test_batch_api_returns_zip_with_exact_outputs() -> None:
    docx = make_docx()
    pdf = make_pdf()
    response = client.post(
        "/api/convert/batch",
        files=[
            ("files", ("document.docx", docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ("files", ("guide.pdf", pdf, "application/pdf")),
        ],
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert "markdown-batch-" in response.headers["content-disposition"]
    with ZipFile(BytesIO(response.content)) as zip_file:
        assert zip_file.read("document.md").decode("utf-8") == convert_docx(docx)
        assert zip_file.read("guide.md").decode("utf-8") == convert_pdf(pdf)
        manifest = json.loads(zip_file.read("manifest.json"))
        assert manifest["succeeded"] == 2
        assert manifest["errors"] == 0


def test_batch_reports_results_in_selection_order_and_skips_blank_markdown(monkeypatch) -> None:
    monkeypatch.setitem(CONVERTERS, ".docx", lambda _: " \n")
    response = client.post(
        "/api/convert/batch",
        files=[
            ("files", ("same.pdf", b"")),
            ("files", ("same.pdf", make_pdf())),
            ("files", ("blank.docx", b"docx")),
            ("files", ("notes.txt", b"text")),
        ],
    )

    assert response.status_code == 200
    with ZipFile(BytesIO(response.content)) as archive:
        assert archive.namelist() == ["same.md", "manifest.json"]
        manifest = json.loads(archive.read("manifest.json"))
    assert manifest["succeeded"] == 1
    assert manifest["errors"] == 1
    results = json.loads(response.headers["X-Batch-Results"])
    assert [item["status"] for item in results] == ["empty", "success", "error", "unsupported"]
    assert results == [{"status": item["status"], "detail": item["detail"]} for item in manifest["results"]]
    assert results[2]["detail"]


def test_batch_publish_preserves_same_stem_pairs_in_one_clock_tick(monkeypatch, tmp_path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)
    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)
    pdf, docx = make_pdf(), make_docx()
    with patch.object(mkdocs_publish, "datetime", wraps=datetime) as clock:
        clock.now.return_value = datetime(2026, 1, 1, tzinfo=timezone.utc)
        response = client.post(
            "/api/publish/batch",
            files=[("files", ("same.pdf", pdf)), ("files", ("same.docx", docx))],
        )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    published = response.json()["published"]
    assert len({item["slug"] for item in published}) == 2
    assert len(mkdocs_publish.list_published_documents()) == 2
    for item, source, converter in zip(published, [pdf, docx], [convert_pdf, convert_docx], strict=True):
        assert (tmp_path / "docs" / "backups" / item["backup_file"]).read_bytes() == source
        assert (tmp_path / "docs" / "markdown" / item["markdown_file"]).read_bytes() == converter(source).encode()


def test_publish_reuses_converted_zip_in_success_order(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)
    first = ("files", ("same.docx", b"one"))
    last = ("files", ("same.docx", b"two"))
    monkeypatch.setitem(CONVERTERS, ".docx", lambda content: "# " + content.decode())
    converted = client.post("/api/convert/batch", files=[first, ("files", ("empty.pdf", b"")), last])
    with patch("docs_to_markdown.api.convert_batch_file", side_effect=AssertionError("Repeated conversion")):
        response = client.post(
            "/api/publish/batch",
            files=[first, last, ("archive", ("batch.zip", converted.content))],
            data={"proof": converted.headers["X-Batch-Proof"]},
        )
    assert response.status_code == 200
    with ZipFile(BytesIO(converted.content)) as archive:
        for item, name in zip(response.json()["published"], ["same.md", "same-2.md"], strict=True):
            assert (tmp_path / "docs" / "markdown" / item["markdown_file"]).read_bytes() == archive.read(name)


@pytest.mark.parametrize("change", ["archive", "source", "order", "proof"])
def test_mismatched_batch_cannot_publish(monkeypatch, tmp_path, change) -> None:
    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)
    files = [("files", ("same.docx", b"one")), ("files", ("same.docx", b"two"))]
    monkeypatch.setitem(CONVERTERS, ".docx", lambda content: content.decode())
    converted = client.post("/api/convert/batch", files=files)
    archive = converted.content
    proof = converted.headers["X-Batch-Proof"]
    if change == "archive":
        archive = b"not the converted zip"
    elif change == "source":
        files[0] = ("files", ("same.docx", b"changed"))
    elif change == "order":
        files.reverse()
    else:
        proof = "expired"
    response = client.post(
        "/api/publish/batch", files=[*files, ("archive", ("batch.zip", archive))], data={"proof": proof}
    )
    assert response.status_code == 409
    assert not (tmp_path / "docs").exists()


@pytest.mark.parametrize(
    "filename,content,expected_status",
    [("empty.pdf", b"", 400), ("notes.txt", b"text", 415), ("broken.docx", b"not a DOCX", 422)],
)
def test_batch_rejects_late_invalid_input_before_publishing(monkeypatch, tmp_path, filename, content, expected_status) -> None:
    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)
    response = client.post(
        "/api/publish/batch",
        files=[("files", ("first.pdf", make_pdf())), ("files", (filename, content))],
    )

    assert response.status_code == expected_status
    assert filename in response.json()["detail"]
    assert not (tmp_path / "docs").exists()


@pytest.mark.parametrize("failure", ["write", "build"])
def test_failed_batch_removes_only_its_own_files_and_links(monkeypatch, tmp_path, failure) -> None:
    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)
    existing = mkdocs_publish.publish_to_mkdocs("existing.pdf", b"original", "# Existing")
    if failure == "write":
        write_bytes = Path.write_bytes

        def fail_second_backup(path, data):
            if path.name.startswith("second-"):
                raise OSError("Backup write failed")
            return write_bytes(path, data)

        monkeypatch.setattr(Path, "write_bytes", fail_second_backup)
    else:
        def fail_build():
            raise ModuleNotFoundError("MkDocs is unavailable")

        monkeypatch.setattr("docs_to_markdown.api.build_mkdocs_site", fail_build)

    response = client.post(
        "/api/publish/batch",
        files=[("files", ("first.pdf", make_pdf())), ("files", ("second.pdf", make_pdf()))],
    )

    assert response.status_code == 503
    for folder, key in [("markdown", "markdown_file"), ("backups", "backup_file")]:
        directory = tmp_path / "docs" / folder
        assert {path.name for path in directory.iterdir()} == {"index.md", existing[key]}
        index = (directory / "index.md").read_text(encoding="utf-8")
        assert existing[key] in index
        assert "first-" not in index and "second-" not in index


def test_batch_publish_rejects_unsupported_file() -> None:
    response = client.post("/api/publish/batch", files=[("files", ("notes.txt", b"text", "text/plain"))])

    assert response.status_code == 415


def test_batch_api_rejects_more_than_25_files() -> None:
    response = client.post(
        "/api/convert/batch",
        files=[("files", (f"document-{index}.docx", b"", "application/octet-stream")) for index in range(26)],
    )

    assert response.status_code == 400


def test_batch_ocr_image_output_matches_direct_conversion() -> None:
    from docx import Document
    from docx.shared import Inches
    from PIL import Image, ImageDraw

    document = Document()
    image = Image.new("RGB", (240, 60), "white")
    ImageDraw.Draw(image).text((10, 20), "Batch Label", fill="black")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    document.add_picture(BytesIO(buffer.getvalue()), width=Inches(2))
    stream = BytesIO()
    document.save(stream)
    docx = stream.getvalue()

    response = client.post(
        "/api/convert/batch",
        files=[("files", ("labeled.docx", docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )

    assert response.status_code == 200
    direct_markdown = convert_docx(docx)
    with ZipFile(BytesIO(response.content)) as zip_file:
        assert zip_file.read("labeled.md").decode("utf-8") == direct_markdown
    assert "Batch" in direct_markdown


def test_batch_isolates_converter_error(monkeypatch) -> None:
    def fail_conversion(content: bytes) -> str:
        raise RuntimeError("forced converter failure")

    monkeypatch.setitem(CONVERTERS, ".docx", fail_conversion)

    archive, manifest = convert_batch(
        [("broken.docx", b"not empty"), ("working.pdf", make_pdf())]
    )

    assert manifest["succeeded"] == 1
    assert manifest["errors"] == 1
    assert [result["status"] for result in manifest["results"]] == ["error", "success"]
    assert manifest["results"][0]["detail"] == "Document could not be converted"
    with ZipFile(archive) as zip_file:
        assert "broken.md" not in zip_file.namelist()
        assert zip_file.read("working.md").decode("utf-8") == convert_pdf(make_pdf())
