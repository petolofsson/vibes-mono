"""Build and check the nine Vibes Mono U+0021 proofs without changing any TTFs."""

import base64
import html
import json
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, features
from ttfautohint import ttfautohint

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/exclamation"
WEIGHTS = dict(zip(range(200, 801, 100),
                   "ExtraLight Light Regular Medium SemiBold Bold ExtraBold".split()))
# Freeze the widths from the reviewed proof so B1 can be redrawn independently
# of the original exclamation mark. Even widths centre exactly on x = 325.
STEM_WIDTHS = {200: 106, 300: 136, 400: 150, 500: 174, 600: 184, 700: 196, 800: 222}
LENGTHS = {"Short": -64, "Standard": 0, "Long": 64}
ENDINGS = ("Flat", "Rounded", "Concave")
# Index zero is the shipped glyph. The rest map to ss01 through ss09.
NAMES = ["1.020"] + [f"{end} · {length}" for end in ENDINGS for length in LENGTHS]
IDS = ["v1.02"] + [f"{letter}{i}" for letter in "ABC" for i in range(1, len(LENGTHS) + 1)]
TITLE = "Stem lengths"
EPOCH = 1797033600  # Match the release to keep all generated data reproducible.


def stem_config(number):
    """Each ending has three consecutive sets, ordered from short to long."""
    end, length = divmod(number - 1, len(LENGTHS))
    return ENDINGS[end], list(LENGTHS.values())[length]


def bounds(points):
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs), max(ys)


def draw_stem(pen, mid, width, top, bottom, *, ending):
    """Keep the same stem bounds for a flat end and two mirrored arcs."""
    left = round(mid - width / 2)
    radius = mid - left
    right = mid + radius
    pen.moveTo((left, top))
    pen.lineTo((right, top))
    if ending == "Flat":
        pen.lineTo((right, bottom))
        pen.lineTo((left, bottom))
    elif ending in ("Rounded", "Concave"):
        # Flip only the end of the stroke. The bottom of the rounded tip
        # becomes the crown of the hollow, with the same radius and depth.
        side, middle = bottom + radius, bottom
        handle = round(radius * (2**0.5 - 1))
        if ending == "Concave":
            side, middle = middle, side
        control = side + (handle if middle > side else -handle)
        pen.lineTo((right, side))
        pen.qCurveTo((right, control), (mid + handle, middle), (mid, middle))
        pen.qCurveTo((mid - handle, middle), (left, control), (left, side))
    else:
        raise ValueError(f"Unknown stem ending {ending!r}")
    pen.closePath()


def draw_exclamation(font, number, *, dot_bottom=None):
    """Draw clockwise in the 1000-unit em, preserving the original 650-unit cell."""
    g = font["glyf"]
    mid = font["hmtx"]["exclam"][0] // 2
    cap = font["OS/2"].sCapHeight
    width = STEM_WIDTHS[font["OS/2"].usWeightClass]
    # Reuse the actual round, weight-matched tittle of i. Its diameter grows
    # more slowly than the almost square dot on the original exclamation mark.
    ipoints, ends, flags = g["i"].getCoordinates(g)
    dot = ipoints[ends[0] + 1:]
    dx, dy, xmax, ymax = bounds(dot)
    diameter = ymax - dy
    assert diameter == xmax - dx and len(ends) == 2
    radius = diameter / 2
    bottom = g["period"].yMin if dot_bottom is None else dot_bottom
    dot_top = bottom + diameter
    ending, offset = stem_config(number)
    pen = TTGlyphPen(None)
    draw_stem(pen, mid, width, cap + offset, dot_top + 150, ending=ending)

    # Keep the contour points of i intact, including the off-curve controls.
    glyph = pen.glyph()
    for x, y in dot:
        glyph.coordinates.append((round(x - dx + mid - radius), y - dy + bottom))
    glyph.flags.extend([v & 1 for v in flags[ends[0] + 1:]])
    glyph.endPtsOfContours.append(len(glyph.coordinates) - 1)
    glyph.numberOfContours += 1
    glyph.recalcBounds(g)
    return glyph


def edges(glyph):
    # The dot is always the last contour, on the original and the alternates.
    split = glyph.endPtsOfContours[-2] + 1
    return bounds(glyph.coordinates[:split])[1], bounds(glyph.coordinates[split:])[3]


def gap(glyph):
    base, top = edges(glyph)
    return base - top


def encode(font):
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()


