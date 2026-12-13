"""Build the raised B1 spacing candidate separately from the 1.000 release."""

import re
from io import BytesIO

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otTraverse import dfs_base_table
from PIL import Image, ImageDraw, ImageFont, features

from exclamation import (
    ASH, IDS, MILK, OUT, PAPER, ROOT, ROSE, RULE, WEIGHTS, draw_exclamation, encode, gap,
)

NO_LIGATURES = ["-liga", "-calt", "-clig"]
EXCLAM_BOTTOM = 30  # 0.48 px above the baseline at 16 px.
EXCLAM_TIGHTEN = 80  # Reduce the optical pitch from 650 to 570 units.
EXCLAM_MAX_SHIFT = 160  # Leave at least 54 units clear even in ExtraBold.
EXCLAM_MAX_RUN = 9


def disable_double_exclamation(font):
    """Keep !! on the grid without disabling !=, !== or other coding ligatures."""
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    # Martian substitutes a spacer then a tightly drawn pair. Remove the
    # dedicated context from calt, leaving the shared spacer lookup intact.
    # Lookup indices differ in SemiBold.
    pairs = {i for i, lookup in enumerate(lookups)
             if any(getattr(sub, "mapping", {}).get("exclam") == "exclam_exclam.liga"
                    for sub in lookup.SubTable)}
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag != "calt":
            continue
        indices = record.Feature.LookupListIndex
        contexts = [i for i in indices if any(
            path[-1].value.LookupListIndex in pairs
            for path in dfs_base_table(lookups[i]) if path[-1].name == "SubstLookupRecord"
        )]
        if len(contexts) != 1:
            raise ValueError("Expected one dedicated !! context in calt")
        indices.remove(contexts[0])
        record.Feature.LookupCount = len(indices)


