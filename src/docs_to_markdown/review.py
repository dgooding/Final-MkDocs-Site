from dataclasses import dataclass
from html import escape

from docx.document import Document
from docx.table import Table

from .renderer import renderer


@dataclass
class ConversionReview:
    word_preview: str = ""
    styled_headings: int = 0
    tables: int = 0
    pages: int = 0
    likely_scans: int = 0
    pages_with_ocr_text: int = 0
    image_notes: int = 0
    fallback: bool = False
    output_headings: int = 0
    output_tables: int = 0

    def read_word_body(self, document: Document) -> None:
        # Only emit fixed elements and escaped text, never document markup or links.
        blocks = []
        for block in document.iter_inner_content():
            if isinstance(block, Table):
                self.tables += 1
                blocks.append("<table>")
                for row in block.rows:
                    cells = "".join(f"<td>{escape(cell.text)}</td>" for cell in row.cells)
                    blocks.append(f"<tr>{cells}</tr>")
                blocks.append("</table>")
            elif block.text.strip():
                style = block.style.name or ""
                text = escape(block.text)
                if style.startswith("Heading "):
                    self.styled_headings += 1
                    blocks.append(f"<h3>{text}</h3>")
                elif style.startswith("List Bullet"):
                    blocks.append(f"<p>&bull; {text}</p>")
                else:
                    blocks.append(f"<p>{text}</p>")
        self.word_preview = "".join(blocks)

    def read_output(self, markdown: str) -> None:
        for token in renderer.parse(markdown):
            if token.type == "heading_open":
                self.output_headings += 1
            elif token.type == "table_open":
                self.output_tables += 1
