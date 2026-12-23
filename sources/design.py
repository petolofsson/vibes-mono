"""Draw Vibes Mono from weight-matched Martian and Atkinson sources."""

from pathlib import Path

from fontTools.misc.vector import Vector
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from punctuation import customize_exclamation

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "sources/martian-mono"
DONOR = ROOT / "sources/atkinson-mono"
WEIGHTS = {
    "ExtraLight": (200, "xLt"), "Light": (300, "Lt"), "Regular": (400, "Rg"),
    "Medium": (500, "Md"), "SemiBold": (600, "sBd"), "Bold": (700, "Bd"),
    "ExtraBold": (800, "xBd"),
}
FAMILY = "Vibes Mono"
SWAPS = "01IlQgqB8{}[]()dpu6"
# Let bowls fill more of the cell. Keep wide diagonals (W, X, etc.) native.
ROOMIER = "abcehkmnorstvxyzCDEFGHJKLMNOPRSUZ23579"


def sources(style, width="Nr"):
    suffix = WEIGHTS[style][1]
    return BASE / f"MartianMono-{width}{suffix}.ttf", DONOR / f"AtkinsonHyperlegibleMono-{style}.ttf"


def glyph(font, character):
    return font["glyf"][font.getBestCmap()[ord(character)]]


def customize_i(font, cell, offset=0):
    # Martian's i and its accented forms share this ten-point outline.
    # Extend the top bar by just under a third of the cell.
    stem = glyph(font, "ı")
    right, top = stem.coordinates[0]
    left, under_bar = stem.coordinates[7]
    tip = left - round(cell * 0.29)
    # Removing the foot leaves more whitespace on the right. Move the stem
    # and marks together, keeping the bar's left edge and stroke weights.
    left += offset
    right += offset
    if offset:
        for name in font.getGlyphOrder():
            outline = font["glyf"][name]
            if outline.isComposite() and outline.components[0].glyphName in ("dotlessi", "i"):
                for mark in outline.components[1:]:
                    mark.x += offset
    pen = TTGlyphPen(None)
    pen.moveTo((right, top))
    for point in [(right, 0), (left, 0), (left, under_bar), (tip, under_bar), (tip, top)]:
        pen.lineTo(point)
    pen.closePath()
    dotless = font.getBestCmap()[ord("ı")]
    font["glyf"][dotless] = pen.glyph()


def ink_width(target, model, amount, cell, margin):
    """Interpolate ink widths, leaving the base font's advance untouched."""
    width = target.xMax - target.xMin
    wider = model.xMax - model.xMin
    return min(round(width + (wider - width) * amount), cell - 2 * margin)


def broaden_counters(base, wider, amount, cell, margin):
    """Retain the source's optical offset within each new cell."""
    old_cell = wider["hmtx"]["space"][0]
    for ch in ROOMIER:
        outline = glyph(wider, ch)
        if outline.isComposite():
            # The variable source uses a rotated six for nine. Resolve it
            # in its original cell before fitting it and replacing the six.
            recording = DecomposingRecordingPen(wider.getGlyphSet())
            outline.draw(recording, wider["glyf"])
            pen = TTGlyphPen(None)
            recording.replay(pen)
            outline = pen.glyph()
            outline.recalcBounds(None)
        original_width = outline.xMax - outline.xMin
        width = ink_width(glyph(base, ch), outline, amount, cell, margin)
        left = outline.xMin - (old_cell - cell) // 2 + round((original_width - width) / 2)
        left = max(margin, min(left, cell - width - margin))
        for i, (x, y) in enumerate(outline.coordinates):
            outline.coordinates[i] = left + round((x - outline.xMin) * width / original_width), y
        base["glyf"][base.getBestCmap()[ord(ch)]] = outline


