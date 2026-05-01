from __future__ import annotations

from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "thesis_figures"
PNG_PATH = OUT_DIR / "use_case_diagram.png"
PDF_PATH = OUT_DIR / "use_case_diagram.pdf"

ACTORS = {
    "privacy": (120, 190, "Privacy Officer"),
    "reviewer": (120, 520, "Legal Reviewer"),
    "researcher": (120, 850, "Researcher /\nEvaluator"),
    "maintainer": (1960, 520, "Developer /\nMaintainer"),
}

USE_CASES = {
    "submit": (520, 170, 875, 260, "Submit privacy notice"),
    "configure": (520, 315, 875, 405, "Configure analysis run"),
    "run": (520, 460, 875, 550, "Run GDPR transparency check"),
    "review": (1080, 170, 1435, 260, "Review requirement verdicts"),
    "evidence": (1080, 315, 1435, 405, "Inspect cited evidence"),
    "export": (1080, 460, 1435, 550, "Export explainable report"),
    "metadata": (1080, 720, 1435, 810, "Inspect run metadata"),
    "evaluation": (520, 790, 875, 880, "Run evaluation experiment"),
    "catalogue": (1600, 315, 1955, 405, "Manage requirement catalogue"),
    "models": (1600, 605, 1955, 695, "Configure local models"),
}

LINKS = [
    ("privacy", "submit"),
    ("privacy", "configure"),
    ("privacy", "run"),
    ("privacy", "review"),
    ("privacy", "evidence"),
    ("privacy", "export"),
    ("reviewer", "review"),
    ("reviewer", "evidence"),
    ("reviewer", "metadata"),
    ("researcher", "evaluation"),
    ("researcher", "metadata"),
    ("maintainer", "catalogue"),
    ("maintainer", "models"),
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


def actor_anchor(actor: tuple[int, int, str]) -> tuple[int, int]:
    x, y, _ = actor
    return x + 130, y + 62


def use_case_anchor(case: tuple[int, int, int, int, str], from_right: bool = False) -> tuple[int, int]:
    x1, y1, x2, y2, _ = case
    return (x2 if from_right else x1, (y1 + y2) // 2)


def draw_centered(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, text_font: ImageFont.FreeTypeFont) -> None:
    x1, y1, x2, y2 = box
    lines: list[str] = []
    max_chars = max(14, int((x2 - x1) / (text_font.size * 0.55)))
    for line in text.split("\n"):
        lines.extend(wrap(line, max_chars) or [""])
    height = sum(draw.textbbox((0, 0), line, font=text_font)[3] + 5 for line in lines) - 5
    y = y1 + ((y2 - y1) - height) / 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=text_font)
        draw.text((x1 + ((x2 - x1) - (bbox[2] - bbox[0])) / 2, y), line, font=text_font, fill="#172026")
        y += bbox[3] - bbox[1] + 5


def draw_actor(draw: ImageDraw.ImageDraw, x: int, y: int, label: str) -> None:
    line = "#27343A"
    draw.ellipse((x + 90, y, x + 140, y + 50), outline=line, width=4)
    draw.line((x + 115, y + 50, x + 115, y + 125), fill=line, width=4)
    draw.line((x + 60, y + 78, x + 170, y + 78), fill=line, width=4)
    draw.line((x + 115, y + 125, x + 70, y + 185), fill=line, width=4)
    draw.line((x + 115, y + 125, x + 160, y + 185), fill=line, width=4)
    draw_centered(draw, (x, y + 200, x + 230, y + 275), label, font(25, bold=True))


def generate_png() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (2300, 1250), "#FAFAF7")
    draw = ImageDraw.Draw(image)
    title_font = font(42, bold=True)
    body_font = font(25)

    draw.text((80, 50), "AI-Aided GDPR Transparency Checker - Use Case Diagram", font=title_font, fill="#172026")
    draw.text((80, 104), "Primary actors and thesis-relevant user goals for the prototype.", font=font(24), fill="#4B5B63")

    system = (420, 145, 1880, 1010)
    draw.rounded_rectangle(system, radius=22, fill="#FFFFFF", outline="#9AA7AD", width=3)
    draw.rounded_rectangle((445, 168, 710, 215), radius=8, fill="#FFFFFF", outline=None)
    draw.text((450, 174), "System boundary", font=font(28, bold=True), fill="#172026")

    for actor_key, case_key in LINKS:
        start = actor_anchor(ACTORS[actor_key])
        case = USE_CASES[case_key]
        end = use_case_anchor(case, from_right=actor_key == "maintainer")
        draw.line((start, end), fill="#7D8A90", width=2)

    for x1, y1, x2, y2, label in USE_CASES.values():
        draw.ellipse((x1, y1, x2, y2), fill="#E3EEF2", outline="#27343A", width=3)
        draw_centered(draw, (x1 + 28, y1 + 10, x2 - 28, y2 - 10), label, body_font)

    for actor in ACTORS.values():
        draw_actor(draw, *actor)

    image.save(PNG_PATH, quality=95)


