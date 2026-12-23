"""Draw the selected B1 exclamation mark and position runs inside the cell grid."""

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.misc.arrayTools import calcBounds
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otTraverse import dfs_base_table

# Even stroke widths from the reviewed B1 proof, centred on x = 325.
EXCLAM_WIDTHS = {200: 106, 300: 136, 400: 150, 500: 174, 600: 184, 700: 196, 800: 222}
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


def customize_exclamation(font, cell):
    """Keep the B1 stem top and gap, lifting the i dot clear of the baseline."""
    glyf = font["glyf"]
    points, ends, flags = glyf["i"].getCoordinates(glyf)
    start = ends[0] + 1
    dot = points[start:]
    left, low, right, high = calcBounds(dot)
    if len(ends) != 2 or right - left != high - low:
        raise ValueError("Expected a round dot on lowercase i")
    bottom = EXCLAM_BOTTOM
    mid = cell // 2
    width = EXCLAM_WIDTHS[font["OS/2"].usWeightClass]
    pen = TTGlyphPen(None)
    radius = width // 2
    handle = round(radius * (2**0.5 - 1))
    top = font["OS/2"].sCapHeight - 64
    tip = bottom + (high - low) + 150
    side = tip + radius
    left_edge, right_edge = mid - radius, mid + radius
    pen.moveTo((left_edge, top))
    pen.lineTo((right_edge, top))
    pen.lineTo((right_edge, side))
    pen.qCurveTo((right_edge, side - handle), (mid + handle, tip), (mid, tip))
    pen.qCurveTo((mid - handle, tip), (left_edge, side - handle), (left_edge, side))
    pen.closePath()
    mark = pen.glyph()
    for x, y in dot:
        mark.coordinates.append((round(x + mid - (left + right) / 2), y - low + bottom))
    mark.flags.extend(flag & 1 for flag in flags[start:])
    mark.endPtsOfContours.append(len(mark.coordinates) - 1)
    mark.numberOfContours += 1
    glyf[font.getBestCmap()[ord("!")]] = mark
    disable_double_exclamation(font)
    position_exclamations(font)
    font["OS/2"].usMaxContext = maxCtxFont(font)
