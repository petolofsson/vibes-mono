"""Package the standard fonts and a seven-weight Nerd Font collection offline."""

from copy import copy
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTCollection, TTFont

from build import COPYRIGHT, TTF, VERSION
from design import ROOT, WEIGHTS

OUT = ROOT / "build/release"
SYMBOLS = ROOT / "sources/nerd-fonts"
FAMILY = "VibesMono Nerd Font"
# Applications that open only the first face should get Regular.
STYLES = ["Regular", *(s for s in WEIGHTS if s != "Regular")]
STANDARD = [TTF / f"VibesMono-{s}.ttf" for s in STYLES]


def add_icons(font, style, symbols):
    text = font.getBestCmap()
    icons = symbols.getBestCmap()
    order = list(font.getGlyphOrder())
    outlines = font["glyf"]
    metrics = font["hmtx"].metrics
    for code, name in sorted(icons.items()):
        if code in text:
            # Join the terminal rules and blocks edge to edge.
            if not 0x2500 <= code <= 0x259F or name != text[code]:
                raise ValueError(f"Unexpected overlap at U+{code:04X}")
        elif name in metrics:
            raise ValueError(f"Duplicate glyph {name}")
        else:
            order.append(name)
        outlines.glyphs[name] = symbols["glyf"][name]
        metrics[name] = symbols["hmtx"][name]
    font.setGlyphOrder(order)
    FontBuilder(font=font).setupCharacterMap(text | icons)
    # Include the supplementary planes for Unicode-platform readers too.
    full = copy(next(t for t in font["cmap"].tables if t.format == 12))
    full.platformID, full.platEncID = 0, 4
    font["cmap"].tables.append(full)
    font["OS/2"].recalcUnicodeRanges(font)

    ps = f"VibesMonoNerdFont-{style}"
    entries = {
        0: COPYRIGHT + " Copyright (c) 2014, Ryan L McIntyre (Nerd Fonts)",
        1: FAMILY, 2: style, 3: f"{VERSION};NONE;{ps}",
        4: f"{FAMILY} {style}", 5: f"Version {VERSION};Nerd Fonts 3.5.1",
        6: ps, 16: FAMILY, 17: style,
    }
    for key, value in entries.items():
        font["name"].setName(value, key, 3, 1, 0x409)


def verify(face, style, base, symbols):
    names = face["name"]
    if (names.getBestFamilyName(), names.getBestSubFamilyName()) != (FAMILY, style):
        raise ValueError(f"{style} family mismatch")
    if face["OS/2"].usWeightClass != WEIGHTS[style][0] or not face["post"].isFixedPitch:
        raise ValueError(f"{style} weight or pitch changed")
    if {w for w, _ in face["hmtx"].metrics.values()} != {650}:
        raise ValueError(f"{style} invalid cell width")
    icons = symbols.getBestCmap()
    cmap = face.getBestCmap()
    if len(cmap) != 11663 or cmap != base.getBestCmap() | icons:
        raise ValueError(f"{style} coverage mismatch")
    for tag in ("GSUB", "GPOS", "GDEF", "fpgm", "prep", "cvt "):
        if face.reader[tag] != base.reader[tag]:
            raise ValueError(f"{style} changed {tag}")
    # Original glyph IDs must stay valid for the layout tables and composite glyphs.
    if face.getGlyphOrder()[:len(base.getGlyphOrder())] != base.getGlyphOrder():
        raise ValueError(f"{style} text glyph order changed")
    symbol_names = set(icons.values())
    for name in face.getGlyphOrder():
        source = symbols if name in symbol_names else base
        if (face["hmtx"][name] != source["hmtx"][name] or
                face["glyf"].get(name).compile(face["glyf"]) !=
                source["glyf"].get(name).compile(source["glyf"])):
            raise ValueError(f"{style} changed {name}")
    print(f"{style} verified {len(cmap)} code points", flush=True)


def package(filename, files):
    with ZipFile(OUT / filename, "w") as archive:
        for path in files:
            info = ZipInfo(path.name)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)


def release():
    OUT.mkdir(parents=True, exist_ok=True)
    ttc = OUT / "VibesMonoNerdFont.ttc"
    with TTFont(SYMBOLS / "Symbols.ttf", checkChecksums=2) as symbols:
        with TTCollection() as collection:
            for style, path in zip(STYLES, STANDARD, strict=True):
                face = TTFont(path, checkChecksums=2, recalcTimestamp=False)
                collection.fonts.append(face)
                add_icons(face, style, symbols)
            collection.save(ttc)
        with TTCollection(ttc, checkChecksums=2) as result:
            for face, style, path in zip(result.fonts, STYLES, STANDARD, strict=True):
                with TTFont(path) as base:
                    verify(face, style, base, symbols)
    package("VibesMono.zip", [ROOT / "OFL.txt", *STANDARD])
    nerd_files = [ROOT / "OFL.txt", SYMBOLS / "LICENSES.txt", ttc]
    package("VibesMonoNerdFont.zip", nerd_files)
    directory = ROOT / "fonts/nerd-font"
    directory.mkdir(parents=True, exist_ok=True)
    for path in nerd_files:
        copyfile(path, directory / path.name)


if __name__ == "__main__":
    release()
