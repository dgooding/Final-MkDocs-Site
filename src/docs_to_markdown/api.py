import json
import logging
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path

import pypdfium2 as pdfium
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, RedirectResponse, Response, StreamingResponse
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.requests import Request

from . import samples
from .batch_converter import batch_proof, convert_batch, convert_batch_file, verified_outputs
from .converter import convert_docx
from .mkdocs_publish import (
    MKDOCS_OUTPUT_ROOT,
    build_mkdocs_site,
    delete_published_documents,
    list_published_documents,
    publish_to_mkdocs,
)
from .pdf_converter import convert_pdf
from .renderer import render_markdown
from .review import ConversionReview


app = FastAPI(title="Documents to Markdown")
STATIC_DIR = Path(__file__).with_name("static")
MAX_BATCH_FILES = 25
MAX_UPLOAD_BYTES = 100 * 1024 * 1024
MAX_BATCH_BYTES = MAX_UPLOAD_BYTES
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class LargeUploadRoute(APIRoute):
    def get_route_handler(self):
        original_route_handler = super().get_route_handler()

        async def route_handler(request: Request):
            if request.headers.get("content-type", "").startswith("multipart/form-data"):
                await request.form(max_part_size=MAX_UPLOAD_BYTES)
            return await original_route_handler(request)

        return route_handler


app.router.route_class = LargeUploadRoute


def _mount_library_assets() -> None:
    if not MKDOCS_OUTPUT_ROOT.is_dir():
        return
    mounted = {route.name for route in app.routes}
    if "mkdocs" not in mounted:
        app.mount("/mkdocs", StaticFiles(directory=MKDOCS_OUTPUT_ROOT, html=True), name="mkdocs")
    for directory in MKDOCS_OUTPUT_ROOT.iterdir():
        route_name = f"library-{directory.name}"
        if directory.is_dir() and route_name not in mounted:
            app.mount(f"/{directory.name}", StaticFiles(directory=directory, html=True), name=route_name)


@app.on_event("startup")
async def build_search_site() -> None:
    # The library site is already built into the image; a runtime rebuild is a
    # best-effort refresh and must never prevent startup (e.g. a read-only
    # container filesystem would make the rebuild raise). Always mount whatever
    # site is present so the app comes up and stays healthy.
    try:
        build_mkdocs_site()
    except Exception:
        logging.getLogger(__name__).warning(
            "MkDocs site rebuild skipped at startup; serving the pre-built site.",
            exc_info=True,
        )
    _mount_library_assets()


@app.get("/health")
@app.get("/healthz")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=FileResponse)
async def upload_page() -> FileResponse:
    library_home = MKDOCS_OUTPUT_ROOT / "index.html"
    return FileResponse(library_home if library_home.is_file() else STATIC_DIR / "index.html")


@app.get("/converter", response_class=RedirectResponse, status_code=307)
@app.get("/converter/", response_class=RedirectResponse, status_code=307)
async def converter_page() -> RedirectResponse:
    # MkDocs generates relative navigation links based on the page's nested URL.
    themed_converter = MKDOCS_OUTPUT_ROOT / "contributor-resources" / "converter" / "index.html"
    return RedirectResponse("/contributor-resources/converter/" if themed_converter.is_file() else "/app/converter")


@app.get("/app/converter", response_class=FileResponse)
async def standalone_converter_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/batch", response_class=RedirectResponse, status_code=307)
@app.get("/batch/", response_class=RedirectResponse, status_code=307)
async def batch_page() -> RedirectResponse:
    themed_batch = MKDOCS_OUTPUT_ROOT / "contributor-resources" / "batch" / "index.html"
    return RedirectResponse("/contributor-resources/batch/" if themed_batch.is_file() else "/app/batch")


@app.get("/app/batch", response_class=FileResponse)
async def standalone_batch_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "batch.html")


class PreviewRequest(BaseModel):
    markdown: str


class DeletePublishedRequest(BaseModel):
    filenames: list[str]


@app.post("/api/render")
async def render_preview(request: PreviewRequest) -> dict[str, str]:
    return {"html": render_markdown(request.markdown)}