def round_dots(base, donor):
    """Fit Atkinson's circular dots to Martian's punctuation and accents."""
    for name, source in (("uni0307", "uni0307.large"), ("period", "period")):
        target = base["glyf"][name]
        circle = donor["glyf"][source]
        diameter = round((target.xMax - target.xMin + target.yMax - target.yMin) / 2)
        left = (target.xMin + target.xMax - diameter) // 2
        bottom = target.yMin if name == "period" else (target.yMin + target.yMax - diameter) // 2
        for i, (x, y) in enumerate(circle.coordinates):
            circle.coordinates[i] = (
                left + round((x - circle.xMin) * diameter / (circle.xMax - circle.xMin)),
                bottom + round((y - circle.yMin) * diameter / (circle.yMax - circle.yMin)),
            )
        base["glyf"][name] = circle


def align_dots(font):
    """Align the composite dots without moving the shared accent or punctuation."""
    glyf = font["glyf"]
    stroke = glyph(font, "ı").coordinates
    dot = glyf["uni0307"]
    dot.recalcBounds(glyf)
    center = (stroke[1][0] + stroke[2][0]) / 2
    offset = round(center - (dot.xMin + dot.xMax) / 2)
    for name in ("i", "i.loclTRK", "uni1ECB"):
        glyf[name].components[1].x = offset

    # In ExtraBold, dots above 880 pull the autohinter's ascender zone
    # away from the flat tops of b d h k l. Keep i and j on the same row.
    for name in ("i", "i.loclTRK", "j"):
        mark = glyf[name].components[1]
        mark.y = min(mark.y, 880 - dot.yMax)


def balance_strokes(outline, ch, weight, amount):
    """Compensate for Atkinson's finer strokes, especially at text sizes."""
    dx, dy = {
        200: (6, 7), 300: (8, 10), 400: (6, 8), 500: (4, 5),
        600: (2, 3), 700: (0, 0), 800: (0, 0),
    }[weight]
    if ch in "I1{}[]()":
        dx = 0  # Fitting the wide bars has already broadened the uprights.
    else:
        dx += 4 * amount
    if ch == "I":
        dy = 12
    if not (dx or dy):
        return

    # TrueType contours keep the ink on the right. Move the control polygon
    # along its left normals, then fit it back to the same ink bounds.
    coords = outline.coordinates
    x0, y0, x1, y1 = coords.calcBounds()
    start = 0
    for end in outline.endPtsOfContours:
        points = list(map(Vector, coords[start:end + 1]))
        edges = [(p - points[i - 1]).normalized() for i, p in enumerate(points)]
        for i, (x, y) in enumerate(points):
            before, after = edges[i], edges[(i + 1) % len(edges)]
            u, v = (before + after) / max(0.5, 1 + before.dot(after))
            coords[start + i] = x - dx * v, y + dy * u
        start = end + 1
    left, bottom, right, top = coords.calcBounds()
    for i, (x, y) in enumerate(coords):
        coords[i] = (round(x0 + (x - left) * (x1 - x0) / (right - left)),
                     round(y0 + (y - bottom) * (y1 - y0) / (top - bottom)))


