"""Run with `uv run python tests/compare_conversion.py` from src."""

from importlib.metadata import version
from io import BytesIO

from docx import Document
from markitdown import MarkItDown, StreamInfo

from docs_to_markdown import convert_docx, convert_pdf, samples
from docs_to_markdown.renderer import render_markdown
from test_docx_fidelity import block_equation, inline_fraction, save_document
from test_pdf_fidelity import make_fidelity_pdf


def equations() -> bytes:
    document = Document()
    document.add_paragraph("Ratio: ")._p.append(inline_fraction())
    body = document._element.body
    body.insert(len(body) - 1, block_equation())
    return save_document(document)


def main() -> None:
    baseline = MarkItDown(enable_plugins=False)
    cases = [
        ("Journal", ".docx", samples.night_sky(), {
            "Heading": "<h1>Night sky journal</h1>",
            "Emphasis": "<strong>Crescent Lake</strong>",
            "List item": "<li>Saturn and its rings</li>",
        }),
        ("Planets", ".docx", samples.planets(), {
            "Header cell": "<th>Planet</th>",
            "Data cell": "<td>687</td>",
        }),
        ("Equations", ".docx", equations(), {
            "Inline LaTeX": r"$\frac{a}{b}$",
            "Display LaTeX": "$$E=mc^{2}$$",
        }),
        ("Layout", ".pdf", make_fidelity_pdf(), {
            "Heading": "<h1>PDF Fidelity Guide</h1>",
            "Link target": 'href="https://example.com/guide"',
            "Data cell": "<td>Native PDF</td>",
            "Embedded image": 'src="data:image/',
        }),
    ]
    print(f"| Fixture | Check | Docs to Markdown | MarkItDown {version('markitdown')} |")
    print("| --- | --- | --- | --- |")
    for label, extension, content, checks in cases:
        convert = convert_docx if extension == ".docx" else convert_pdf
        actual = convert(content)
        reference = baseline.convert_stream(BytesIO(content), stream_info=StreamInfo(extension=extension)).text_content
        rendered = (render_markdown(actual), render_markdown(reference))
        for name, expected in checks.items():
            # LaTeX is source text; for structure compare both outputs through the same parser.
            outputs = (actual, reference) if expected.startswith("$") else rendered
            left, right = ("Yes" if expected in output else "No" for output in outputs)
            print(f"| {label} {extension} | {name} | {left} | {right} |")


if __name__ == "__main__":
    main()