def _sample_file(filename: str, content: bytes) -> Response:
    return Response(
        content,
        media_type="application/pdf" if filename.endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/sample.docx")
def sample_document() -> Response:
    return _sample_file("night-sky.docx", samples.night_sky())


@app.get("/api/planets.docx")
def sample_table() -> Response:
    return _sample_file("planets.docx", samples.planets())


@app.get("/api/moon-log.pdf")
def sample_scan() -> Response:
    return _sample_file("moon-log.pdf", samples.moon_log())


@app.post("/api/pdf-page")
async def pdf_page(page: int, file: UploadFile = File(...)) -> Response:
    if Path(file.filename or "").suffix.lower() != ".pdf":
        raise HTTPException(status_code=415, detail="Choose a PDF to preview")
    content = await file.read()
    try:
        with pdfium.PdfDocument(content) as document:
            if not 1 <= page <= len(document):
                raise HTTPException(status_code=404, detail="Page not found")
            source = document[page - 1]
            size = max(source.get_size())
            if size <= 0:
                raise HTTPException(status_code=422, detail="Invalid page size")
            bitmap = source.render(scale=min(2, 1600 / size))
            output = BytesIO()
            bitmap.to_pil().save(output, format="PNG")
    except (pdfium.PdfiumError, ValueError, OSError) as error:
        raise HTTPException(status_code=422, detail="Could not render this PDF page") from error
    return Response(output.getvalue(), media_type="image/png", headers={"Cache-Control": "no-store"})


@app.post("/api/convert")
async def convert(file: UploadFile = File(...), review: bool = False) -> dict[str, object]:
    filename = file.filename or ""
    extension = Path(filename).suffix.lower()
    converters = {".docx": convert_docx, ".pdf": convert_pdf}
    if extension not in converters:
        raise HTTPException(status_code=415, detail="Only DOCX and PDF files are supported")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Document cannot be empty")

    report = ConversionReview() if review else None
    try:
        converter = converters[extension]
        markdown = converter(content, review=report) if report else converter(content)
    except Exception as error:
        raise HTTPException(status_code=422, detail="Document could not be converted") from error

    result: dict[str, object] = {"filename": f"{Path(filename).stem}.md", "markdown": markdown}
    if report:
        report.read_output(markdown)
        result["review"] = report
    return result


@app.post("/api/publish")
async def publish(file: UploadFile = File(...), markdown: str = Form(...)) -> dict[str, str]:
    # Test-only: publishes a conversion + its source file into the local mkdocs-site search sandbox.
    content = await file.read()
    try:
        result = publish_to_mkdocs(file.filename or "document", content, markdown)
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    try:
        build_mkdocs_site()
    except ModuleNotFoundError as error:
        raise HTTPException(status_code=503, detail="MkDocs is not installed; install the site extra") from error
    return result


async def _read_batch(files: list[UploadFile]) -> list[tuple[str, bytes]]:
    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(status_code=400, detail=f"A batch can contain at most {MAX_BATCH_FILES} files")

    inputs = []
    total_bytes = 0
    for index, file in enumerate(files, start=1):
        content = await file.read(MAX_BATCH_BYTES - total_bytes + 1)
        total_bytes += len(content)
        if total_bytes > MAX_BATCH_BYTES:
            raise HTTPException(status_code=413, detail="Batch size cannot exceed 100 MB")
        inputs.append((file.filename or f"document-{index}", content))
    return inputs


@app.post("/api/convert/batch")
async def convert_files(files: list[UploadFile] = File(...)) -> StreamingResponse:
    inputs = await _read_batch(files)
    archive, manifest = convert_batch(inputs)
    filename = f"markdown-batch-{manifest['batch_id']}.zip"
    # Match by upload order, not filename. Keep names and other unbounded fields inside the ZIP.
    results = [{"status": item["status"], "detail": item["detail"]} for item in manifest["results"]]
    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "X-Batch-Results": json.dumps(results, separators=(",", ":")),
    }
    successful = [pair for pair, item in zip(inputs, results, strict=True) if item["status"] == "success"]
    if successful and archive.getbuffer().nbytes <= MAX_BATCH_BYTES:
        headers["X-Batch-Proof"] = batch_proof(archive.getbuffer(), successful)
    return StreamingResponse(
        iter(lambda: archive.read(64 * 1024), b""),
        media_type="application/zip",
        headers=headers,
    )


@app.post("/api/publish/batch")
async def publish_batch(
    files: list[UploadFile] = File(...),
    archive: UploadFile | None = File(None),
    proof: str | None = Form(None),
) -> dict[str, object]:
    inputs = await _read_batch(files)
    if archive is not None or proof is not None:
        if archive is None or not proof:
            raise HTTPException(status_code=400, detail="Both the converted ZIP and batch proof are required")
        payload = await archive.read(MAX_BATCH_BYTES + 1)
        if len(payload) > MAX_BATCH_BYTES:
            raise HTTPException(status_code=413, detail="Converted ZIP cannot exceed 100 MB")
        try:
            prepared = verified_outputs(payload, proof, inputs)
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
    else:
        prepared = _prepare_batch(inputs)
    return _publish_prepared(prepared)


def _prepare_batch(inputs: list[tuple[str, bytes]]) -> list[tuple[str, bytes, str]]:
    prepared: list[tuple[str, bytes, str]] = []
    for filename, content in inputs:
        result, markdown = convert_batch_file(filename, content)
        if markdown is None:
            code = {"empty": 400, "unsupported": 415, "error": 422}[result.status]
            raise HTTPException(status_code=code, detail=f"{result.detail}: {filename}")
        prepared.append((filename, content, markdown))
    return prepared


def _publish_prepared(prepared: list[tuple[str, bytes, str]]) -> dict[str, object]:
    published: list[dict[str, str]] = []
    try:
        with ExitStack() as rollback:
            filenames: list[str] = []
            rollback.callback(delete_published_documents, filenames)
            for filename, content, markdown in prepared:
                document = publish_to_mkdocs(filename, content, markdown)
                filenames.append(document["markdown_file"])
                published.append(document)
            build_mkdocs_site()
            rollback.pop_all()
    except ModuleNotFoundError as error:
        raise HTTPException(status_code=503, detail="MkDocs is not installed; install the site extra") from error
    except OSError as error:
        raise HTTPException(status_code=503, detail="Could not write the batch to the document library") from error
    return {"published": published, "count": len(published)}


@app.get("/api/published")
async def published_documents() -> dict[str, object]:
    documents = list_published_documents()
    return {"documents": documents, "count": len(documents)}


@app.post("/api/published/delete")
async def delete_published(request: DeletePublishedRequest) -> dict[str, object]:
    if not request.filenames:
        raise HTTPException(status_code=400, detail="Select at least one document")
    try:
        removed = delete_published_documents(request.filenames)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    documents = list_published_documents()
    return {"removed": removed, "documents": documents, "count": len(documents)}


# Keep API and standalone page routes above the library mounts; MkDocs uses root-relative assets.
_mount_library_assets()