# Vibes Mono 1.000 test results

Each of the seven upright weights covers all 319 code points in the [Google Fonts Latin Core list](https://github.com/googlefonts/glyphsets/blob/0ac0e515473e39247683ed473fd74728671e2364/data/results/nam/GF_Latin_Core.nam). The build preserved every code point from the design proofs. All seven fonts keep a 650-unit advance for spacing glyphs.

A clean Linux build with Python 3.14 and the pinned dependencies reproduced the checked-in TTFs, UFOs and specimens byte for byte. The build compares outlines, horizontal metrics, glyph order and OpenType layout with the scripted design.

## Google Fonts checks

Fontspector 1.9.3 reported 591 passes, 133 warnings, 100 informational results, 438 skips and 7 failures across the family. The same check failed once in each weight.

The failed check, `googlefonts/glyphsets/shape_languages`, found incomplete Cyrillic coverage. For example, Avaric needs Ӏ and ӏ, and Itelmen needs Ԯ and ԯ. Readers may see fallback glyphs for missing letters. This release retains the existing Cyrillic repertoire.

Warnings include outline consistency, combining marks, ligature carets, separator glyphs and the vendor ID. The family still needs review for those findings.

## Reproduce the checks

Follow the [build instructions](../README.md#building) and run the following in the same virtual environment from the repository root. The first command downloads and verifies the pinned Latin Core list. To use a local copy, pass its path to `sources/check.py`.

```sh
python sources/check.py
mkdir -p .venv/review/ofl/vibesmono
cp OFL.txt fonts/ttf/*.ttf .venv/review/ofl/vibesmono/
fontspector --profile googlefonts --full-lists --timeout 20 \
  --json .venv/review/report.json .venv/review/ofl/vibesmono/*
```

The last command needs Fontspector 1.9.3 on your path. It writes the report and exits with a nonzero status because of the Cyrillic coverage gaps. Some checks use live data, so counts may change.
