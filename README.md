# Vibes Mono

Vibes Mono is a monospaced family for reading code. The lowercase **i** has a round dot, a long bar that reaches left, and a straight stem with no foot. Compare it with the curled **l**, the two bars on **I**, and the flag on **1** in the sample below.

![Vibes Mono in seven weights, with a pangram, lookalike characters, ligatures and a Python example](documentation/preview.png)

[Download individual TTFs](fonts/ttf) · [See all seven weights](documentation/weights.png) · [Compare the source families](documentation/comparison.png)

The `1.01` branch explores a shorter, rounded exclamation mark with a raised dot and tighter spacing in `!!` and `!!!`. See the [spacing comparison](documentation/spacing.png) and [instructions for building the candidate](HANDOFF.md#try-the-spacing-candidate). The TTFs in `fonts/ttf` are still version 1.000.

## Using the font

Install the files in [fonts/ttf](fonts/ttf) and choose **Vibes Mono** in your editor. All seven upright weights from ExtraLight (200) through ExtraBold (800) share a 650-unit cell on a 1,000-unit em. Switching to Bold keeps the columns aligned. Editors with OpenType support can turn off joined operators by disabling the contextual alternates feature, `calt`.

## How the design works

[Martian Mono](https://github.com/evilmartians/mono/releases/tag/v1.1.0) provides the underlying design and OpenType layout. Vibes Mono keeps the Narrow cell and widens selected letters partway toward Standard. This opens the spaces inside letters while keeping the same number of columns on a line.

[Atkinson Hyperlegible Mono](https://github.com/googlefonts/atkinson-hyperlegible-next-mono) provides the starting outlines for `0 1 I l Q g q B 8 { } [ ] ( ) d p u 6` and the round dots. Each weight uses its matching source weight. The build adjusts stroke thickness, cap height, lowercase height and descenders to fit the grid. It also redraws the lowercase i, brings the hook of f inside the cell and adds room between lines.

This is a derivative of both families. The [comparison sheet](documentation/comparison.png) shows Regular at the same pixel sizes in each. The project used OpenAI Codex to help write, run and test the scripts that adapt the outlines, build the fonts and render specimens. The maintainer chose the design and spacing by reviewing successive proofs.

## Building

From the repository root, use a local virtual environment. The build was tested with Python 3.14 on Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
bash sources/build.sh
```

The build works offline once dependencies are installed. It regenerates the seven UFO directories, compiles the TTFs and renders the specimens. Make changes to [design.py](sources/design.py) for the shapes or [build.py](sources/build.py) for the export and compilation steps. Rebuilding overwrites the generated UFOs.

The source inputs live alongside the scripts in [sources](sources). [prepare.py](sources/prepare.py) can verify them against pinned downloads or restore missing files. It freezes the SemiBold cut of Martian Mono and all seven weights of Atkinson Hyperlegible Mono from the published variable fonts.

Fontmake compiles the UFO outlines. The build checks glyph order before copying the original OpenType layout tables and feature labels, then runs ttfautohint. Each compiled face must match the scripted design in outline geometry, glyph coverage, bearings, advances and layout tables.

## Checking the fonts

Run `python sources/check.py` to verify the shipped TTFs and fetch a pinned copy of Google Fonts’ Latin Core list. For an offline check, pass the path to the same `GF_Latin_Core.nam` file. See [test results and known gaps](documentation/QA.md) for the Fontspector run and details on Cyrillic coverage.

## License and credits

The font software, including the sources and build scripts, is distributed under the [SIL Open Font License 1.1](OFL.txt). See [AUTHORS.txt](AUTHORS.txt) and [CONTRIBUTORS.txt](CONTRIBUTORS.txt). The upstream notices remain in [Martian Mono](sources/martian-mono/OFL.txt) and [Atkinson Hyperlegible Mono](sources/atkinson-mono/OFL.txt). The Martian Mono binaries carry a 2020 notice and the release license carries a 2021 notice. Both are preserved here.