def pdf_color(hex_value: str) -> colors.Color:
    value = hex_value.lstrip("#")
    return colors.Color(int(value[0:2], 16) / 255, int(value[2:4], 16) / 255, int(value[4:6], 16) / 255)


def generate_pdf() -> None:
    width, height = landscape(A4)
    scale = min(width / 2300, height / 1250)
    c = canvas.Canvas(str(PDF_PATH), pagesize=(width, height))

    def xy(x: float, y: float) -> tuple[float, float]:
        return x * scale, height - y * scale

    def ellipse(box: tuple[int, int, int, int], fill: str, stroke: str = "#27343A") -> None:
        x1, y1, x2, y2 = box
        px1, py1 = xy(x1, y2)
        px2, py2 = xy(x2, y1)
        c.setFillColor(pdf_color(fill))
        c.setStrokeColor(pdf_color(stroke))
        c.setLineWidth(0.9)
        c.ellipse(px1, py1, px2, py2, fill=1, stroke=1)

    c.setFillColor(pdf_color("#FAFAF7"))
    c.rect(0, 0, width, height, fill=1, stroke=0)
    c.setFillColor(pdf_color("#172026"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(*xy(80, 75), "AI-Aided GDPR Transparency Checker - Use Case Diagram")
    c.setFillColor(pdf_color("#4B5B63"))
    c.setFont("Helvetica", 9.5)
    c.drawString(*xy(80, 112), "Primary actors and thesis-relevant user goals for the prototype.")

    sx1, sy1 = xy(420, 1010)
    sx2, sy2 = xy(1880, 145)
    c.setFillColor(colors.white)
    c.setStrokeColor(pdf_color("#9AA7AD"))
    c.setLineWidth(0.9)
    c.roundRect(sx1, sy1, sx2 - sx1, sy2 - sy1, 7, fill=1, stroke=1)
    c.setFillColor(pdf_color("#172026"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(sx1 + 10, sy2 - 20, "System boundary")

    for actor_key, case_key in LINKS:
        sx, sy = xy(*actor_anchor(ACTORS[actor_key]))
        ex, ey = xy(*use_case_anchor(USE_CASES[case_key], from_right=actor_key == "maintainer"))
        c.setStrokeColor(pdf_color("#7D8A90"))
        c.setLineWidth(0.55)
        c.line(sx, sy, ex, ey)

    for x, y, label in ACTORS.values():
        c.setStrokeColor(pdf_color("#27343A"))
        c.setLineWidth(1.0)
        c.circle(*xy(x + 115, y + 25), 8 * scale, stroke=1, fill=0)
        c.line(*xy(x + 115, y + 50), *xy(x + 115, y + 125))
        c.line(*xy(x + 60, y + 78), *xy(x + 170, y + 78))
        c.line(*xy(x + 115, y + 125), *xy(x + 70, y + 185))
        c.line(*xy(x + 115, y + 125), *xy(x + 160, y + 185))
        c.setFillColor(pdf_color("#172026"))
        c.setFont("Helvetica-Bold", 7.8)
        for index, part in enumerate(label.split("\n")):
            c.drawCentredString(*xy(x + 115, y + 220 + index * 24), part)

    for x1, y1, x2, y2, label in USE_CASES.values():
        ellipse((x1, y1, x2, y2), "#E3EEF2")
        c.setFillColor(pdf_color("#172026"))
        c.setFont("Helvetica", 8)
        for index, part in enumerate(wrap(label, 24)):
            c.drawCentredString(*xy((x1 + x2) / 2, ((y1 + y2) / 2) - 6 + index * 22), part)

    c.showPage()
    c.save()


if __name__ == "__main__":
    generate_png()
    generate_pdf()
    print(PNG_PATH)
    print(PDF_PATH)
