import hashlib
import hmac
import json
import secrets
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import TypedDict
from uuid import uuid4
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

from markitdown import MarkItDownException

from .converter import convert_docx
from .pdf_converter import convert_pdf


CONVERTERS = {".docx": convert_docx, ".pdf": convert_pdf}
_BATCH_KEY = secrets.token_bytes(32)


@dataclass
class BatchResult:
    input_filename: str
    output_filename: str | None
    status: str
    duration_ms: float | None = None
    markdown_bytes: int | None = None
    detail: str | None = None


class BatchManifest(TypedDict):
    batch_id: str
    created_at: str
    total_files: int
    succeeded: int
    unsupported: int
    empty: int
    errors: int
    results: list[dict[str, object]]


def batch_proof(archive: bytes | memoryview, files: list[tuple[str, bytes]]) -> str:
    # Bind the exact ZIP to the successful inputs in order, without caching documents.
    proof = hmac.new(_BATCH_KEY, digestmod="sha256")
    proof.update(hashlib.sha256(archive).digest())
    for filename, content in files:
        proof.update(hashlib.sha256(filename.encode()).digest())
        proof.update(hashlib.sha256(content).digest())
    return proof.hexdigest()


def verified_outputs(
    archive: bytes, proof: str, files: list[tuple[str, bytes]]
) -> list[tuple[str, bytes, str]]:
    if not hmac.compare_digest(proof.encode(), batch_proof(archive, files).encode()):
        raise ValueError("Batch does not match this conversion. Convert the files again before publishing.")
    # Only read archives produced by this process. convert_batch writes the manifest last.
    with ZipFile(BytesIO(archive)) as saved:
        return [
            (filename, content, saved.read(entry).decode("utf-8"))
            for (filename, content), entry in zip(files, saved.infolist()[:-1], strict=True)
        ]


def _output_filename(filename: str, used_names: set[str]) -> str:
    stem = Path(filename).stem or "document"
    candidate = f"{stem}.md"
    suffix = 2
    while candidate.casefold() in used_names:
        candidate = f"{stem}-{suffix}.md"
        suffix += 1
    used_names.add(candidate.casefold())
    return candidate


def convert_batch_file(filename: str, content: bytes) -> tuple[BatchResult, str | None]:
    extension = Path(filename).suffix.lower()
    if extension not in CONVERTERS:
        return BatchResult(filename, None, "unsupported", detail="Only DOCX and PDF files are supported"), None
    if not content:
        return BatchResult(filename, None, "empty", detail="Document cannot be empty"), None

    started = time.perf_counter()
    try:
        markdown = CONVERTERS[extension](content)
    except (BadZipFile, LookupError, MarkItDownException, OSError, RuntimeError, SyntaxError, ValueError):
        return BatchResult(filename, None, "error", detail="Document could not be converted"), None
    if not markdown.strip():
        return BatchResult(filename, None, "error", detail="No Markdown could be extracted"), None

    duration_ms = round((time.perf_counter() - started) * 1000, 1)
    return BatchResult(filename, None, "success", duration_ms, len(markdown.encode("utf-8"))), markdown


def convert_batch(files: list[tuple[str, bytes]]) -> tuple[BytesIO, BatchManifest]:
    results: list[BatchResult] = []
    outputs: list[tuple[str, str]] = []
    used_names: set[str] = set()

    for filename, content in files:
        result, markdown = convert_batch_file(filename, content)
        if markdown is not None:
            result.output_filename = _output_filename(filename, used_names)
            outputs.append((result.output_filename, markdown))
        results.append(result)

    counts = {status: sum(result.status == status for result in results) for status in ("success", "unsupported", "empty", "error")}
    manifest: BatchManifest = {
        "batch_id": uuid4().hex[:12],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_files": len(results),
        "succeeded": counts["success"],
        "unsupported": counts["unsupported"],
        "empty": counts["empty"],
        "errors": counts["error"],
        "results": [asdict(result) for result in results],
    }

    archive = BytesIO()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zip_file:
        for output_filename, markdown in outputs:
            zip_file.writestr(output_filename, markdown)
        zip_file.writestr("manifest.json", json.dumps(manifest, indent=2))
    archive.seek(0)
    return archive, manifest