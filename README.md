# Vibes Mono

**Version 1.02** · [Standard TTFs](fonts/ttf) · [Nerd Font collection](fonts/nerd-font/VibesMonoNerdFont.ttc) · [Download ZIPs](#download-102)

Vibes Mono is a monospaced family for reading code. The lowercase **i** has a round dot, a long bar that reaches left, and a straight stem with no foot. Compare it with the curled **l**, the two bars on **I**, and the flag on **1** in the sample below.

![Vibes Mono in seven weights, with a pangram, lookalike characters, ligatures and a Python example](documentation/preview.png)

## Download 1.02

| Edition | Install | Choose this family |
| --- | --- | --- |
| [Vibes Mono](https://github.com/petolofsson/vibes-mono/releases/download/v1.02/VibesMono.zip) | Unzip and install the TTFs for the weights you use. | `Vibes Mono` |
| [VibesMono Nerd Font](https://github.com/petolofsson/vibes-mono/releases/download/v1.02/VibesMonoNerdFont.zip) | Unzip and install `VibesMonoNerdFont.ttc` once for all seven weights. | `VibesMono Nerd Font` |

For terminal prompts, file icons and Powerline symbols, choose the Nerd Font edition. It includes 11,025 additional code points from [Nerd Fonts 3.5.1](https://github.com/ryanoasis/nerd-fonts/releases/tag/v3.5.1). Both editions can be installed together.

[See all seven weights](documentation/weights.png) · [Compare the source families](documentation/comparison.png)

## What changed in 1.02

The dot on `i` now sits over the center of the stem in every weight. In ExtraBold, the dots on `i` and `j` stay level and the tops of `bdhkl` line up at small sizes. In SemiBold, `d g p q u` now follow the height of the lowercase `x`. [Compare 1.01 and 1.02 at terminal sizes](documentation/alignment.png).

After replacing the files, fully quit and reopen your terminal so it loads the new fonts.

## Using the font

Both editions keep the 1.01 punctuation design. It gives `!` a shorter stem with a rounded tip and a raised dot. With kerning enabled, `!!` and `!!!` sit closer together while the next character stays in its column. See the [spacing comparison](documentation/spacing.png). Terminals that disable kerning keep the regular grid.

All seven upright weights from ExtraLight (200) through ExtraBold (800) share a 650-unit cell on a 1,000-unit em. Switching to Bold keeps the columns aligned. To turn off joined operators like `!=` while keeping the tighter spacing, disable the OpenType feature `calt` and leave `kern` enabled.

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
python sources/release.py
```

The build works offline once dependencies are installed. It regenerates the seven UFO directories, compiles the TTFs and renders the specimens. The [release script](sources/release.py) updates the collection and license files in [fonts/nerd-font](fonts/nerd-font) and builds both ZIP files under `build/release/` from the standard TTFs and [prepared symbols](sources/nerd-fonts). Make changes to [punctuation.py](sources/punctuation.py) for the exclamation mark and its spacing, [design.py](sources/design.py) for the shapes or [build.py](sources/build.py) for the export and compilation steps. Rebuilding overwrites the generated UFOs.

The source inputs live alongside the scripts in [sources](sources). [prepare.py](sources/prepare.py) can verify them against pinned downloads or restore missing files. It freezes the SemiBold cut of Martian Mono and all seven weights of Atkinson Hyperlegible Mono from the published variable fonts.

Fontmake compiles the UFO outlines. The build checks glyph order before copying the updated OpenType layout tables and feature labels, then runs ttfautohint. Each compiled face must match the scripted design in outline geometry, glyph coverage, bearings, advances and layout tables.

## Checking the fonts

Run `python sources/check.py` to verify the shipped TTFs and fetch a pinned copy of Google Fonts’ Latin Core list. For an offline check, pass the path to the same `GF_Latin_Core.nam` file. After packaging, run `python proofs/spacing.py` to test both editions with kerning and ligatures toggled independently. See [test results and known gaps](documentation/QA.md) for the Fontspector run and details on Cyrillic coverage.

## License and credits

The font software, including the sources and build scripts, is distributed under the [SIL Open Font License 1.1](OFL.txt). See [AUTHORS.txt](AUTHORS.txt) and [CONTRIBUTORS.txt](CONTRIBUTORS.txt). The upstream notices remain in [Martian Mono](sources/martian-mono/OFL.txt) and [Atkinson Hyperlegible Mono](sources/atkinson-mono/OFL.txt). The Martian Mono binaries carry a 2020 notice and the release license carries a 2021 notice. Both are preserved here. The Nerd Font package includes the [symbol credits and licenses](sources/nerd-fonts/LICENSES.txt).
