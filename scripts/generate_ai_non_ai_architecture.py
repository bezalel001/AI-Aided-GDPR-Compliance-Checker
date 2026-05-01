from __future__ import annotations

from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "thesis_figures"
DIAGRAM_PNG = OUT_DIR / "ai_non_ai_system_architecture.png"
DIAGRAM_PDF = OUT_DIR / "ai_non_ai_system_architecture.pdf"
EXPLANATION_PDF = OUT_DIR / "component_purpose_and_interactions.pdf"

NON_AI = "#DCECEF"
AI = "#F4D9C9"
SECURITY = "#E8E2F2"
DATA = "#E6EFE0"
OPS = "#F1E8D5"
REPORTING = "#E8EEF6"
BACKGROUND = "#FAFAF7"
STROKE = "#27343A"
TEXT = "#172026"
MUTED = "#4B5B63"


BOXES = {
    "user": (80, 140, 355, 240, "User\nPrivacy officer / reviewer", NON_AI),
    "frontend": (505, 140, 835, 240, "React Frontend\nUpload, configure, review", NON_AI),
    "auth_ui": (505, 300, 835, 395, "Auth UI\nLogin + role-aware navigation", SECURITY),
    "api": (980, 140, 1305, 240, "FastAPI Backend\nREST API + orchestration", NON_AI),
    "auth": (980, 300, 1305, 395, "Authentication Service\nSessions / JWT / roles", SECURITY),
    "rbac": (1455, 300, 1785, 395, "Authorization Layer\nAccess checks + roles", SECURITY),
    "ingestion": (80, 520, 385, 635, "Document Ingestion\nText / PDF extraction", NON_AI),
    "chunker": (505, 520, 835, 635, "Evidence Chunker\nSections + paragraph IDs", NON_AI),
    "requirements": (80, 770, 385, 890, "Requirement Catalogue\nGDPR Articles 12-14 CSV", NON_AI),
    "runner": (980, 520, 1305, 635, "Analysis Runner\nCreates and tracks runs", NON_AI),
    "retrieval": (1455, 520, 1785, 635, "Semantic Retrieval\nTop-k evidence matching", AI),
    "judge": (1925, 520, 2255, 635, "Local LLM Judge\nEvidence-grounded verdicts", AI),
    "embedder": (1455, 760, 1785, 865, "Embedding Model\nSentence transformer", AI),
    "ollama": (1925, 760, 2255, 865, "Ollama Runtime\nLocal LLM inference", AI),
    "prompts": (1925, 300, 2255, 395, "Prompt + Schema Guardrails\nJSON validation + citation rules", AI),
    "vector": (1455, 940, 1785, 1045, "Vector Store\nEmbeddings + similarity index", DATA),
    "database": (505, 940, 1305, 1065, "Application Database\nUsers, documents, chunks, requirements, runs,\nretrieval traces, judgments, citations", DATA),
    "files": (80, 940, 385, 1045, "Local File Storage\nUploads + exported reports", DATA),
    "reports": (1925, 940, 2255, 1045, "Report Generator\nHTML / Markdown / PDF-ready assets", REPORTING),
    "audit": (980, 770, 1305, 865, "Audit Log\nActions, model metadata, prompts", OPS),
    "config": (505, 770, 835, 865, "Configuration\nModels, top-k, chunking, prompts", OPS),
}

ARROWS = [
    ("user", "frontend"),
    ("frontend", "auth_ui"),
    ("auth_ui", "auth"),
    ("frontend", "api"),
    ("api", "auth"),
    ("api", "rbac"),
    ("auth", "database"),
    ("rbac", "database"),
    ("api", "ingestion"),
    ("ingestion", "chunker"),
    ("chunker", "database"),
    ("api", "runner"),
    ("requirements", "runner"),
    ("config", "runner"),
    ("runner", "retrieval"),
    ("retrieval", "embedder"),
    ("embedder", "vector"),
    ("vector", "retrieval"),
    ("retrieval", "judge"),
    ("prompts", "judge"),
    ("judge", "ollama"),
    ("judge", "database"),
    ("runner", "audit"),
    ("judge", "audit"),
    ("runner", "reports"),
    ("database", "reports"),
    ("reports", "files"),
    ("reports", "frontend"),
]


