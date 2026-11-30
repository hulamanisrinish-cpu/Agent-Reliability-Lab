"""Render docs/architecture.png: the runtime architecture of Agent Reliability Lab.

The same graph is kept as Mermaid source in docs/architecture.mmd. This script draws it with
Pillow so the PNG can be regenerated offline, without a browser or a Mermaid toolchain:

    python docs/render_architecture.py

Every box names a module that exists in src/agentlab, so the diagram cannot drift into describing
something the project does not do. Requires Pillow (`pip install pillow`).
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1460
BG = (11, 18, 32)
PANEL = (17, 26, 43)
PANEL_ALT = (22, 34, 58)
BORDER = (35, 51, 80)
ACCENT = (79, 141, 247)
ACCENT_SOFT = (124, 156, 255)
TEXT = (230, 237, 247)
MUTED = (143, 163, 191)
AMBER = (232, 163, 61)

FONT_DIR = Path("C:/Windows/Fonts")
FONTS = {
    "title": (FONT_DIR / "segoeuib.ttf", 34),
    "sub": (FONT_DIR / "segoeui.ttf", 17),
    "stage": (FONT_DIR / "segoeuib.ttf", 21),
    "body": (FONT_DIR / "segoeui.ttf", 15),
    "mono": (FONT_DIR / "consola.ttf", 14),
    "chip": (FONT_DIR / "segoeuib.ttf", 15),
    "small": (FONT_DIR / "segoeui.ttf", 14),
}


def font(name: str) -> ImageFont.FreeTypeFont:
    path, size = FONTS[name]
    return ImageFont.truetype(str(path), size)


STAGES = [
    ("Task Definition", "JSONL dataset: input, expected outcome, checks", "datasets/*.jsonl"),
    ("Evaluation Harness", "Loads tasks, runs them concurrently, enforces timeouts", "evals/runner.py"),
    ("Agent Runtime", "Loop: model call -> tool calls -> results -> repeat", "loop.py - run_agent()"),
    ("Model Provider", "Gemini via google-genai; responses recorded verbatim", "llm/gemini.py - llm/ratelimit.py"),
    ("Tool Registry", "@lab.tool: JSON Schema from type hints, read/write kinds", "tools.py"),
    ("Tool Execution", "Tool errors returned to the model as data; retries, timeouts", "retry.py"),
    ("Execution Tracing", "Each step, model call and tool call recorded as a span", "tracing.py - semconv.py"),
    ("Evaluation Engine", "Programmatic checks + LLM judge; success, p50/p95, cost", "evals/tasks.py - evals/metrics.py"),
    ("Failure Analysis", "Failure categories; Auto-Blame proposes the first wrong step", "evals/categories.py - blame/"),
    ("Replay & Comparison", "Offline replay, fork N times vs control, trajectory diff", "replay/ - fork/ - diff/"),
    ("Dashboard & Gate", "React UI over FastAPI; eval --gate turns failures into CI", "server.py - evals/regressions.py"),
]

BOX_X, BOX_W, BOX_H, GAP, TOP = 470, 660, 84, 22, 152
ARROW_LABELS = [
    "tasks",
    "run",
    "prompt",
    "tool schema",
    "call",
    "result",
    "span",
    "score",
    "blame",
    "replay",
]


def rounded(draw: ImageDraw.ImageDraw, box, radius=12, fill=PANEL, outline=BORDER, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def wrap(draw, text, face, limit):
    words, lines, line = text.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=face) <= limit:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def arrow(draw, x, y0, y1, colour=ACCENT):
    draw.line((x, y0, x, y1 - 9), fill=colour, width=2)
    draw.polygon([(x - 5, y1 - 10), (x + 5, y1 - 10), (x, y1)], fill=colour)


def main(out: Path) -> None:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Header
    draw.text((70, 48), "Agent Reliability Lab", font=font("title"), fill=TEXT)
    draw.text(
        (70, 96),
        "Runtime architecture: how a task becomes a traced, scored, replayable run.",
        font=font("sub"),
        fill=MUTED,
    )
    draw.line((70, 126, W - 70, 126), fill=BORDER, width=1)

    centres = []
    for index, (title, body, module) in enumerate(STAGES):
        y = TOP + index * (BOX_H + GAP)
        box = (BOX_X, y, BOX_X + BOX_W, y + BOX_H)
        rounded(draw, box, fill=PANEL if index < 7 else PANEL_ALT, outline=BORDER)
        # Stage number chip
        chip = (BOX_X + 18, y + 24, BOX_X + 54, y + 60)
        draw.rounded_rectangle(chip, radius=10, fill=(28, 44, 74), outline=BORDER)
        number = str(index + 1)
        draw.text(
            (chip[0] + 12, chip[1] + 7),
            number,
            font=font("chip"),
            fill=ACCENT_SOFT,
        )
        draw.text((BOX_X + 72, y + 15), title, font=font("stage"), fill=TEXT)
        draw.text((BOX_X + 72, y + 44), body, font=font("body"), fill=MUTED)
        draw.text((BOX_X + 72, y + 63), module, font=font("mono"), fill=(106, 125, 155))
        centres.append(y)

        if index < len(STAGES) - 1:
            arrow(draw, BOX_X + BOX_W // 2, y + BOX_H, y + BOX_H + GAP)
            draw.text(
                (BOX_X + BOX_W // 2 + 12, y + BOX_H + 2),
                ARROW_LABELS[index],
                font=font("small"),
                fill=(96, 116, 148),
            )

    # Left: the trace store, written by tracing and read by replay, fork and diff.
    store_top = TOP + 6 * (BOX_H + GAP)
    store_bottom = TOP + 9 * (BOX_H + GAP) + BOX_H
    store = (70, store_top, 410, store_bottom)
    rounded(draw, store, fill=(14, 24, 40), outline=(44, 66, 102))
    draw.text((94, store_top + 22), "Trace Store", font=font("stage"), fill=TEXT)
    draw.text((94, store_top + 52), "spans and recordings:", font=font("body"), fill=MUTED)
    for offset, line in enumerate(
        ["- every model request and response", "- every tool call and result", "- eval results, forks, blames"]
    ):
        draw.text((94, store_top + 76 + offset * 22), line, font=font("small"), fill=MUTED)
    draw.text((94, store_bottom - 62), "SQLite .agentlab/lab.db", font=font("mono"), fill=ACCENT_SOFT)
    draw.text((94, store_bottom - 40), "or a remote lab server", font=font("mono"), fill=ACCENT_SOFT)
    for y in (store_top + 42, TOP + 9 * (BOX_H + GAP) + 42):
        draw.line((410, y, BOX_X, y), fill=(58, 82, 122), width=2)

    # Right: what each stage reports.
    ev_top = TOP + 7 * (BOX_H + GAP)
    ev_bottom = TOP + 11 * (BOX_H + GAP)
    evidence = (1190, ev_top, 1530, min(ev_bottom, H - 96))
    rounded(draw, evidence, fill=(14, 24, 40), outline=(44, 66, 102))
    draw.text((1214, ev_top + 22), "Reported evidence", font=font("stage"), fill=TEXT)
    items = [
        ("Success rate", "passes / tasks"),
        ("Latency", "p50 and p95"),
        ("Cost", "USD per task"),
        ("Failure mix", "category counts"),
        ("Blame", "step + p-value"),
        ("Diff", "first divergence"),
        ("Gate", "exit code for CI"),
    ]
    for offset, (label, detail) in enumerate(items):
        y = ev_top + 62 + offset * 46
        draw.text((1214, y), label, font=font("chip"), fill=ACCENT_SOFT)
        draw.text((1214, y + 20), detail, font=font("small"), fill=MUTED)
    draw.line((1130, ev_top + 42, 1190, ev_top + 42), fill=(58, 82, 122), width=2)

    # Footer
    draw.line((70, H - 78, W - 70, H - 78), fill=BORDER, width=1)
    draw.text(
        (70, H - 60),
        "Each box is a module in src/agentlab. Fork, replay and diff reuse the same recorded store:",
        font=font("small"),
        fill=MUTED,
    )
    draw.text(
        (70, H - 40),
        "no model call is made twice, and a write tool never re-runs during a replay.",
        font=font("small"),
        fill=MUTED,
    )
    draw.text((W - 400, H - 40), "docs/architecture.mmd", font=font("mono"), fill=(96, 116, 148))

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main(Path(__file__).with_name("architecture.png"))
