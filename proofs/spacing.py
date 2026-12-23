"""Check actual release faces with kerning and coding ligatures toggled independently."""

import re
from io import BytesIO

from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, features

from exclamation import ASH, MILK, OUT, PAPER, ROOT, ROSE, RULE, WEIGHTS, edges, gap, separated

NO_LIGATURES = ["-liga", "-calt", "-clig"]
EXCLAM_TIGHTEN, EXCLAM_MAX_SHIFT, EXCLAM_MAX_RUN = 80, 160, 9


def check_mark_centers(style, data, index):
    """Measure the stems at half em scale, where each pixel spans two units."""
    font = ImageFont.truetype(BytesIO(data), 500, index=index)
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


def check(style, data, family="Vibes Mono", index=0):
    with TTFont(BytesIO(data), fontNumber=index, checkChecksums=2) as font:
        mark = font["glyf"]["exclam"]
        assert (mark.yMin, mark.yMax, gap(mark)) == (30, 736, 150)
        center = sum(edges(mark)) / 2
        assert font["post"].isFixedPitch and {w for w, _ in font["hmtx"].metrics.values()} == {650}
        assert font["name"].getBestFamilyName() == family
        assert font["name"].getBestSubFamilyName() == style
        assert set(range(32, 127)) <= font.getBestCmap().keys()
        assert font["OS/2"].usMaxContext == maxCtxFont(font)
    check_mark_centers(style, data, index)
    for size in range(12, 25):
        face = ImageFont.truetype(BytesIO(data), size, index=index)
        top = face.getbbox("!", anchor="ls")[1]
        assert separated(face.getmask("!"), -top - size * center / 1000), (style, size)
        for kern in ("kern", "-kern"):
            def ink(text, ligatures):
                mask = face.getmask(text, features=[kern, *ligatures])
                return mask.size, bytes(mask)

            for sample in ("!", "!!", "!!!", "!!!!!", "word!", "word!!", "if (!!ok)"):
                assert face.getlength(sample, features=[kern]) == len(sample) * face.getlength(" ")
                assert ink(sample, NO_LIGATURES) == ink(sample, ["calt"])
            for op in ("!=", "!==", "->", "==="):
                assert ink(op, NO_LIGATURES) != ink(op, ["calt"])
    print(f"{family} {style} passed at 12–24 px", flush=True)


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
        data = (ROOT / "fonts/ttf" / f"VibesMono-{style}.ttf").read_bytes()
        check(style, data)
        if weight == 500:
            specimen(data)
    collection = (ROOT / "fonts/nerd-font/VibesMonoNerdFont.ttc").read_bytes()
    styles = ["Regular", *(s for s in WEIGHTS.values() if s != "Regular")]
    for index, style in enumerate(styles):
        check(style, collection, "VibesMono Nerd Font", index)