COMPONENTS = [
    (
        "React Frontend",
        "Non-AI",
        "Provides the user workflow for uploading notices, configuring runs, tracking progress, reviewing verdicts, inspecting citations, and exporting reports.",
    ),
    (
        "Authentication Service",
        "Security",
        "Authenticates users with local credentials or a future identity provider, issues sessions or tokens, and stores user identity for auditability.",
    ),
    (
        "Authorization Layer",
        "Security",
        "Checks whether the authenticated user may view documents, start runs, inspect results, or manage requirement and model configuration.",
    ),
    (
        "FastAPI Backend",
        "Non-AI",
        "Acts as the main API and orchestration boundary. It validates inputs, coordinates services, persists state, and exposes results to the frontend.",
    ),
    (
        "Document Ingestion",
        "Non-AI",
        "Extracts text from pasted input, text files, or PDFs and normalizes the content into a form suitable for paragraph-level citation.",
    ),
    (
        "Evidence Chunker",
        "Non-AI",
        "Splits the normalized notice into stable evidence chunks while preserving section titles, paragraph IDs, and offsets.",
    ),
    (
        "Requirement Catalogue",
        "Non-AI",
        "Stores GDPR Articles 12-14 transparency requirements as structured rows with source references, applicability conditions, expected evidence, and remediation hints.",
    ),
    (
        "Analysis Runner",
        "Non-AI",
        "Creates a reproducible analysis run, applies the selected configuration, invokes retrieval and judging, and records completion status.",
    ),
    (
        "Semantic Retrieval",
        "AI",
        "Uses embeddings to retrieve the top-k evidence chunks that are semantically closest to each GDPR requirement.",
    ),
    (
        "Embedding Model",
        "AI",
        "Encodes requirement text and evidence chunks into vectors for similarity search. This is local and replaceable.",
    ),
    (
        "Vector Store",
        "Data",
        "Stores or indexes embeddings and similarity search data, for example through pgvector or a local FAISS index.",
    ),
    (
        "Local LLM Judge",
        "AI",
        "Receives one requirement and its retrieved evidence, then returns a constrained JSON verdict with citations, explanation, missing information, and confidence.",
    ),
    (
        "Ollama Runtime",
        "AI",
        "Provides local LLM inference so privacy notices and internal policy documents do not need to leave the local deployment environment.",
    ),
    (
        "Prompt + Schema Guardrails",
        "AI",
        "Defines the judge rubric, JSON schema, conservative verdict rules, citation restrictions, and retry behavior for malformed outputs.",
    ),
    (
        "Application Database",
        "Data",
        "Persists users, documents, chunks, requirement versions, analysis runs, retrieval traces, judgments, citations, and generated report metadata.",
    ),
    (
        "Audit Log",
        "Operations",
        "Records who ran analyses, which model and prompt versions were used, and which artifacts were generated for traceability.",
    ),
    (
        "Report Generator",
        "Non-AI",
        "Aggregates verdicts and citations into portable HTML, Markdown, and thesis-ready report artifacts.",
    ),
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
    draw.line([start, end], fill="#3F4D54", width=3)
    sx, sy = start
    ex, ey = end
    dx, dy = ex - sx, ey - sy
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    size = 14
    p1 = (ex, ey)
    p2 = (ex - ux * size + px * size * 0.55, ey - uy * size + py * size * 0.55)
    p3 = (ex - ux * size - px * size * 0.55, ey - uy * size - py * size * 0.55)
    draw.polygon([p1, p2, p3], fill="#3F4D54")


def draw_wrapped_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    title_font: ImageFont.FreeTypeFont,
    body_font: ImageFont.FreeTypeFont,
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
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        draw.text((x1 + ((x2 - x1) - width) / 2, y), line, font=current_font, fill=TEXT)
        y += height + 7


def generate_diagram_png() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (2360, 1260), BACKGROUND)
    draw = ImageDraw.Draw(image)

    draw.text((80, 45), "AI-Aided GDPR Transparency Checker - AI vs Non-AI Architecture", font=font(42, True), fill=TEXT)
    draw.text(
        (80, 100),
        "Separate view showing deterministic application services, AI services, security, data storage, and reporting components.",
        font=font(24),
        fill=MUTED,
    )

    legend = [
        ("Non-AI application", NON_AI),
        ("AI component", AI),
        ("Security", SECURITY),
        ("Data store", DATA),
        ("Operations", OPS),
        ("Reporting", REPORTING),
    ]
    lx = 80
    for label, color in legend:
        draw.rounded_rectangle((lx, 1160, lx + 42, 1190), radius=5, fill=color, outline=STROKE, width=2)
        draw.text((lx + 54, 1159), label, font=font(22), fill=TEXT)
        lx += 330

    for src, dst in ARROWS:
        draw_arrow(draw, edge_point(BOXES[src], BOXES[dst]), edge_point(BOXES[dst], BOXES[src]))

    for x1, y1, x2, y2, label, fill in BOXES.values():
        draw.rounded_rectangle((x1, y1, x2, y2), radius=14, fill=fill, outline=STROKE, width=3)
        draw_wrapped_text(draw, (x1 + 16, y1 + 12, x2 - 16, y2 - 12), label, font(24, True), font(20))

    image.save(DIAGRAM_PNG, quality=95)


