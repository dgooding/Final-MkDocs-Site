"""Test-only bridge that publishes conversions into the local mkdocs-site/ search sandbox.

This intentionally breaks the app's stateless/no-persistence design and exists solely to
validate MkDocs full-text search against OCR'd Markdown output during the pilot. To fully
retract this feature: delete this module, the `/api/publish` route in api.py, the
"Publish to search site" UI in static/index.html + app.js, and the mkdocs-site/ folder.
"""

import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock

MKDOCS_SITE_ROOT = Path(__file__).resolve().parents[1] / "mkdocs-site"
MKDOCS_OUTPUT_ROOT = MKDOCS_SITE_ROOT / "site"

_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
_ALLOWED_EXTENSIONS = {".docx", ".pdf"}
_PUBLICATION_STAMP = "%Y%m%dT%H%M%S%fZ"
_LIBRARY_LOCK = RLock()


def _safe_stem(filename: str) -> str:
    stem = Path(filename).stem or "document"
    cleaned = _UNSAFE_CHARS.sub("_", stem).strip("._") or "document"
    return cleaned[:80]


_INDEX_LINK_LINE = re.compile(r"^- \[.*\]\(.*\)\s*$")


def _append_index_link(index_path: Path, target_name: str, label: str) -> None:
    index_path.parent.mkdir(parents=True, exist_ok=True)
    new_line = f"- [{label}]({target_name})"

    if not index_path.is_file():
        index_path.write_text(f"# Published\n\n{new_line}\n", encoding="utf-8")
        return

    lines = index_path.read_text(encoding="utf-8").splitlines()
    insert_at = None
    in_block = False
    for position, line in enumerate(lines):
        if _INDEX_LINK_LINE.match(line):
            in_block = True
            insert_at = position + 1
        elif in_block:
            break

    if insert_at is not None:
        # Keep new entries inside the first document list; later page content (asides, links) must not split it.
        lines.insert(insert_at, new_line)
        index_path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
        return

    text = index_path.read_text(encoding="utf-8")
    if not text.endswith("\n\n"):
        text += "\n" if text.endswith("\n") else "\n\n"
    index_path.write_text(f"{text}{new_line}\n", encoding="utf-8")


def build_mkdocs_site(*, site_root: Path | None = None) -> None:
    """Build the searchable site when its optional MkDocs dependency is available."""
    root = site_root or MKDOCS_SITE_ROOT
    config_path = root / "mkdocs.yml"
    if not config_path.is_file():
        return

    from mkdocs.commands.build import build
    from mkdocs.config import load_config

    build(load_config(config_file=str(config_path)))