def make_weight(weight):
    style = WEIGHTS[weight]
    source = ROOT / "fonts/ttf" / f"VibesMono-{style}.ttf"
    with TTFont(source, checkChecksums=2, recalcTimestamp=False) as f:
        assert f["head"].unitsPerEm == 1000 and f["OS/2"].usWeightClass == weight
        assert f["post"].isFixedPitch and f["hmtx"]["exclam"][0] == 650
        # Use the same outlines and metrics as v1.02. Remove ligatures so a
        # != or !! sequence always shows the actual U+0021 under inspection.
        for table in ("GSUB", "GPOS", "GDEF", "meta"):
            if table in f:
                del f[table]
        options = subset.Options()
        options.hinting = False
        options.glyph_names = True
        options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 8, 9, 11, 13, 14, 16, 17]
        ss = subset.Subsetter(options)
        ss.populate(unicodes=f.getBestCmap().keys())
        ss.subset(f)
        style_rules = []
        order = list(f.getGlyphOrder())
        measurements = [gap(f["glyf"]["exclam"])]
        for n in range(1, len(NAMES)):
            name = f"exclam.ss{n:02}"
            new = draw_exclamation(f, n)
            assert 0 < new.xMin < new.xMax < 650
            assert new.yMax == f["OS/2"].sCapHeight + stem_config(n)[1]
            assert new.yMax < f["hhea"].ascent
            assert new.numberOfContours == 2 and gap(new) == 150
            ap = AreaPen(None)
            new.draw(ap, f["glyf"])
            assert ap.value < 0
            measurements.append(gap(new))
            f["glyf"][name] = new
            f["hmtx"][name] = 650, new.xMin
            order.append(name)
            style_rules.append(f"feature ss{n:02} {{ sub exclam by {name}; }} ss{n:02};")
        f.setGlyphOrder(order)
        addOpenTypeFeaturesFromString(f, "languagesystem DFLT dflt; languagesystem latn dflt; " + " ".join(style_rules))
        names = f["name"]
        family = "Vibes Mono Punctuation Proof"
        postscript = f"VibesMonoPunctuationProof-{style}"
        proof_names = {
            1: family, 2: style, 3: f"Proof;{postscript}", 4: f"{family} {style}",
            5: "Version 1.020; Exclamation proof", 6: postscript, 16: family, 17: style,
        }
        for nid, value in proof_names.items():
            names.setName(value, nid, 3, 1, 0x409)
        # Rehint only the in-memory proof. No installable font is exported.
        data = ttfautohint(in_buffer=encode(f), no_info=True, epoch=EPOCH)
    with TTFont(BytesIO(data), checkChecksums=2, recalcTimestamp=False) as f:
        f.ensureDecompiled()
        assert {v[0] for v in f["hmtx"].metrics.values()} == {650}
        assert f["post"].isFixedPitch and f["name"].getBestFamilyName() == family
        assert f["name"].getDebugName(13) and f["name"].getDebugName(0)
        assert [gap(f["glyf"][name]) for name in proof_glyphs()] == measurements
        f.flavor = "woff"
        woff = encode(f)
    return data, woff, measurements


@lru_cache(maxsize=256)
def face(weight, size):
    return ImageFont.truetype(BytesIO(fonts[weight][0]), size)


def set_for(number):
    return [f"ss{number:02}"] if number else []


def ink(sample, size, weight, number):
    return face(weight, size).getmask(sample, features=set_for(number))


def separated(mask, center):
    """Look near the predicted dot gap, allowing for hinting.

    The centre comes from font coordinates and the raster's actual baseline.
    Allow one pixel of displacement for rounding and hinting. Test the darkest
    pixel across the row so a partial gap cannot pass.
    """
    width, height = mask.size
    data = bytes(mask)
    rows = [max(data[i:i+width]) for i in range(0, len(data), width)]
    band = [i for i in range(1, height-1) if abs(i + .5 - center) <= 1.05]
    y = min(band, key=rows.__getitem__)
    return rows[y] < 26 and max(rows[:y]) >= 128 and max(rows[y+1:]) >= 128


def proof_glyphs():
    return ["exclam"] + [f"exclam.ss{n:02}" for n in range(1, len(NAMES))]