def pdf_color(hex_value: str) -> colors.Color:
    value = hex_value.lstrip("#")
    return colors.Color(int(value[0:2], 16) / 255, int(value[2:4], 16) / 255, int(value[4:6], 16) / 255)


def generate_diagram_pdf() -> None:
    width, height = landscape(A4)
    scale = min(width / 2360, height / 1260)
    c = canvas.Canvas(str(DIAGRAM_PDF), pagesize=(width, height))

    def xy(x: float, y: float) -> tuple[float, float]:
        return x * scale, height - y * scale

    def rect_coords(x1: int, y1: int, x2: int, y2: int) -> tuple[float, float, float, float]:
        px1, py1 = xy(x1, y2)
        px2, py2 = xy(x2, y1)
        return px1, py1, px2 - px1, py2 - py1

    def line(start: tuple[int, int], end: tuple[int, int]) -> None:
        sx, sy = xy(*start)
        ex, ey = xy(*end)
        c.setStrokeColor(pdf_color("#3F4D54"))
        c.setLineWidth(0.9)
        c.line(sx, sy, ex, ey)
        dx, dy = ex - sx, ey - sy
        length = max((dx * dx + dy * dy) ** 0.5, 1)
        ux, uy = dx / length, dy / length
        px, py = -uy, ux
        size = 4.5
        path = c.beginPath()
        path.moveTo(ex, ey)
        path.lineTo(ex - ux * size + px * size * 0.55, ey - uy * size + py * size * 0.55)
        path.lineTo(ex - ux * size - px * size * 0.55, ey - uy * size - py * size * 0.55)
        path.close()
        c.setFillColor(pdf_color("#3F4D54"))
        c.drawPath(path, stroke=0, fill=1)

    c.setFillColor(pdf_color(BACKGROUND))
    c.rect(0, 0, width, height, fill=1, stroke=0)
    c.setFillColor(pdf_color(TEXT))
    c.setFont("Helvetica-Bold", 15.5)
    c.drawString(*xy(80, 70), "AI-Aided GDPR Transparency Checker - AI vs Non-AI Architecture")
    c.setFillColor(pdf_color(MUTED))
    c.setFont("Helvetica", 8.8)
    c.drawString(*xy(80, 105), "Separate view showing deterministic application services, AI services, security, data storage, and reporting components.")

    for src, dst in ARROWS:
        line(edge_point(BOXES[src], BOXES[dst]), edge_point(BOXES[dst], BOXES[src]))

    for x1, y1, x2, y2, label, fill in BOXES.values():
        px, py, w, h = rect_coords(x1, y1, x2, y2)
        c.setFillColor(pdf_color(fill))
        c.setStrokeColor(pdf_color(STROKE))
        c.setLineWidth(0.85)
        c.roundRect(px, py, w, h, 4.2, fill=1, stroke=1)
        lines = label.split("\n")
        c.setFillColor(pdf_color(TEXT))
        line_height = 8.2
        ty = py + h / 2 + ((len(lines) - 1) * line_height) / 2 - 2.8
        for index, part in enumerate(lines):
            c.setFont("Helvetica-Bold" if index == 0 else "Helvetica", 7.5 if index == 0 else 6.4)
            c.drawCentredString(px + w / 2, ty, part)
            ty -= line_height

    lx = 80
    for label, color in [
        ("Non-AI application", NON_AI),
        ("AI component", AI),
        ("Security", SECURITY),
        ("Data store", DATA),
        ("Operations", OPS),
        ("Reporting", REPORTING),
    ]:
        px, py, w, h = rect_coords(lx, 1160, lx + 42, 1190)
        c.setFillColor(pdf_color(color))
        c.setStrokeColor(pdf_color(STROKE))
        c.roundRect(px, py, w, h, 1.5, fill=1, stroke=1)
        c.setFillColor(pdf_color(TEXT))
        c.setFont("Helvetica", 6.4)
        c.drawString(px + w + 4, py + 6, label)
        lx += 330

    c.showPage()
    c.save()


