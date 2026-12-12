"""Verify the shipped fonts and compare coverage with Google's pinned Latin Core list."""

from hashlib import sha256
from pathlib import Path
from sys import argv
from urllib.request import urlopen

from fontTools.ttLib import TTFont

from build import TTF, check
from design import WEIGHTS, draw

URL = ("https://raw.githubusercontent.com/googlefonts/glyphsets/"
       "0ac0e515473e39247683ed473fd74728671e2364/data/results/nam/GF_Latin_Core.nam")
DIGEST = "26936a4812ff33ee62a2e8156b9976173755909be84138ca4794a33f123b7d18"


def latin_core():
    if len(argv) == 2:
        data = Path(argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected Latin Core file")
    return {int(line.split()[0], 16) for line in data.splitlines() if line.startswith(b"0x")}


if __name__ == "__main__":
    required = latin_core()
    for style in WEIGHTS:
        with draw(style) as design, TTFont(TTF / f"VibesMono-{style}.ttf", checkChecksums=2) as font:
            check(font, design, style)
            missing = required.difference(font.getBestCmap())
            if missing:
                raise ValueError(f"{style} lacks {sorted(missing)}")
    print(f"All {len(WEIGHTS)} weights cover all {len(required)} Latin Core code points")
