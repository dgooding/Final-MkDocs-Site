import json
from pathlib import Path

from fastapi.testclient import TestClient

from docs_to_markdown.api import app
from docs_to_markdown.mkdocs_publish import (
    _safe_stem,
    delete_published_documents,
    list_published_documents,
    publish_to_mkdocs,
)


client = TestClient(app)


def test_publish_writes_markdown_and_backup_into_site(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)

    result = publish_to_mkdocs("Report v1.docx", b"fake docx bytes", "# Report\n\nBody text.", site_root=tmp_path)

    markdown_path = tmp_path / "docs" / "markdown" / result["markdown_file"]
    backup_path = tmp_path / "docs" / "backups" / result["backup_file"]
    assert markdown_path.read_text(encoding="utf-8") == "# Report\n\nBody text."
    assert backup_path.read_bytes() == b"fake docx bytes"
    assert result["backup_file"].endswith(".docx")
    assert "Report_v1" in result["slug"]


def test_publish_appends_index_links(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)

    first = publish_to_mkdocs("a.pdf", b"one", "# A", site_root=tmp_path)
    second = publish_to_mkdocs("b.pdf", b"two", "# B", site_root=tmp_path)

    markdown_index = (tmp_path / "docs" / "markdown" / "index.md").read_text(encoding="utf-8")
    backups_index = (tmp_path / "docs" / "backups" / "index.md").read_text(encoding="utf-8")
    assert first["markdown_file"] in markdown_index
    assert second["markdown_file"] in markdown_index
    assert first["backup_file"] in backups_index
    assert second["backup_file"] in backups_index


def test_library_titles_and_dates_do_not_depend_on_file_modification_time(tmp_path: Path) -> None:
    library = tmp_path / "docs" / "markdown"
    library.mkdir(parents=True)
    (library / "M-42_Orion_Nebula-20261223T203000123456Z.md").write_text("# Orion", encoding="utf-8")
    (library / "Old_guide-v2.md").write_text("# Legacy", encoding="utf-8")

    entries = list_published_documents(site_root=tmp_path)
    assert {entry["title"]: entry["published_at"] for entry in entries} == {
        "M-42 Orion Nebula": "2026-12-23T20:30:00.123456+00:00",
        "Old guide-v2": "",
    }


def test_publish_separates_appended_links_from_index_text(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)
    (tmp_path / "docs" / "markdown" / "index.md").write_text("# Documents\n\nSummary.", encoding="utf-8")

    result = publish_to_mkdocs("report.pdf", b"pdf", "# Report", site_root=tmp_path)

    index = (tmp_path / "docs" / "markdown" / "index.md").read_text(encoding="utf-8")
    assert f"Summary.\n\n- [{result['slug']}]" in index


def test_publish_inserts_into_existing_list_before_trailing_page_content(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)
    index_path = tmp_path / "docs" / "markdown" / "index.md"
    index_path.write_text(
        "# Documents\n\n"
        "- [existing-doc](existing-doc.md)\n\n"
        "<aside class=\"future-enhancements\">\n"
        "<a href=\"../future-enhancements/\">View the enhancement notes</a>\n"
        "</aside>\n",
        encoding="utf-8",
    )

    result = publish_to_mkdocs("second.pdf", b"two", "# Second", site_root=tmp_path)

    lines = index_path.read_text(encoding="utf-8").splitlines()
    list_lines = [line for line in lines if line.startswith("- [")]
    assert list_lines == [f"- [existing-doc](existing-doc.md)", f"- [{result['slug']}]({result['markdown_file']})"]
    aside_index = lines.index("<aside class=\"future-enhancements\">")
    assert lines.index(f"- [{result['slug']}]({result['markdown_file']})") < aside_index



def test_delete_published_documents_removes_markdown_backup_and_links(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)
    result = publish_to_mkdocs("report.pdf", b"pdf", "# Report", site_root=tmp_path)

    assert delete_published_documents([result["markdown_file"]], site_root=tmp_path) == 1
    assert not (tmp_path / "docs" / "markdown" / result["markdown_file"]).exists()
    assert not (tmp_path / "docs" / "backups" / result["backup_file"]).exists()
    assert result["markdown_file"] not in (tmp_path / "docs" / "markdown" / "index.md").read_text(encoding="utf-8")
    assert list_published_documents(site_root=tmp_path) == []