def draw_paragraph(c: canvas.Canvas, text: str, x: float, y: float, width: float, size: float = 9.2) -> float:
    c.setFont("Helvetica", size)
    words_per_line = max(40, int(width / (size * 0.46)))
    for line in wrap(text, words_per_line):
        c.drawString(x, y, line)
        y -= size + 3
    return y


def generate_explanation_pdf() -> None:
    width, height = A4
    c = canvas.Canvas(str(EXPLANATION_PDF), pagesize=A4)
    margin = 46
    y = height - margin

    def new_page() -> None:
        nonlocal y
        c.showPage()
        y = height - margin

    def ensure(space: float) -> None:
        if y < margin + space:
            new_page()

    c.setFillColor(pdf_color(TEXT))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(margin, y, "Component Purpose and Interaction Specification")
    y -= 26
    c.setFillColor(pdf_color(MUTED))
    y = draw_paragraph(
        c,
        "This document explains the components in the AI vs non-AI architecture for the AI-Aided GDPR Transparency Checker. "
        "The design keeps legal requirement modelling, deterministic application workflow, security controls, retrieval, and LLM judging as separate concerns.",
        margin,
        y,
        width - 2 * margin,
        9.4,
    )
    y -= 12

    c.setFillColor(pdf_color(TEXT))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(margin, y, "Interaction Overview")
    y -= 18
    overview = [
        "1. A user authenticates through the frontend. The backend validates the session and applies authorization checks before allowing document access or analysis actions.",
        "2. The user submits a privacy notice. The backend extracts and normalizes text, then creates section-aware evidence chunks with stable paragraph identifiers.",
        "3. The analysis runner loads the GDPR requirement catalogue and selected configuration, including top-k retrieval settings, prompt version, embedding model, and local LLM model.",
        "4. The retrieval service embeds requirements and evidence chunks, queries the vector store, and records the top-k evidence candidates with similarity scores.",
        "5. The local LLM judge receives one requirement and only the retrieved evidence candidates. Prompt and schema guardrails require strict JSON, conservative verdicts, and citation IDs from retrieved chunks.",
        "6. The backend validates the LLM output, stores judgments, citations, missing information, raw model output, and model metadata, then generates explainable reports.",
    ]
    c.setFillColor(pdf_color(TEXT))
    for item in overview:
        ensure(35)
        y = draw_paragraph(c, item, margin, y, width - 2 * margin, 9.0)
        y -= 4

    y -= 8
    c.setFont("Helvetica-Bold", 13)
    c.drawString(margin, y, "Component Purposes")
    y -= 20

    for name, kind, purpose in COMPONENTS:
        ensure(58)
        c.setFillColor(pdf_color({"AI": AI, "Security": SECURITY, "Data": DATA, "Operations": OPS}.get(kind, NON_AI)))
        c.roundRect(margin, y - 9, 74, 17, 3, fill=1, stroke=0)
        c.setFillColor(pdf_color(TEXT))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margin + 84, y - 3, name)
        c.setFont("Helvetica", 7.5)
        c.drawCentredString(margin + 37, y - 3, kind)
        y -= 18
        y = draw_paragraph(c, purpose, margin + 20, y, width - 2 * margin - 20, 8.7)
        y -= 9

    ensure(100)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(margin, y, "Design Notes")
    y -= 18
    notes = [
        "AI components are isolated behind deterministic services so their outputs can be validated, logged, and explained.",
        "Authentication and authorization are shown explicitly because uploaded notices and generated assessments may contain sensitive or internal information.",
        "The vector store is classified as a data component even though it supports AI retrieval, because its primary responsibility is storing and querying embeddings.",
        "The system avoids a global legal compliance claim. It produces requirement-level evidence mappings that a human reviewer can inspect.",
    ]
    for note in notes:
        ensure(30)
        y = draw_paragraph(c, "- " + note, margin, y, width - 2 * margin, 8.8)
        y -= 3

    c.showPage()
    c.save()


if __name__ == "__main__":
    generate_diagram_png()
    generate_diagram_pdf()
    generate_explanation_pdf()
    print(DIAGRAM_PNG)
    print(DIAGRAM_PDF)
    print(EXPLANATION_PDF)