def publish_to_mkdocs(filename: str, content: bytes, markdown: str, *, site_root: Path | None = None) -> dict[str, str]:
    """Write the converted Markdown and the original file into the search sandbox."""
    root = site_root or MKDOCS_SITE_ROOT
    if not root.is_dir():
        raise FileNotFoundError("mkdocs-site is not present; publish is unavailable")

    extension = Path(filename).suffix.lower()
    if extension not in _ALLOWED_EXTENSIONS:
        raise ValueError("Only DOCX and PDF backups can be published")
    if not content or not markdown.strip():
        raise ValueError("Both the original file and converted Markdown are required")

    markdown_dir = root / "docs" / "markdown"
    backups_dir = root / "docs" / "backups"
    markdown_dir.mkdir(parents=True, exist_ok=True)
    backups_dir.mkdir(parents=True, exist_ok=True)

    stem = _safe_stem(filename)
    with _LIBRARY_LOCK:
        # Several same-stem files can be published within one Windows clock tick.
        timestamp = datetime.now(timezone.utc)
        while True:
            slug = f"{stem}-{timestamp.strftime(_PUBLICATION_STAMP)}"
            markdown_name = f"{slug}.md"
            if not (markdown_dir / markdown_name).exists() and not any(
                (backups_dir / f"{slug}{ext}").exists() for ext in _ALLOWED_EXTENSIONS
            ):
                break
            timestamp += timedelta(microseconds=1)

        backup_name = f"{slug}{extension}"
        try:
            # Multipart form fields use CRLF. Avoid translating those newlines a second time on Windows.
            (markdown_dir / markdown_name).write_text(markdown.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
            (backups_dir / backup_name).write_bytes(content)
            _append_index_link(markdown_dir / "index.md", markdown_name, slug)
            _append_index_link(backups_dir / "index.md", backup_name, slug)
        except OSError:
            delete_published_documents([markdown_name], site_root=root)
            raise

    return {"slug": slug, "markdown_file": markdown_name, "backup_file": backup_name}


def _publication_details(slug: str) -> tuple[str, str]:
    name, _, stamp = slug.rpartition("-")
    try:
        published = datetime.strptime(stamp, _PUBLICATION_STAMP)
    except ValueError:
        # Older imports have no publication timestamp. File modification time is not a publication date.
        return slug.replace("_", " "), ""
    return name.replace("_", " "), published.replace(tzinfo=timezone.utc).isoformat()


def list_published_documents(*, site_root: Path | None = None) -> list[dict[str, str]]:
    """Return the current library from its authoritative source files."""
    root = site_root or MKDOCS_SITE_ROOT
    markdown_dir = root / "docs" / "markdown"
    backups_dir = root / "docs" / "backups"
    documents: list[dict[str, str]] = []
    for markdown_path in sorted(markdown_dir.glob("*.md"), key=lambda path: path.name.casefold()):
        if markdown_path.name == "index.md":
            continue
        title, published_at = _publication_details(markdown_path.stem)
        backup = next(
            (candidate for candidate in backups_dir.glob(f"{markdown_path.stem}.*") if candidate.suffix.lower() in _ALLOWED_EXTENSIONS),
            None,
        )
        documents.append(
            {
                "slug": markdown_path.stem,
                "title": title,
                "published_at": published_at,
                "markdown_file": markdown_path.name,
                "markdown_url": f"/markdown/{markdown_path.stem}/",
                "backup_file": backup.name if backup else "",
                "backup_url": f"/backups/{backup.name}" if backup else "",
            }
        )
    return documents


def delete_published_documents(filenames: list[str], *, site_root: Path | None = None) -> int:
    """Delete selected source and generated library artifacts without rebuilding the site."""
    root = site_root or MKDOCS_SITE_ROOT
    markdown_dir = (root / "docs" / "markdown").resolve()
    backups_dir = (root / "docs" / "backups").resolve()
    removed = 0
    removed_slugs: list[str] = []
    markdown_index = markdown_dir / "index.md"
    backups_index = backups_dir / "index.md"

    with _LIBRARY_LOCK:
        for filename in dict.fromkeys(filenames):
            source_path = Path(filename)
            if source_path.name != filename or source_path.suffix.lower() not in ({".md"} | _ALLOWED_EXTENSIONS) or source_path.stem == "index":
                raise ValueError("Only published document filenames can be deleted")
            slug = source_path.stem
            markdown_path = (markdown_dir / f"{slug}.md").resolve()
            if markdown_path.parent != markdown_dir:
                raise ValueError("Only published document filenames can be deleted")
            backup_candidates = [backup for backup in backups_dir.glob(f"{slug}.*") if backup.suffix.lower() in _ALLOWED_EXTENSIONS]
            if not markdown_path.is_file() and not backup_candidates:
                continue
            if markdown_path.is_file():
                markdown_path.unlink()
            for backup in backup_candidates:
                backup.unlink()
            _remove_index_link(markdown_index, f"{slug}.md")
            for extension in _ALLOWED_EXTENSIONS:
                _remove_index_link(backups_index, f"{slug}{extension}")
            removed_slugs.append(slug)
            removed += 1

        _remove_generated_artifacts(root / "site", removed_slugs)

    return removed


def _remove_generated_artifacts(output_root: Path, slugs: list[str]) -> None:
    for slug in slugs:
        generated_page = output_root / "markdown" / slug
        if generated_page.is_dir():
            shutil.rmtree(generated_page)
        for extension in _ALLOWED_EXTENSIONS:
            generated_backup = output_root / "backups" / f"{slug}{extension}"
            if generated_backup.is_file():
                generated_backup.unlink()

    search_index = output_root / "search" / "search_index.json"
    if not slugs or not search_index.is_file():
        return
    payload = json.loads(search_index.read_text(encoding="utf-8"))
    removed_locations = {f"markdown/{slug}".casefold() for slug in slugs}

    def keep_record(record: object) -> bool:
        if not isinstance(record, dict):
            return True
        location = str(record.get("location", "")).split("#", 1)[0].strip("/").casefold()
        return location not in removed_locations

    documents = payload.get("docs")
    if isinstance(documents, list):
        payload["docs"] = [record for record in documents if keep_record(record)]
        temporary_index = search_index.with_suffix(".json.tmp")
        temporary_index.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        temporary_index.replace(search_index)


def _remove_index_link(index_path: Path, target_name: str) -> None:
    if not index_path.is_file():
        return
    lines = index_path.read_text(encoding="utf-8").splitlines()
    filtered = [line for line in lines if not re.search(rf"\]\({re.escape(target_name)}\)\s*$", line)]
    index_path.write_text("\n".join(filtered).rstrip() + "\n", encoding="utf-8")