def check_stems(font):
    """Changing length moves only the top. Rounding must leave the dot alone."""
    marks = [font["glyf"][g] for g in proof_glyphs()[1:]]
    reference = marks[0]
    for n, mark in enumerate(marks, 1):
        ending, offset = stem_config(n)
        split = mark.endPtsOfContours[0] + 1
        assert mark.numberOfContours == 2 and gap(mark) == 150
        assert mark.coordinates[split:] == reference.coordinates[4:]
        assert mark.flags[split:] == reference.flags[4:]
        (left, top), (right, high) = mark.coordinates[:2]
        assert left + right == 650 and top == high == 800 + offset
        assert right - left == STEM_WIDTHS[font["OS/2"].usWeightClass]
        assert (left, right) == (reference.coordinates[0][0], reference.coordinates[1][0])
        first = marks[ENDINGS.index(ending) * len(LENGTHS)]
        assert mark.coordinates[2:] == first.coordinates[2:]
        bottom, _ = edges(mark)
        if ending == "Concave":
            # Each control and endpoint must mirror the corresponding B cut.
            convex = marks[n - 1 - len(LENGTHS)]
            assert split == 9 and mark.flags == convex.flags
            assert mark.coordinates[2] == (right, bottom)
            assert mark.coordinates[5] == (325, bottom + right - 325)
            assert mark.coordinates[8] == (left, bottom)
            reflection = 2 * bottom + right - 325
            assert list(mark.coordinates[2:split]) == [
                (x, reflection - y) for x, y in convex.coordinates[2:split]
            ]
        elif ending == "Rounded":
            assert split == 9 and mark.coordinates[5] == (325, bottom)
            assert mark.coordinates[2] == (right, bottom + right - 325)
            assert mark.coordinates[8] == (left, bottom + right - 325)
            assert all(not (mark.flags[k] & 1) for k in (3, 4, 6, 7))
        else:
            assert split == 4 and list(mark.coordinates[2:4]) == [(right, bottom), (left, bottom)]


def proof_test():
    assert IDS[4] == "B1" and stem_config(4) == ("Rounded", -64)
    passed = [0 for _ in NAMES]
    sizes = range(12, 25)
    for weight, style in WEIGHTS.items():
        with TTFont(BytesIO(fonts[weight][0])) as f:
            centers = [sum(edges(f["glyf"][g])) / 2 for g in proof_glyphs()]
            check_stems(f)
        pixels = [bytes(ink("!", 100, weight, n)) for n in range(len(NAMES))]
        assert len(set(pixels)) == len(NAMES)
        for n in range(1, len(NAMES)):
            assert bytes(ink("i1|l", 30, weight, 0)) == bytes(ink("i1|l", 30, weight, n))
        for size in sizes:
            # The control must look identical to the released font at this size.
            original = ImageFont.truetype(ROOT / "fonts/ttf" / f"VibesMono-{style}.ttf", size)
            control = ink("!", size, weight, 0)
            reference = original.getmask("!")
            assert reference.size == control.size and bytes(reference) == bytes(control)
            for n, center in enumerate(centers):
                top = face(weight, size).getbbox("!", anchor="ls", features=set_for(n))[1]
                passed[n] += separated(ink("!", size, weight, n), -top - size * center / 1000)
                if n:
                    # Check actual runs, including spacing introduced by the shaper.
                    length = face(weight, size).getlength
                    for count in (3, 5):
                        assert length("!" * count, features=set_for(n)) == count * length(" ")
    total = len(WEIGHTS) * len(sizes)
    for label, name, count in zip(IDS, NAMES, passed):
        print(f"{label}  {name:<18} {count}/{total} show a row with at most 10% ink, sizes 12–24 px")
    assert all(count == total for count in passed[1:])
    return passed, total


PAPER = "#161619"
MILK = "#f6f1e7"
ASH = "#b0aeb6"
ROSE = "#ff859c"
RULE = "#403f45"
LEVELS = [3, 4, 7, 9, 4, 3, 9, 11, 5, 6]


