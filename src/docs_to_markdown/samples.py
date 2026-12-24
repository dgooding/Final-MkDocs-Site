"""Generated examples for the local studio. No files are read or written."""

from io import BytesIO

from docx import Document
from docx.oxml import OxmlElement
from PIL import Image, ImageDraw, ImageFont


def night_sky() -> bytes:
    document = Document()
    document.add_heading("Night sky journal", level=1)
    intro = document.add_paragraph("The first stars appeared above ")
    intro.add_run("Crescent Lake").bold = True
    intro.add_run(" just after sunset.")
    document.add_heading("Tonight's highlights", level=2)
    for target in ("Saturn and its rings", "The double star in Cygnus", "A meteor over the pines"):
        document.add_paragraph(target, style="List Bullet")
    document.add_heading("Next time", level=2)
    document.add_paragraph("Bring a sketchbook and map the summer triangle.")
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def planets() -> bytes:
    document = Document()
    document.add_heading("A year on other worlds", level=1)
    document.add_paragraph("How long does it take to travel around the Sun?")
    table = document.add_table(rows=0, cols=3)
    table.style = "Table Grid"
    for values in (
        ("Planet", "Earth days", "Type"),
        ("Mercury", "88", "Rocky"),
        ("Venus", "225", "Rocky"),
        ("Earth", "365", "Rocky"),
        ("Mars", "687", "Rocky"),
        ("Jupiter", "4,333", "Gas giant"),
    ):
        row = table.add_row()
        for cell, value in zip(row.cells, values):
            cell.text = value
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    document.add_heading("Reading the table", level=2)
    document.add_paragraph("Orbital periods are approximate, rounded to whole Earth days.")
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def moon_log() -> bytes:
    page = Image.new("RGB", (900, 560), "white")
    draw = ImageDraw.Draw(page)
    draw.rectangle((0, 0, 900, 22), fill="#16162f")
    draw.ellipse((720, 70, 820, 170), fill="#48359d")
    draw.ellipse((695, 54, 792, 151), fill="white")
    for y, size, text in (
        (72, 54, "Moon observation log"),
        (165, 34, "Location: Crescent Lake"),
        (240, 34, "Phase: First quarter"),
        (315, 34, "Sky: Clear after sunset"),
        (410, 32, "The craters stood out along the shadow."),
    ):
        draw.text((58, y), text, font=ImageFont.load_default(size=size), fill="#16162f")
    stream = BytesIO()
    page.save(stream, format="PDF", resolution=216)
    return stream.getvalue()
