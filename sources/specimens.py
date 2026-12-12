#!/usr/bin/env python3
"""Render the Vibes Mono specimen and comparison sheets with Pillow 13.0.0."""

import io
import keyword
import tokenize
from functools import lru_cache

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, features

from design import ROOT, WEIGHTS, sources

BUILD = ROOT / "fonts/ttf"
DOCS = ROOT / "documentation"

TEST = "Il1i| 0OQD 8B S5 Z2 gq {}[]() -> != ==="
PANGRAM = "The quick brown fox jumps over the lazy dog."
LINE = 'return [item for item in queue if item.group_id == "vibes-01"]'
REFERENCES = {
    "Martian Mono Standard": sources("Regular", "Std")[0],
    "Martian Mono Narrow": sources("Regular", "Nr")[0],
    "Atkinson Hyperlegible Mono": sources("Regular")[1],
}
CODE = '''def group_by_id(items: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        key = item.strip().lower()
        if key:
            counts[key] = counts.get(key, 0) + 1
    return counts

print(group_by_id(["IQ01", "vibes", "8B", "VIBES"]))'''

PAPER = "#131418"
INK = "#E8EAF0"
SUBTLE = "#A4AFB9"
RULE = "#30373D"
MINT = "#82EBC4"
CORAL = "#ED9296"
WIDTH = 1120
MARGIN = 56
RIGHT = WIDTH - MARGIN


@lru_cache
def font_data(style):
    return REFERENCES.get(style, BUILD / f"VibesMono-{style}.ttf").read_bytes()


def metrics(style):
    with TTFont(io.BytesIO(font_data(style))) as font:
        # All comparisons use the same 1000-unit em.
        if font["head"].unitsPerEm != 1000:
            raise ValueError(f"{style}: expected 1000 units per em")
        return font["hmtx"]["space"][0], font["OS/2"].sxHeight


@lru_cache
def face(style, size):
    return ImageFont.truetype(io.BytesIO(font_data(style)), size)


def text(draw, x, y, value, size=13, style="Regular", color=INK, anchor="ls", ligatures=True):
    settings = ["-calt"] if not ligatures and features.check("raqm") else None
    draw.text((x, y), value, fill=color, font=face(style, size), anchor=anchor, features=settings)


def syntax_color(token):
    if token.type == tokenize.STRING:
        return MINT
    if token.type == tokenize.NUMBER:
        return "#FFC784"
    if keyword.iskeyword(token.string):
        return "#D5ADFF"
    if token.string in {"dict", "int", "list", "str"}:
        return "#FFD5A0"
    if token.string in {"group_by_id", "strip", "lower", "get", "print"}:
        return "#80CBFF"
    return INK


def code_sample(draw, baseline):
    font = face("Regular", 16)
    step = sum(font.getmetrics())
    cell = font.getlength(" ")
    for number in range(1, len(CODE.splitlines()) + 1):
        y = baseline + (number - 1) * step
        text(draw, MARGIN + 22, y, str(number), 14, color="#7C8995", anchor="rs")
    for token in tokenize.generate_tokens(io.StringIO(CODE).readline):
        if token.string.strip():
            row, col = token.start
            text(draw, MARGIN + 56 + round(col * cell), baseline + (row - 1) * step,
                 token.string, 16, color=syntax_color(token))


def equalizer(draw, baseline):
    # Build each column out of punctuation to show how the grid lines up.
    cell = face("Medium", 11).getlength(" ")
    for column, height in enumerate([3, 4, 6, 8, 3, 2, 8, 10, 5, 5]):
        x = RIGHT - round(cell * (39 - 4 * column))
        for row in range(height):
            layer = height - row - 1
            chars = ("- -", ".:.", "[|]", "[#]")[min(layer, 3)]
            text(draw, x, baseline - row * 20, chars, 11, "Medium", CORAL)


def heading(draw, label, title="Vibes Mono"):
    text(draw, MARGIN, 52, title, 19, "Bold")
    x = MARGIN + round(face("Bold", 19).getlength(title)) + 8
    draw.rectangle((x, 37, x + 9, 52), fill=CORAL)
    text(draw, RIGHT, 51, label, color=SUBTLE, anchor="rs")
    draw.line((MARGIN, 78, RIGHT, 78), fill=RULE)


