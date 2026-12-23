# Vibes Mono 1.02 test results

Both editions use the same seven weights and the same 650-unit advance. The standard fonts each map 638 code points. Each face of the Nerd Font collection maps 11,663. The release check compares every outline and horizontal metric in the collection with its text or symbol source and checks that the original text glyph order and layout tables survive packaging.

On Linux, all seven standard weights passed the Latin Core check. In both editions the exclamation stem and dot stayed separated at each whole size from 12 to 24 px. The [spacing check](../proofs/spacing.py) also measured the positions in runs of one to eleven marks and checked coding ligatures such as `!=` and `!==` with kerning enabled and disabled. A separate offscreen Qt 6 terminal check rendered all seven weights of both families with isolated font files.

To repeat the automated checks, follow the [build instructions](../README.md#building) and run `python sources/check.py` and `python proofs/spacing.py`. The latter writes the spacing comparison to `build/exclamation/spacing.png`.

## Letter alignment

The [1.01 and 1.02 specimens](alignment.png) show the ExtraBold dot and ascender fixes and the SemiBold x-height correction. All uppercase outlines and the exclamation mark match 1.01. A separate 14 pt rendering test with Skrifa and Zeno at 96 dpi showed level tops and baselines for `HTTP` in all seven Nerd Font weights. A HarfBuzz check of all 2,704 ordered pairs of ASCII letters per weight found no shifted letters or changed advances.

With a C compiler, pkg-config and the FreeType development headers installed, run the following after building both editions.

```sh
cc -Wall -Wextra -O2 proofs/alignment.c -o build/alignment $(pkg-config --cflags --libs freetype2)
build/alignment fonts/ttf/*.ttf fonts/nerd-font/*.ttc
```

The check compares flat capitals, ascenders, dot tops and flat x-height letters within their respective groups. It also checks the baseline of `HTTP`. All 14 faces passed from 12 to 24 px in ⅛ px steps and at 14 pt (96 dpi), with native, light, automatic and disabled hinting. The check reproduces the ExtraBold and SemiBold misalignments in 1.01.

A clean build reproduced the seven TTFs, UFOs, collection and both ZIPs byte for byte. FontForge reported the same warnings for ASCII letters in 1.01 and 1.02. It flags a missing anchor on `j` in each weight and self-intersections in SemiBold `A K R a e k m y`. These remain open.

## Earlier 1.000 test results

Each of the seven upright weights covers all 319 code points in the [Google Fonts Latin Core list](https://github.com/googlefonts/glyphsets/blob/0ac0e515473e39247683ed473fd74728671e2364/data/results/nam/GF_Latin_Core.nam). The build preserved every code point from the design proofs. All seven fonts keep a 650-unit advance for spacing glyphs.

A clean Linux build with Python 3.14 and the pinned dependencies reproduced the checked-in TTFs, UFOs and specimens byte for byte. The build compares outlines, horizontal metrics, glyph order and OpenType layout with the scripted design.

### Google Fonts checks for 1.000

Fontspector 1.9.3 reported 591 passes, 133 warnings, 100 informational results, 438 skips and 7 failures across the family. The same check failed once in each weight.

The failed check, `googlefonts/glyphsets/shape_languages`, found incomplete Cyrillic coverage. For example, Avaric needs Ӏ and ӏ, and Itelmen needs Ԯ and ԯ. Readers may see fallback glyphs for missing letters. This release retains the existing Cyrillic repertoire.

Warnings include outline consistency, combining marks, ligature carets, separator glyphs and the vendor ID. The family still needs review for those findings.

### Reproduce the 1.000 checks

Follow the [build instructions](../README.md#building) and run the following in the same virtual environment from the repository root. The first command downloads and verifies the pinned Latin Core list. To use a local copy, pass its path to `sources/check.py`.

```sh
python sources/check.py
mkdir -p .venv/review/ofl/vibesmono
cp OFL.txt fonts/ttf/*.ttf .venv/review/ofl/vibesmono/
fontspector --profile googlefonts --full-lists --timeout 20 \
  --json .venv/review/report.json .venv/review/ofl/vibesmono/*
```

The last command needs Fontspector 1.9.3 on your path. It writes the report and exits with a nonzero status because of the Cyrillic coverage gaps. Some checks use live data, so counts may change.
