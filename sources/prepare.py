"""Recover or verify the pinned OFL inputs with python sources/prepare.py."""

from hashlib import sha256
from io import BytesIO
from urllib.request import urlopen
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from design import BASE, DONOR, ROOT, WEIGHTS, sources

WIDTHS = {"Nr": 87.5, "Std": 100}
GOOGLE = ("https://raw.githubusercontent.com/google/fonts/"
          "3a0be2fdd3252b377a0851f0ba01c3609f99b7ab/ofl/atkinsonhyperlegiblemono/")


def download(url, digest, cached):
    path = ROOT / ".venv" / cached
    if path.exists():
        data = path.read_bytes()
    else:
        with urlopen(url, timeout=60) as response:
            data = response.read()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected checksum for {url}")
    return data


def create_source(path, data):
    """Make setup repeatable, without overwriting existing sources."""
    if path.exists() and path.read_bytes() == data:
        return
    with path.open("xb") as file:
        file.write(data)


def static_semibold(variable, width):
    """Freeze the missing 600 cut from the same Martian Mono release."""
    weight, suffix = WEIGHTS["SemiBold"]
    font = instantiateVariableFont(variable, {"wght": weight, "wdth": WIDTHS[width]})
    # The variable release has no named 600 instance. Discard its default
    # style labels and variable axes, keeping the GSUB feature names.
    del font["STAT"]
    names = font["name"]
    names.removeNames(nameID=25)
    style = f"{width} {suffix}"
    full = f"Martian Mono {style}"
    postscript = full.replace(" ", "")
    for key, value in {
        1: full, 2: "Regular", 3: f"1.100;UKWN;{postscript}", 4: full, 6: postscript,
        16: "Martian Mono", 17: style,
    }.items():
        names.setName(value, key, 3, 1, 0x409)
    buffer = BytesIO()
    font.save(buffer)
    return buffer.getvalue()


def prepare_sources():
    for folder in (BASE, DONOR):
        folder.mkdir(parents=True, exist_ok=True)
    archive = download(
        "https://github.com/evilmartians/mono/releases/download/v1.1.0/martian-mono-1.1.0-ttf.zip",
        "483aa2d201a6c44610c0bdcf65eaf425b467d61e9ab606213eacef3e216c2a12", "martian.zip")
    variable_base = download(
        "https://github.com/evilmartians/mono/releases/download/v1.1.0/martian-mono-1.1.0-variable.zip",
        "b87730975931dc2dbf0129ecf392ccaf8d29f46bc05e995703da4155db510867", "martian-variable.zip")
    variable = download(
        GOOGLE + "AtkinsonHyperlegibleMono%5Bwght%5D.ttf",
        "5ce8b1698d1ded7dff2178c1a3ad159470085a58ea239e8b2cb88f4fb4a6f646", "atkinson.ttf")
    create_source(BASE / "OFL.txt", download(
        "https://raw.githubusercontent.com/evilmartians/mono/v1.1.0/OFL.txt",
        "ddafd2c3f37ef1d83ef284ca63e159befd3820850c5e9eded14ca52eee92c256", "martian-ofl.txt"))
    create_source(DONOR / "OFL.txt", download(
        GOOGLE + "OFL.txt",
        "1ebb31cf7393164f20d10c1d48406cddb5314feff8465531cf1e4ba37e9dd740", "atkinson-ofl.txt"))

    # Google Fonts distributes the upright donor only as a weight-axis variable TTF.
    with (ZipFile(BytesIO(archive)) as release, ZipFile(BytesIO(variable_base)) as base_release,
          TTFont(BytesIO(base_release.read("MartianMonoVF.ttf")), recalcTimestamp=False) as martian,
          TTFont(BytesIO(variable), recalcTimestamp=False) as vf):
        for style, (weight, _) in WEIGHTS.items():
            for width in WIDTHS:
                base, donor = sources(style, width)
                data = static_semibold(martian, width) if style == "SemiBold" else release.read(base.name)
                create_source(base, data)
            static = instantiateVariableFont(vf, {"wght": weight}, updateFontNames=True)
            buffer = BytesIO()
            static.save(buffer)
            create_source(donor, buffer.getvalue())


if __name__ == "__main__":
    prepare_sources()