def position_exclamations(font):
    """Center repeated marks inside their original cells, even with calt off."""
    # Match the entire run, longest first. Leave longer rows on the grid
    # instead of breaking them into groups separated by conspicuous gaps.
    rules = ["ignore pos exclam exclam', exclam'" + " exclam" * EXCLAM_MAX_RUN + ";"]
    for count in range(EXCLAM_MAX_RUN, 1, -1):
        half = min(EXCLAM_TIGHTEN // 2, EXCLAM_MAX_SHIFT // (count - 1))
        offsets = (half * (count - 1 - 2 * i) for i in range(count))
        rules.append("pos " + " ".join(f"exclam' <{dx} 0 0 0>" for dx in offsets) + ";")

    # Compile separately so feaLib doesn't replace the inherited mark anchors.
    extra = TTFont()
    extra.setGlyphOrder(font.getGlyphOrder())
    addOpenTypeFeaturesFromString(extra, "feature kern {\n" + "\n".join(rules) + "\n} kern;",
                                 tables=["GPOS"])
    added = extra["GPOS"].table
    gpos = font["GPOS"].table
    lookups = gpos.LookupList
    for path in dfs_base_table(added):
        if path[-1].name == "PosLookupRecord":
            path[-1].value.LookupListIndex += lookups.LookupCount
    kern, = added.FeatureList.FeatureRecord
    kern.Feature.LookupListIndex = [i + lookups.LookupCount for i in kern.Feature.LookupListIndex]
    lookups.Lookup.extend(added.LookupList.Lookup)
    lookups.LookupCount = len(lookups.Lookup)

    # 'kern' sorts before the base font's 'mark' and 'mkmk' features.
    features = gpos.FeatureList
    if any(record.FeatureTag <= "kern" for record in features.FeatureRecord):
        raise ValueError("Unexpected base positioning features")
    features.FeatureRecord.insert(0, kern)
    features.FeatureCount += 1
    for path in dfs_base_table(gpos.ScriptList):
        if path[-1].name in ("DefaultLangSys", "LangSys"):
            lang = path[-1].value
            lang.FeatureIndex = [0] + [i + 1 for i in lang.FeatureIndex]
            lang.FeatureCount += 1
            if lang.ReqFeatureIndex != 0xFFFF:
                lang.ReqFeatureIndex += 1


def candidate(style):
    """Use a separate family so the proof can coexist with the released fonts."""
    source = ROOT / "fonts/ttf" / f"VibesMono-{style}.ttf"
    with TTFont(source, checkChecksums=2, recalcTimestamp=False) as font:
        outlines = font["glyf"]
        outlines["exclam"] = draw_exclamation(font, IDS.index("B1"), dot_bottom=EXCLAM_BOTTOM)
        # Replacing a contour invalidates point references in dependent glyphs.
        changed = {"exclam"}
        while changed:
            for name in changed:
                glyph = outlines[name]
                glyph.removeHinting()
                glyph.recalcBounds(outlines)
                font["hmtx"][name] = 650, glyph.xMin
            changed = {name for name in font.getGlyphOrder() if outlines[name].isComposite()
                       and changed.intersection(outlines[name].getComponentNames(outlines))}
        disable_double_exclamation(font)
        position_exclamations(font)
        font["OS/2"].usMaxContext = maxCtxFont(font)

        family = "Vibes Mono Spacing Proof"
        ps = f"VibesMonoSpacingProof-{style}"
        linked = style in ("Regular", "Bold")
        names = {1: family if linked else f"{family} {style}", 2: style if linked else "Regular",
                 3: f"Proof;{ps}", 4: f"{family} {style}", 5: "Version 1.000; Spacing proof",
                 6: ps, 16: family, 17: style}
        for key, value in names.items():
            font["name"].setName(value, key, 3, 1, 0x409)
        return encode(font)


def check_mark_centers(style, data):
    """Measure the stems at half em scale, where each pixel spans two units."""
    font = ImageFont.truetype(BytesIO(data), 500)
    cell = round(2 * font.getlength(" "))
    for count in range(1, EXCLAM_MAX_RUN + 3):
        for kern in (True, False):
            settings = NO_LIGATURES + (["kern"] if kern else ["-kern"])
            mask = font.getmask("!" * count, features=settings)
            width = mask.size[0]
            row = bytes(mask)[10 * width:11 * width]
            centers = [m.start() + m.end() for m in re.finditer(rb"[\x80-\xff]+", row)]
            pitch = cell
            if kern and 1 < count <= EXCLAM_MAX_RUN:
                pitch -= min(EXCLAM_TIGHTEN, 2 * (EXCLAM_MAX_SHIFT // (count - 1)))
            first = (cell * count - pitch * (count - 1)) // 2
            expected = [first + pitch * i for i in range(count)]
            # A half-covered edge can round either way at this resolution.
            if (width * 2 != count * cell or len(centers) != count
                    or any(abs(x - y) > 1 for x, y in zip(centers, expected))):
                raise ValueError(f"{style} kern={kern}: expected {expected}, got {centers}")


def check(style, data):
    with TTFont(BytesIO(data), checkChecksums=2) as font:
        font.ensureDecompiled()
        mark = font["glyf"]["exclam"]
        assert (mark.yMin, mark.yMax, gap(mark)) == (30, 736, 150)
        assert font["post"].isFixedPitch and {w for w, _ in font["hmtx"].metrics.values()} == {650}
        assert font["name"].getBestFamilyName() == "Vibes Mono Spacing Proof"
        assert font["name"].getBestSubFamilyName() == style
        assert set(range(32, 127)) <= font.getBestCmap().keys()
        assert font["OS/2"].usMaxContext == maxCtxFont(font)
    check_mark_centers(style, data)
    for size in range(12, 25):
        face = ImageFont.truetype(BytesIO(data), size)
        for sample in ("!", "> !", "word!", "word!!", "word!!!", "!!!!!", "if (!!ok)"):
            plain = face.getmask(sample, features=NO_LIGATURES)
            shaped = face.getmask(sample)
            assert face.getlength(sample) == len(sample) * face.getlength(" ")
            assert plain.size == shaped.size and bytes(plain) == bytes(shaped)
        for op in ("!=", "!==", "->", "==="):
            assert bytes(face.getmask(op)) != bytes(face.getmask(op, features=NO_LIGATURES))


def specimen(data):
    """Compare the same raised mark with kerning off and on."""
    image = Image.new("RGB", (1120, 504), PAPER)
    draw = ImageDraw.Draw(image)
    for x, label, setting in ((48, "Full cell", "-kern"), (588, "Tighter spacing", "kern")):
        def line(y, text, size, color=MILK):
            face = ImageFont.truetype(BytesIO(data), size)
            draw.text((x, y), text, font=face, anchor="ls", fill=color,
                      features=NO_LIGATURES + [setting])

        line(60, label, 25, ROSE)
        line(100, "MEDIUM  /  LIGATURES OFF  /  " + ("KERNING ON" if setting == "kern"
                                                     else "KERNING OFF"), 15, ASH)
        draw.line((x, 240, x + 468, 240), fill=RULE)
        line(240, "x!!!x.", 116)
        line(307, "word!  word!!  word!!!", 31)
        line(370, "word!  word!!  word!!!", 14 * 96 / 72)
        line(414, "if (!ok || a != b) return !!retry;", 14 * 96 / 72)
        line(460, "!   !!   !!!   !!!!   !!!!!", 24, ROSE)
    image.save(OUT / "spacing.png")


if __name__ == "__main__":
    if not __debug__ or not features.check("raqm"):
        raise SystemExit("Run without -O and with Pillow built with libraqm.")
    OUT.mkdir(parents=True, exist_ok=True)
    for weight, style in WEIGHTS.items():
        data = candidate(style)
        check(style, data)
        (OUT / f"VibesMonoSpacingProof-{style}.ttf").write_bytes(data)
        if weight == 500:
            specimen(data)
        print(f"{style} passed with kerning and ligatures checked independently")
