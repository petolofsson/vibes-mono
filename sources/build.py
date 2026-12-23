"""Export the scripted design as UFO, compile with fontmake and check the result."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from fontmake.font_project import FontProject
from fontTools.ttLib import TTFont, newTable
from ttfautohint import ttfautohint
from ufo2ft.filters.decomposeTransformedComponents import DecomposeTransformedComponentsFilter
from ufoLib2 import Font

from design import FAMILY, ROOT, WEIGHTS, draw, sources

VERSION = "1.020"
TTF = ROOT / "fonts/ttf"
EPOCH = 1797033600  # 2026-12-12 UTC. Use a fixed timestamp for repeatable builds.
COPYRIGHT = " ".join((ROOT / "OFL.txt").read_text().split("\n\n", 1)[0].splitlines())
LICENSE = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
           "This license is available with a FAQ at: https://openfontlicense.org")
PROJECT = "https://github.com/petolofsson/vibes-mono"


def export_ufo(design, style, destination):
    """Use a point pen to keep each quadratic control point at its original position."""
    ufo = Font()
    info = ufo.info
    info.familyName, info.styleName = FAMILY, style
    info.styleMapFamilyName = FAMILY if style in ("Regular", "Bold") else f"{FAMILY} {style}"
    info.styleMapStyleName = "bold" if style == "Bold" else "regular"
    info.versionMajor, info.versionMinor = map(int, VERSION.split("."))
    info.unitsPerEm = design["head"].unitsPerEm
    info.ascender, info.descender = design["hhea"].ascent, design["hhea"].descent
    info.capHeight, info.xHeight = design["OS/2"].sCapHeight, design["OS/2"].sxHeight
    info.openTypeOS2WeightClass = WEIGHTS[style][0]
    info.openTypeOS2WidthClass = 5
    info.openTypeOS2Type = []  # Allow installable embedding under the OFL.
    info.openTypeOS2Panose = [2, 11, 0, 9, 2, 0, 0, 0, 0, 4]
    info.openTypeOS2TypoAscender, info.openTypeOS2TypoDescender = info.ascender, info.descender
    info.openTypeOS2WinAscent, info.openTypeOS2WinDescent = info.ascender, -info.descender
    info.openTypeHheaAscender, info.openTypeHheaDescender = info.ascender, info.descender
    info.openTypeHheaLineGap = info.openTypeOS2TypoLineGap = 0
    info.openTypeHeadCreated = "2026/12/12 00:00:00"
    info.openTypeOS2VendorID = "NONE"
    info.postscriptIsFixedPitch = True
    info.copyright = COPYRIGHT
    info.openTypeNameLicense = LICENSE
    info.openTypeNameLicenseURL = "https://openfontlicense.org"
    info.openTypeNameManufacturer = "Vibes Mono Project"
    info.openTypeNameManufacturerURL = PROJECT
    ufo.glyphOrder = design.getGlyphOrder()
    outlines = design["glyf"]
    for name in ufo.glyphOrder:
        glyph = ufo.newGlyph(name)
        glyph.width = design["hmtx"][name][0]
        outlines[name].drawPoints(glyph.getPointPen(), outlines)
    for code, name in sorted(design.getBestCmap().items()):
        ufo[name].unicodes.append(code)
    # The variable source uses rotated accents in the 600 cut.
    DecomposeTransformedComponentsFilter()(ufo)
    ufo.save(destination, overwrite=True)


def finish(font, design, style):
    # The upstream lookups contain glyph IDs. They remain valid because fontmake
    # preserves the source glyph order, which we check before copying any tables.
    if font.getGlyphOrder() != design.getGlyphOrder():
        raise ValueError(f"{style} glyph order changed during compilation")
    for tag in ("GDEF", "GPOS", "GSUB"):
        font[tag] = design[tag]
    names = font["name"]
    names.names = [n for n in design["name"].names if n.nameID >= 256]
    ps = f"VibesMono-{style}"
    linked = style in ("Regular", "Bold")
    with TTFont(sources(style)[1]) as donor:
        designers = design["name"].getDebugName(9) + ", " + donor["name"].getDebugName(9)
    entries = {
        0: COPYRIGHT, 1: FAMILY if linked else f"{FAMILY} {style}",
        2: style if linked else "Regular", 3: f"{VERSION};NONE;{ps}",
        4: f"{FAMILY} {style}", 5: f"Version {VERSION}", 6: ps,
        8: "Vibes Mono Project", 9: designers + ", petolofsson",
        11: PROJECT, 13: LICENSE, 14: "https://openfontlicense.org",
    }
    if not linked:
        entries.update({16: FAMILY, 17: style})
    for key, value in entries.items():
        names.setName(value, key, 3, 1, 0x409)

    font["OS/2"].fsSelection |= (1 << 7) | (1 << 8)  # Use typo metrics and WWS naming.
    font["OS/2"].usMaxContext = design["OS/2"].usMaxContext
    font["head"].flags |= 1 << 3  # Round hinted sizes to integer pixels per em.
    font["head"].created = font["head"].modified = EPOCH + 2082844800
    font["meta"] = newTable("meta")
    font["meta"].data = {"dlng": "Latn, Cyrl", "slng": "Latn, Cyrl"}


def geometry(font, name):
    """Compare expanded outlines, ignoring component depth and hint flags."""
    points, ends, flags = font["glyf"][name].getCoordinates(font["glyf"])
    # The UFO compiler can rotate a closed contour to start on a curve.
    # Canonicalize only that starting index, preserving winding and controls.
    contours = []
    start = 0
    for end in ends:
        ring = [(*points[i], flags[i] & 1) for i in range(start, end + 1)]
        first = min(ring)
        contours.append(min(ring[i:] + ring[:i] for i, p in enumerate(ring) if p == first))
        start = end + 1
    return contours


def check_alignment(font, style):
    glyf = font["glyf"]
    height = glyf["x"].yMax
    if font["OS/2"].sxHeight != height or glyf["u"].yMax != height:
        raise ValueError(f"{style} inconsistent x-height")
    # Rounded bowls overshoot x-height. Check only the flat tops of the stems.
    for name in "gpq":
        if not any(a[1] == b[1] == height for ring in geometry(font, name)
                   for a, b in zip(ring, ring[1:] + ring[:1])):
            raise ValueError(f"{style} misplaced {name} stem")
    if geometry(font, "i") != geometry(font, "i.loclTRK") or glyf["i"].yMax != glyf["j"].yMax:
        raise ValueError(f"{style} inconsistent dots")
    stem, dot = geometry(font, "i")
    foot = [x for x, y, _ in stem if y == 0]
    points = [x for x, _, _ in dot]
    if abs(min(foot) + max(foot) - min(points) - max(points)) > 1:
        raise ValueError(f"{style} dot off center by more than half a unit")


def check(font, design, style):
    font.ensureDecompiled()
    check_alignment(font, style)
    names, os2, hhea = font["name"], font["OS/2"], font["hhea"]
    if (names.getBestFamilyName(), names.getBestSubFamilyName()) != (FAMILY, style):
        raise ValueError(f"{style} family or style mismatch")
    if names.getDebugName(5) != f"Version {VERSION}" or round(font["head"].fontRevision, 3) != float(VERSION):
        raise ValueError(f"{style} release version mismatch")
    if os2.usWeightClass != WEIGHTS[style][0] or not font["post"].isFixedPitch:
        raise ValueError(f"{style} weight or fixed-pitch flag mismatch")
    if (font.getBestCmap() != design.getBestCmap()
            or font.getGlyphOrder() != design.getGlyphOrder()
            or not set(range(32, 127)) <= font.getBestCmap().keys()):
        raise ValueError(f"{style} glyph set changed")
    if (hhea.ascent, hhea.descent, hhea.lineGap) != (1152, -288, 0) or (
            os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap,
            os2.usWinAscent, os2.usWinDescent) != (1152, -288, 0, 1152, 288):
        raise ValueError(f"{style} line spacing changed")
    if font["head"].yMax > hhea.ascent or font["head"].yMin < hhea.descent:
        raise ValueError(f"{style} clipping risk")
    if names.getDebugName(0) != COPYRIGHT or names.getDebugName(13) != LICENSE:
        raise ValueError(f"{style} missing credit or license")
    for tag in ("GDEF", "GPOS", "GSUB"):
        if font.reader[tag] != design.getTableData(tag):
            raise ValueError(f"{style} changed layout table {tag}")
    if os2.fsType or os2.panose.bProportion != 9:
        raise ValueError(f"{style} embedding or monospace metadata mismatch")
    for name in font.getGlyphOrder():
        if font["hmtx"][name][0] != 650 or font["hmtx"][name] != design["hmtx"][name]:
            raise ValueError(f"{style} metrics mismatch in {name}")
        if geometry(font, name) != geometry(design, name):
            raise ValueError(f"{style} outline mismatch in {name}")
    print(f"{style} passed for {len(font.getGlyphOrder())} glyphs", flush=True)


def build(style):
    stem = f"VibesMono-{style}"
    ufo = ROOT / "sources" / f"{stem}.ufo"
    with draw(style) as design, TemporaryDirectory() as work:
        export_ufo(design, style, ufo)
        compiled = Path(work) / f"{stem}.ttf"
        FontProject().run_from_ufos(
            [str(ufo)], output=["ttf"], output_path=str(compiled),
            use_production_names=False, remove_overlaps=False, reverse_direction=False,
            flatten_components=True, generate_GDEF=False, feature_writers=[],
        )
        with TTFont(compiled, recalcTimestamp=False) as font:
            finish(font, design, style)
            buf = BytesIO()
            font.save(buf)
        # Rehint the whole family after editing. Point numbers from the upstream
        # binaries no longer describe the modified outlines.
        data = ttfautohint(in_buffer=buf.getvalue(), no_info=True, epoch=EPOCH)
        with TTFont(BytesIO(data), checkChecksums=2) as final:
            check(final, design, style)
        (TTF / compiled.name).write_bytes(data)


if __name__ == "__main__":
    TTF.mkdir(parents=True, exist_ok=True)
    for style in WEIGHTS:
        build(style)
