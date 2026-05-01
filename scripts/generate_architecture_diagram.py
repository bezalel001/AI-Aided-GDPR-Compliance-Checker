from __future__ import annotations

from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "thesis_figures"
PNG_PATH = OUT_DIR / "system_architecture.png"
PDF_PATH = OUT_DIR / "system_architecture.pdf"


BOXES = {
    "user": (100, 140, 390, 240, "User / Privacy Officer", "#F2E9D8"),
    "frontend": (540, 140, 895, 240, "React + TypeScript\nFrontend", "#E3EEF2"),
    "api": (1045, 140, 1375, 240, "FastAPI Backend", "#E8E5F0"),
    "ingestion": (120, 475, 430, 595, "Document Ingestion\nText / PDF normalization", "#EAF2E3"),
    "chunker": (545, 475, 855, 595, "Evidence Chunker\nSections + paragraph IDs", "#F2E9D8"),
    "retrieval": (970, 475, 1285, 595, "Retrieval Service\nTop-k semantic matching", "#E1EEF0"),
    "judge": (1400, 475, 1715, 595, "Local LLM Judge\nStrict JSON verdicts", "#E8E5F0"),
    "aggregator": (1830, 475, 2140, 595, "Verdict Aggregator\nEvidence map + gap list", "#EAF2E3"),
    "report": (1830, 800, 2140, 920, "Report Generator\nHTML + Markdown", "#F2E9D8"),
    "outputs": (1400, 800, 1715, 920, "Explainable Output\nCitations + missing info", "#E3EEF2"),
    "requirements": (970, 300, 1285, 395, "Requirement Catalogue\nGDPR Articles 12-14", "#F5E7E1"),
    "database": (545, 800, 1285, 930, "Database\nDocuments, chunks, requirement versions, runs,\nretrieval traces, judgments, reports", "#E1EEF0"),
    "embedder": (970, 650, 1285, 750, "Embedding Model\nSentence-Transformer", "#F2E9D8"),
    "vector": (545, 650, 855, 750, "Vector Index\npgvector / FAISS", "#E6EFE4"),
    "ollama": (1400, 650, 1715, 750, "Ollama\nLocal LLM runtime", "#F5E7E1"),
}

ARROWS = [
    ("user", "frontend"),
    ("frontend", "api"),
    ("api", "ingestion"),
    ("api", "requirements"),
    ("ingestion", "chunker"),
    ("chunker", "retrieval"),
    ("requirements", "retrieval"),
    ("retrieval", "embedder"),
    ("vector", "retrieval"),
    ("embedder", "vector"),
    ("requirements", "judge"),
    ("retrieval", "judge"),
    ("judge", "ollama"),
    ("judge", "aggregator"),
    ("aggregator", "database"),
    ("aggregator", "report"),
    ("report", "outputs"),
    ("outputs", "api"),
    ("api", "frontend"),
    ("chunker", "database"),
    ("database", "retrieval"),
    ("database", "judge"),
]

TRACE_STEPS = [
    "GDPR / EDPB source",
    "Requirement chunk",
    "Evidence chunk",
    "LLM verdict",
    "Citation + explanation",
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial Bold.ttf" if bold else "/Library/Fonts/Arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def center(box: tuple[int, int, int, int, str, str]) -> tuple[int, int]:
    x1, y1, x2, y2, *_ = box
    return (x1 + x2) // 2, (y1 + y2) // 2


def edge_point(a: tuple[int, int, int, int, str, str], b: tuple[int, int, int, int, str, str]) -> tuple[int, int]:
    ax1, ay1, ax2, ay2, *_ = a
    bx, by = center(b)
    ax, ay = center(a)
    dx, dy = bx - ax, by - ay
    if abs(dx) > abs(dy):
        return (ax2 if dx > 0 else ax1, ay)
    return (ax, ay2 if dy > 0 else ay1)


def draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int]) -> None:
    draw.line([start, end], fill="#34424A", width=4)
    sx, sy = start
    ex, ey = end
    dx, dy = ex - sx, ey - sy
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    size = 16
    p1 = (ex, ey)
    p2 = (ex - ux * size + px * size * 0.55, ey - uy * size + py * size * 0.55)
    p3 = (ex - ux * size - px * size * 0.55, ey - uy * size - py * size * 0.55)
    draw.polygon([p1, p2, p3], fill="#34424A")