def specimen():
    """Lay out the three lengths of each stem on a shared baseline."""
    cell = 242
    group = cell * len(LENGTHS)
    size = (88 + group * len(ENDINGS), 980)
    image = Image.new("RGB", size, PAPER)
    draw = ImageDraw.Draw(image, mode="RGBA")
    right = image.width - 44

    def label(x, y, text, size, weight=400, color=MILK, align="ls", n=0):
        draw.text((x, y), text, font=face(weight, size), anchor=align,
                  fill=color, features=set_for(n))

    def line(y, color=RULE, left=44):
        draw.line((left, y, right, y), fill=color)

    # The ten columns match the block counts in the original artwork.
    for j, height in enumerate(LEVELS):
        x = 46 + j * 8
        for k in range(height):
            y = 81 - 5*k
            draw.rectangle((x, y-3, x+5, y), ROSE if k < height-1 else "#ac6875")
    label(146, 69, "vibes mono", 35, 700)
    label(right, 65, "U+0021   /   " + TITLE.upper(), 18, 500, ROSE, "rs")
    line(108)
    for i, end in enumerate(ENDINGS):
        x = 44 + i * group
        if i:
            draw.line((x, 130, x, 895), fill=RULE)
        label(x + group//2, 160, end + " end", 26, 600, MILK, "ms")
    for y in (515, 756, 910):
        line(y)
    # A common baseline and cap line make the height changes visible.
    for y in (264, 472):
        for x in range(44, right, 8):
            draw.line((x, y, x+3, y), fill="#434249")
    for n in range(1, len(NAMES)):
        x = 44 + cell//2 + cell*(n-1)
        length = NAMES[n].split(" · ")[1]
        label(x, 207, f"{IDS[n]}  {length}", 18, 500, ROSE, "ms")
        for baseline, text, size in [
            (472, "!", 260), (606, "!!!", 80), (667, "Yes!", 40),
            (707, "Wait!!!!!", 24), (735, "if (!ok) !!x", 16),
        ]:
            label(x, baseline, text, size, 400, "#ffffff", "ms", n)
        for j, weight in enumerate(WEIGHTS):
            center = x + (j-3)*30
            label(center, 834, "!", 42, weight, "#ffffff", "ms", n)
            label(center, 868, str(weight), 12, 400, ASH, "ms")
    label(44, 954, "Standard lines up with capitals. Short and long move the top by ±1.02 px at 16 px.", 15, 400, ASH)
    label(right, 954, "2.40 px gap at 16 px", 15, 500, ASH, "rs")
    image.save(OUT / "exclamation.png")


def raster_samples(weight, size, numbers, length):
    """Keep the original greyscale values and align the stems at the dot."""
    masks = [ink("!" * length, size, weight, n) for n in numbers]
    tallest = max(mask.size[1] for mask in masks)
    samples = []
    for mask in masks:
        width, height = mask.size
        # Only the top edge moves. Equal canvas heights keep pixel zoom equal.
        padding = tallest - height
        pixels = bytes(width * padding) + bytes(mask)
        samples.append([width, height + padding, base64.b64encode(pixels).decode("ascii")])
    return samples


def interactive(counts, total):
    css = []
    samples = {}
    # Keep the release as a hidden control when comparing runs of punctuation.
    visible = list(range(1, len(NAMES)))
    for weight, (_, woff, gaps) in fonts.items():
        src = base64.b64encode(woff).decode("ascii")
        css.append(f"@font-face{{font-family:Proof;font-weight:{weight};"
                   f"src:url(data:font/woff;base64,{src}) format('woff')}}")

        def rasters(length):
            return {size: raster_samples(weight, size, visible, length)
                    for size in range(12, 25)}

        samples[weight] = dict(name=WEIGHTS[weight], gap=[gaps[n] for n in visible],
                               pixels=rasters(1))
        samples[weight]["runs"] = {length: rasters(length) for length in (3, 5)}
    data = dict(names=NAMES[1:], ids=IDS[1:], sets=visible, counts=counts[1:],
                total=total, samples=samples, offsets=[stem_config(n)[1] for n in visible])
    mark = "".join(f'<path d="M{3 + 8*i} 55v-{5*h}"/>' for i, h in enumerate(LEVELS))
    template = Path(__file__).with_name("exclamation.html").read_text()
    ofl = html.escape((ROOT / "OFL.txt").read_text())
    page = (template.replace("%%FONTS%%", "\n".join(css))
            .replace("%%MARK%%", mark)
            .replace("%%TITLE%%", TITLE)
            .replace("%%DATA%%", json.dumps(data, separators=(",", ":")))
            .replace("%%LICENSE%%", ofl))
    (OUT / "index.html").write_text(page)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the proof checks are enabled.")
    if not features.check("raqm"):
        raise SystemExit("Pillow needs libraqm for OpenType stylistic sets.")
    fonts = {w: make_weight(w) for w in WEIGHTS}
    results = proof_test()
    OUT.mkdir(exist_ok=True, parents=True)
    specimen()
    interactive(*results)
    print(f"Open {OUT / 'index.html'}")