def transplant(base, donor, ch, cell, wider=None, amount=0, margin=0):
    target = glyph(base, ch)
    source = glyph(donor, ch)
    # Reuse the donor's quadratic curves. Center the ink, leaving a little
    # extra space for the tails of Q and q compared with the base glyphs.
    width = target.xMax - target.xMin
    if wider is not None:
        width = ink_width(target, glyph(wider, ch), amount, cell, margin)
    if ch in "Qq":
        width = min(width + 52 + 14 * amount, cell - 50)
    if ch == "I":
        # Preserve its naturally narrower crossbars and avoid an oversized stem.
        width = (source.xMax - source.xMin) * 1.21
    sx = width / (source.xMax - source.xMin)
    center = (source.xMin + source.xMax) / 2
    if ch in "[](){}":
        sy = (target.yMax - target.yMin) / (source.yMax - source.yMin)
        dy = target.yMin - source.yMin * sy
    elif ch == "l":
        sy, dy = target.yMax / source.yMax, 0
    else:
        metric = "sxHeight" if ch in "gqdpu" else "sCapHeight"
        sy = getattr(base["OS/2"], metric) / getattr(donor["OS/2"], metric)
        dy = 0

    # Fit the descenders independently so the baseline stays at zero.
    for i, (x, y) in enumerate(source.coordinates):
        y_new = y * sy + dy
        if y < 0 and ch in "gqp":
            y_new = y * target.yMin / source.yMin
        if ch == "d" and y > donor["OS/2"].sxHeight:
            above = (y - donor["OS/2"].sxHeight) / (source.yMax - donor["OS/2"].sxHeight)
            y_new = base["OS/2"].sxHeight + above * (target.yMax - base["OS/2"].sxHeight)
        source.coordinates[i] = round(cell / 2 + (x - center) * sx), round(y_new)
    balance_strokes(source, ch, donor["OS/2"].usWeightClass, amount)
    base["glyf"][base.getBestCmap()[ord(ch)]] = source


def update_metrics(font, cell, edits):
    glyf = font["glyf"]
    changed = {font.getBestCmap()[ord(c)] for c in edits}
    # A composite may have instructions that reference a removed point.
    # Recompute the bearings and bounds of every dependent glyph.
    parents = {}
    for name in font.getGlyphOrder():
        if glyf[name].isComposite():
            for part in glyf[name].components:
                parents.setdefault(part.glyphName, set()).add(name)
    while changed:
        dependent = set()
        for name in changed:
            g = glyf[name]
            g.removeHinting()
            g.recalcBounds(glyf)
            font["hmtx"][name] = cell, g.xMin
            dependent.update(parents.get(name, ()))
        changed = dependent

    hhea, os2 = font["hhea"], font["OS/2"]
    height = round((hhea.ascent - hhea.descent + hhea.lineGap) * 1.20)
    # Leave space for the deepest accents even in Bold.
    descent = round(height * 0.20)
    hhea.ascent = os2.sTypoAscender = os2.usWinAscent = height - descent
    hhea.descent = os2.sTypoDescender = -descent
    os2.usWinDescent = descent
    hhea.lineGap = os2.sTypoLineGap = 0
    font["post"].isFixedPitch = 1


def check_source(font, style):
    if "fvar" in font or font["OS/2"].usWeightClass != WEIGHTS[style][0]:
        raise ValueError(f"Expected matching static {style} inputs")


def draw(style):
    """Start with the Narrow cut and open selected counters halfway to Standard."""
    base_path, donor_path = sources(style)
    font = TTFont(base_path, recalcTimestamp=False)
    check_source(font, style)
    cell = font["hmtx"]["space"][0]
    with TTFont(donor_path) as donor, TTFont(sources(style, "Std")[0]) as wider:
        check_source(donor, style)
        amount = 0.5
        check_source(wider, style)
        margin = {200: 54, 300: 47, 400: 40, 500: 36, 600: 33,
                  700: 30, 800: 26}[WEIGHTS[style][0]]
        broaden_counters(font, wider, amount, cell, margin)
        # SemiBold inherits a static sxHeight of 600 from the variable
        # source, although its interpolated x reaches 610.
        font["OS/2"].sxHeight = glyph(font, "x").yMax
        customize_i(font, cell, offset=round(0.06 * cell))
        # Pull the f hook inside the cell so adjacent tall glyphs stay clear.
        hook = glyph(font, "f")
        hook.coordinates.translate((min(0, cell - margin - hook.xMax), 0))
        round_dots(font, donor)
        for ch in SWAPS:
            transplant(font, donor, ch, cell, wider, amount, margin)
    align_dots(font)
    customize_exclamation(font, cell)
    update_metrics(font, cell, SWAPS + ROOMIER + "!fı.\u0307")
    return font