def draw_wrapped_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    title_font: ImageFont.FreeTypeFont,
    body_font: ImageFont.FreeTypeFont,
    fill: str = "#172026",
) -> None:
    x1, y1, x2, y2 = box
    lines = text.split("\n")
    wrapped: list[tuple[str, ImageFont.FreeTypeFont]] = []
    for index, line in enumerate(lines):
        current_font = title_font if index == 0 else body_font
        max_chars = max(14, int((x2 - x1) / (current_font.size * 0.55)))
        for part in wrap(line, width=max_chars) or [""]:
            wrapped.append((part, current_font))

    total_height = sum(draw.textbbox((0, 0), line, font=f)[3] + 7 for line, f in wrapped) - 7
    y = y1 + ((y2 - y1) - total_height) / 2
    for line, current_font in wrapped:
        bbox = draw.textbbox((0, 0), line, font=current_font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        draw.text((x1 + ((x2 - x1) - w) / 2, y), line, font=current_font, fill=fill)
        y += h + 7


def generate_png() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (2300, 1320), "#FAFAF7")
    draw = ImageDraw.Draw(image)
    title_font = font(42, bold=True)
    subtitle_font = font(24)
    box_title_font = font(25, bold=True)
    box_body_font = font(21)
    small_font = font(20)

    draw.text((80, 42), "AI-Aided GDPR Transparency Checker - System Architecture", font=title_font, fill="#172026")
    draw.text(
        (80, 94),
        "Local-first retrieval and judging pipeline with explicit traceability from legal source to cited verdict.",
        font=subtitle_font,
        fill="#4B5B63",
    )

    for src, dst in ARROWS:
        start = edge_point(BOXES[src], BOXES[dst])
        end = edge_point(BOXES[dst], BOXES[src])
        draw_arrow(draw, start, end)

    for x1, y1, x2, y2, label, fill in BOXES.values():
        draw.rounded_rectangle((x1, y1, x2, y2), radius=14, fill=fill, outline="#27343A", width=3)
        draw_wrapped_text(draw, (x1 + 18, y1 + 12, x2 - 18, y2 - 12), label, box_title_font, box_body_font)

    trace_x, trace_y, trace_w, trace_h = 120, 1120, 2060, 120
    draw.rounded_rectangle((trace_x, trace_y, trace_x + trace_w, trace_y + trace_h), radius=16, fill="#FFFFFF", outline="#9AA7AD", width=2)
    draw.text((trace_x + 26, trace_y + 20), "Traceability chain", font=font(25, bold=True), fill="#172026")
    step_x = trace_x + 28
    step_y = trace_y + 68
    for index, step in enumerate(TRACE_STEPS):
        draw.rounded_rectangle((step_x, step_y, step_x + 320, step_y + 36), radius=8, fill="#EEF1F2", outline="#C5CED3", width=1)
        draw.text((step_x + 12, step_y + 7), step, font=small_font, fill="#172026")
        if index < len(TRACE_STEPS) - 1:
            draw_arrow(draw, (step_x + 320, step_y + 18), (step_x + 365, step_y + 18))
        step_x += 410

    image.save(PNG_PATH, quality=95)


def pdf_color(hex_value: str) -> colors.Color:
    value = hex_value.lstrip("#")
    return colors.Color(int(value[0:2], 16) / 255, int(value[2:4], 16) / 255, int(value[4:6], 16) / 255)