def specimen():
    step = 45
    code_top = 459 + len(WEIGHTS) * step
    image = Image.new("RGB", (WIDTH, code_top + 361), PAPER)
    draw = ImageDraw.Draw(image)
    heading(draw, "SEVEN WEIGHTS  /  200–800")
    for y in (379, code_top):
        draw.line((MARGIN, y, RIGHT, y), fill=RULE)

    for x, style in [(MARGIN, "Regular"), (WIDTH // 2 + MARGIN, "Medium")]:
        text(draw, x - 4, 226, "vibes", 120, style)
        text(draw, x, 268, f"{style.upper()}  /  120 PX", color=SUBTLE)

    text(draw, MARGIN, 334, PANGRAM, 32)
    text(draw, MARGIN, 420, "CHARACTERS  /  24 PX", color=CORAL)
    if features.check("raqm"):
        text(draw, RIGHT - 148, 420, "LIGATURES", color=CORAL)
    for row, (style, (weight, _)) in enumerate(WEIGHTS.items()):
        y = 466 + row * step
        text(draw, MARGIN, y - 4, str(weight), 13, "Medium", MINT)
        text(draw, MARGIN + 40, y - 4, style, 14, style, SUBTLE)
        text(draw, MARGIN + 164, y, TEST, 24, style, ligatures=False)
        if features.check("raqm"):
            text(draw, RIGHT - 148, y, "-> != ===", 24, style, SUBTLE)

    text(draw, MARGIN, code_top + 42, "PYTHON  /  REGULAR 16 PX", color=CORAL)
    text(draw, RIGHT, code_top + 42, "ASCII  /  MEDIUM 11 PX", color=CORAL, anchor="rs")
    code_sample(draw, code_top + 87)
    equalizer(draw, code_top + 279)
    image.save(DOCS / "preview.png")


def comparison():
    """Equal pixel sizes with each font's natural spacing."""
    image = Image.new("RGB", (WIDTH, 1160), PAPER)
    draw = ImageDraw.Draw(image)
    heading(draw, "TYPEFACE COMPARISON  /  REGULAR")
    styles = ("Martian Mono Standard", "Martian Mono Narrow", "Regular", "Atkinson Hyperlegible Mono")
    for row, style in enumerate(styles):
        y = 116 + 254 * row
        current = style == "Regular"
        label = "Vibes Mono" if current else style
        cell, height = metrics(style)
        text(draw, MARGIN, y, label, 17, "Medium", CORAL if current else SUBTLE)
        text(draw, RIGHT, y, f"WIDTH {cell}  /  X-HEIGHT {height}", color=SUBTLE, anchor="rs")
        text(draw, MARGIN, y + 93, "vibes", 84, style)
        text(draw, MARGIN + 338, y + 93, "Il1i|  0OQ  8B  bdpq  gq  {[]}", 31, style)
        text(draw, MARGIN, y + 151, PANGRAM, 32, style)
        text(draw, MARGIN, y + 195, LINE, 16, style, SUBTLE)
        draw.line((MARGIN, y + 217, RIGHT, y + 217), fill=RULE)
    text(draw, MARGIN, 1131, "WORD 84 PX   /   GLYPHS 31 PX   /   PANGRAM 32 PX   /   CODE 16 PX", color=SUBTLE)
    text(draw, RIGHT, 1131, "1000 UNITS PER EM", color=SUBTLE, anchor="rs")
    image.save(DOCS / "comparison.png")


def weight_specimen():
    """Keep the text, point sizes and origins identical in every row."""
    row_height = 142
    image = Image.new("RGB", (WIDTH, 156 + len(WEIGHTS) * row_height), PAPER)
    draw = ImageDraw.Draw(image)
    heading(draw, "WEIGHTS  /  650 UNITS PER CELL")
    for x, label in ((MARGIN, "WEIGHT"), (212, "DETAIL  /  60 PX"), (470, "TEXT  /  14 PT AT 96 DPI")):
        text(draw, x, 118, label, color=CORAL)
    for row, (style, (weight, _)) in enumerate(WEIGHTS.items()):
        y = 187 + row * row_height
        text(draw, MARGIN, y, str(weight), 24, "Medium", MINT)
        text(draw, MARGIN, y + 31, style, 15, "Regular", SUBTLE)
        text(draw, 210, y + 33, "vibes", 60, style)
        for line, sample in enumerate((PANGRAM, TEST, 'if item.group_id != "IQ01": queue.append(item)')):
            text(draw, 470, y - 15 + 31 * line, sample, 14 * 96 / 72, style)
        draw.line((MARGIN, y + 76, RIGHT, y + 76), fill=RULE)
    image.save(DOCS / "weights.png")


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True)
    specimen()
    comparison()
    weight_specimen()