def test_delete_removes_generated_page_backup_and_search_records(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)
    result = publish_to_mkdocs("report.pdf", b"pdf", "# Report", site_root=tmp_path)
    generated_page = tmp_path / "site" / "markdown" / result["slug"]
    generated_page.mkdir(parents=True)
    (generated_page / "index.html").write_text("Report", encoding="utf-8")
    generated_backup = tmp_path / "site" / "backups" / result["backup_file"]
    generated_backup.parent.mkdir(parents=True)
    generated_backup.write_bytes(b"pdf")
    search_index = tmp_path / "site" / "search" / "search_index.json"
    search_index.parent.mkdir(parents=True)
    search_index.write_text(
        json.dumps(
            {
                "config": {"lang": ["en"]},
                "docs": [
                    {"location": f"markdown/{result['slug']}/", "title": "Report", "text": "Body"},
                    {"location": "future-enhancements/", "title": "Future", "text": "Ideas"},
                ],
            }
        ),
        encoding="utf-8",
    )

    assert delete_published_documents([result["markdown_file"]], site_root=tmp_path) == 1

    assert not generated_page.exists()
    assert not generated_backup.exists()
    remaining_search_records = json.loads(search_index.read_text(encoding="utf-8"))["docs"]
    assert [record["location"] for record in remaining_search_records] == ["future-enhancements/"]


def test_delete_rejects_path_escape(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)

    try:
        delete_published_documents(["../outside.md"], site_root=tmp_path)
    except ValueError as error:
        assert "published document" in str(error)
    else:
        raise AssertionError("Expected path escape to be rejected")


def test_delete_accepts_original_backup_filename(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)
    result = publish_to_mkdocs("report.pdf", b"pdf", "# Report", site_root=tmp_path)

    assert delete_published_documents([result["backup_file"]], site_root=tmp_path) == 1
    assert not (tmp_path / "docs" / "markdown" / result["markdown_file"]).exists()


def test_publish_rejects_unsupported_extension(tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)

    try:
        publish_to_mkdocs("notes.txt", b"data", "# Notes", site_root=tmp_path)
    except ValueError as error:
        assert "Only DOCX and PDF" in str(error)
    else:
        raise AssertionError("Expected unsupported extension to be rejected")


def test_publish_rejects_missing_site_root(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"

    try:
        publish_to_mkdocs("a.pdf", b"one", "# A", site_root=missing)
    except FileNotFoundError as error:
        assert "mkdocs-site" in str(error)
    else:
        raise AssertionError("Expected missing site root to be rejected")


def test_safe_stem_strips_unsafe_characters() -> None:
    assert _safe_stem("../../evil name!.docx") == "evil_name"
    assert _safe_stem("") == "document"


def test_api_publish_endpoint_writes_files(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)

    import docs_to_markdown.mkdocs_publish as mkdocs_publish

    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)
    markdown = "# Proof\n\n| Name | Status |\n| --- | --- |\n| Sample | Edited |\n"

    response = client.post(
        "/api/publish",
        files={"file": ("proof.docx", b"docx bytes", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"markdown": markdown.replace("\n", "\r\n")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["backup_file"].endswith(".docx")
    assert (tmp_path / "docs" / "markdown" / body["markdown_file"]).read_bytes() == markdown.encode("utf-8")
    assert (tmp_path / "docs" / "backups" / body["backup_file"]).read_bytes() == b"docx bytes"


def test_api_publish_rejects_unsupported_extension(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)

    import docs_to_markdown.mkdocs_publish as mkdocs_publish

    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)

    response = client.post(
        "/api/publish",
        files={"file": ("notes.txt", b"data", "text/plain")},
        data={"markdown": "# Notes"},
    )

    assert response.status_code == 400


def test_api_lists_and_deletes_without_rebuilding(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / "docs" / "markdown").mkdir(parents=True)
    (tmp_path / "docs" / "backups").mkdir(parents=True)
    result = publish_to_mkdocs("report.pdf", b"pdf", "# Report", site_root=tmp_path)

    import docs_to_markdown.mkdocs_publish as mkdocs_publish

    monkeypatch.setattr(mkdocs_publish, "MKDOCS_SITE_ROOT", tmp_path)
    monkeypatch.setattr(
        "docs_to_markdown.api.build_mkdocs_site",
        lambda: (_ for _ in ()).throw(AssertionError("Delete must not rebuild MkDocs")),
    )

    listing = client.get("/api/published")
    response = client.post("/api/published/delete", json={"filenames": [result["markdown_file"]]})

    assert listing.status_code == 200
    assert listing.json()["documents"][0]["backup_file"] == result["backup_file"]
    assert response.status_code == 200
    assert response.json() == {"removed": 1, "documents": [], "count": 0}