def generate_pdf() -> None:
    width, height = landscape(A4)
    scale = min(width / 2300, height / 1320)
    c = canvas.Canvas(str(PDF_PATH), pagesize=(width, height))

    def xy(x: float, y: float) -> tuple[float, float]:
        return x * scale, height - y * scale

    def rect_coords(x1: int, y1: int, x2: int, y2: int) -> tuple[float, float, float, float]:
        px1, py1 = xy(x1, y2)
        px2, py2 = xy(x2, y1)
        return px1, py1, px2 - px1, py2 - py1

    def line(start: tuple[int, int], end: tuple[int, int]) -> None:
        sx, sy = xy(*start)
        ex, ey = xy(*end)
        c.setStrokeColor(pdf_color("#34424A"))
        c.setLineWidth(1.4)
        c.line(sx, sy, ex, ey)
        dx, dy = ex - sx, ey - sy
        length = max((dx * dx + dy * dy) ** 0.5, 1)
        ux, uy = dx / length, dy / length
        px, py = -uy, ux
        size = 5
        c.setFillColor(pdf_color("#34424A"))
        path = c.beginPath()
        path.moveTo(ex, ey)
        path.lineTo(ex - ux * size + px * size * 0.55, ey - uy * size + py * size * 0.55)
        path.lineTo(ex - ux * size - px * size * 0.55, ey - uy * size - py * size * 0.55)
        path.close()
        c.drawPath(path, stroke=0, fill=1)

    c.setFillColor(pdf_color("#FAFAF7"))
    c.rect(0, 0, width, height, fill=1, stroke=0)
    c.setFillColor(pdf_color("#172026"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(*xy(80, 68), "AI-Aided GDPR Transparency Checker - System Architecture")
    c.setFillColor(pdf_color("#4B5B63"))
    c.setFont("Helvetica", 9.5)
    c.drawString(*xy(80, 104), "Local-first retrieval and judging pipeline with explicit traceability from legal source to cited verdict.")

    for src, dst in ARROWS:
        line(edge_point(BOXES[src], BOXES[dst]), edge_point(BOXES[dst], BOXES[src]))

    for x1, y1, x2, y2, label, fill in BOXES.values():
        px, py, w, h = rect_coords(x1, y1, x2, y2)
        c.setFillColor(pdf_color(fill))
        c.setStrokeColor(pdf_color("#27343A"))
        c.setLineWidth(0.9)
        c.roundRect(px, py, w, h, 4.5, fill=1, stroke=1)
        lines = label.split("\n")
        line_height = 9
        total = len(lines) * line_height
        ty = py + h / 2 + total / 2 - 7
        for index, text in enumerate(lines):
            c.setFillColor(pdf_color("#172026"))
            c.setFont("Helvetica-Bold" if index == 0 else "Helvetica", 8.5 if index == 0 else 7.6)
            c.drawCentredString(px + w / 2, ty, text)
            ty -= line_height

    px, py, w, h = rect_coords(120, 1120, 2180, 1240)
    c.setFillColor(colors.white)
    c.setStrokeColor(pdf_color("#9AA7AD"))
    c.roundRect(px, py, w, h, 5, fill=1, stroke=1)
    c.setFillColor(pdf_color("#172026"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(px + 10, py + h - 18, "Traceability chain")
    step_x = 148
    for index, step in enumerate(TRACE_STEPS):
        sx, sy, sw, sh = rect_coords(step_x, 1188, step_x + 320, 1224)
        c.setFillColor(pdf_color("#EEF1F2"))
        c.setStrokeColor(pdf_color("#C5CED3"))
        c.roundRect(sx, sy, sw, sh, 2.8, fill=1, stroke=1)
        c.setFillColor(pdf_color("#172026"))
        c.setFont("Helvetica", 7.3)
        c.drawCentredString(sx + sw / 2, sy + sh / 2 - 2.5, step)
        if index < len(TRACE_STEPS) - 1:
            line((step_x + 320, 1206), (step_x + 365, 1206))
        step_x += 410

    c.showPage()
    c.save()


if __name__ == "__main__":
    generate_png()
    generate_pdf()
    print(PNG_PATH)
    print(PDF_PATH)
