"""Generate fictional documents from fixed literal inputs and independent gold labels."""

import hashlib
import io
import json
import os
from importlib import resources
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

FIXTURE_PASSWORD = "synthetic-fixture-only"
PAGE_WIDTH, PAGE_HEIGHT = letter


def fixture_cases() -> list[dict]:
    """Return a fresh copy of the immutable packaged fixture declarations and labels."""
    source = resources.files("docintel").joinpath("data/cases.json").read_text()
    return json.loads(source)["cases"]


def _pdf(pages: list[list[str]]) -> bytes:
    output = io.BytesIO()
    document = canvas.Canvas(output, pagesize=letter, invariant=1, pageCompression=1)
    document.setTitle("Fictional invoice - Project 074")
    document.setAuthor("Project 100 Synthetic Document Lab")
    for page_number, lines in enumerate(pages, 1):
        document.setFillColor(HexColor("#F7F9FC"))
        document.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
        document.setFillColor(HexColor("#17324D"))
        document.roundRect(42, PAGE_HEIGHT - 112, PAGE_WIDTH - 84, 70, 10, fill=1, stroke=0)
        document.setFillColor(HexColor("#FFFFFF"))
        document.setFont("Helvetica-Bold", 19)
        document.drawString(60, PAGE_HEIGHT - 72, "DOCUMENT LAB / INVOICE")
        document.setFont("Helvetica", 10)
        document.drawString(60, PAGE_HEIGHT - 94, "Fictional evaluation document - not payable")
        y = PAGE_HEIGHT - 152
        if page_number > 1:
            document.setFillColor(HexColor("#17324D"))
            document.setFont("Helvetica-Bold", 12)
            document.drawString(54, y, "Line items continued")
            y -= 36
        for line in lines:
            is_item = line.startswith("Item:")
            is_total = line.startswith("Total:")
            is_note = line.startswith("Note:")
            font = "Helvetica-Bold" if is_total else "Courier" if is_item else "Helvetica"
            font_size = 10 if is_item or is_note else 12
            if document.stringWidth(line, font, font_size) > PAGE_WIDTH - 108:
                raise ValueError("frozen fixture line is too wide for the invoice layout")
            if y < 100:
                raise ValueError("frozen fixture page exceeds the layout boundary")
            if is_item or is_total:
                document.setFillColor(HexColor("#E4EDF5" if is_total else "#FFFFFF"))
                document.roundRect(48, y - 10, PAGE_WIDTH - 96, 29, 4, fill=1, stroke=0)
            document.setFillColor(HexColor("#536577" if is_note else "#17324D"))
            document.setFont(font, font_size)
            document.drawString(56, y, line)
            y -= 39 if is_total else 32
        document.setStrokeColor(HexColor("#CED9E4"))
        document.line(48, 70, PAGE_WIDTH - 48, 70)
        document.setFillColor(HexColor("#536577"))
        document.setFont("Helvetica", 9)
        document.drawString(48, 52, "Synthetic fixture | No personal or financial records")
        document.drawRightString(PAGE_WIDTH - 48, 52, f"Page {page_number} of {len(pages)}")
        document.showPage()
    document.save()
    return output.getvalue()


def _image_pdf(lines: list[str]) -> bytes:
    # All visible glyphs are pixels; the resulting PDF has no hidden OCR/text layer.
    image = Image.new("RGB", (1224, 1584), "#F7F9FC")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((84, 84, 1140, 224), radius=20, fill="#17324D")
    title_font = ImageFont.load_default(size=37)
    body_font = ImageFont.load_default(size=24)
    small_font = ImageFont.load_default(size=20)
    draw.text((120, 122), "DOCUMENT LAB / IMAGE INVOICE", fill="white", font=title_font)
    draw.text((120, 180), "Fictional raster fixture - no text layer", fill="white", font=small_font)
    for number, line in enumerate(lines):
        draw.text((112, 310 + number * 70), line, fill="#17324D", font=body_font)
    draw.line((96, 1444, 1128, 1444), fill="#CED9E4", width=2)
    draw.text(
        (96, 1472),
        "Synthetic image-only PDF | OCR intentionally out of scope",
        fill="#536577",
        font=small_font,
    )
    output = io.BytesIO()
    document = canvas.Canvas(output, pagesize=letter, invariant=1, pageCompression=1)
    document.setTitle("Fictional image-only invoice - Project 074")
    document.setAuthor("Project 100 Synthetic Document Lab")
    document.drawImage(ImageReader(image), 0, 0, width=PAGE_WIDTH, height=PAGE_HEIGHT)
    document.save()
    return output.getvalue()


def _contents(case: dict) -> bytes:
    kind = case["kind"]
    if kind == "text":
        return ("\n".join(case["pages"][0]) + "\n").encode("ascii")
    if kind == "pdf":
        return _pdf(case["pages"])
    if kind == "malformed_pdf":
        return b"%PDF-1.7\nDeliberately truncated fictional PDF fixture.\n"
    if kind == "encrypted_pdf":
        reader = PdfReader(io.BytesIO(_pdf(case["pages"])))
        writer = PdfWriter()
        writer.append(reader)
        writer.encrypt(FIXTURE_PASSWORD, algorithm="AES-256")
        output = io.BytesIO()
        writer.write(output)
        return output.getvalue()
    if kind == "image_pdf":
        return _image_pdf(case["pages"][0])
    if kind == "unsupported":
        return b"Synthetic document using an unsupported file extension.\n"
    if kind == "page_limit":
        return _pdf(
            [[f"Note: Fictional page {number}."] for number in range(1, case["page_count"] + 1)]
        )
    if kind == "size_limit":
        return b"x" * case["byte_count"]
    raise ValueError("unknown frozen fixture kind")


def _directory(path: Path) -> Path:
    absolute = Path(os.path.abspath(path))
    for parent in [*reversed(absolute.parents), absolute]:
        if parent.is_symlink():
            raise ValueError("fixture output paths must not contain symbolic links")
    if absolute.exists() and (not absolute.is_dir() or any(absolute.iterdir())):
        raise ValueError("fixture output directory must be new or empty")
    return absolute


def generate_fixtures(directory: Path) -> list[dict]:
    """Create fresh fixtures without opening or replacing any existing source document."""
    directory = _directory(directory)
    cases = fixture_cases()
    # Validate every filename and render all bytes before creating output files.
    rendered = []
    names = set()
    for case in cases:
        name = case["filename"]
        if Path(name).name != name or name in names or not name:
            raise ValueError("fixture filename must be unique and confined to its directory")
        names.add(name)
        rendered.append((case, _contents(case)))
    directory.mkdir(parents=True, exist_ok=True)
    results = []
    for case, content in rendered:
        path = directory / case["filename"]
        with path.open("xb") as handle:
            handle.write(content)
        results.append(
            {
                "id": case["id"],
                "file": str(path),
                "expected_status": case["expected_status"],
                "expected_fields": case["expected_fields"],
                "expected_items": case["expected_items"],
                "source_sha256": hashlib.sha256(content).hexdigest(),
            }
        )
    return results
