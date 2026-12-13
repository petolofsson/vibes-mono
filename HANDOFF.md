# Vibes Mono 1.01 handoff

**B1 is the chosen design for `!` (U+0021).** It has a short stem with a flat top and a rounded lower end. At small text sizes the stem and dot in 1.000 can run together. B1 leaves more room between them and keeps the shape simple in a run like `Wait!!!`.

**Wait for Google Fonts design feedback before changing the released fonts.** [The submission](https://github.com/google/fonts/issues/11713) passed initial checks and is awaiting human design review. The seven TTFs and UFOs on this branch still match `v1.000`. See [release checks and known gaps](documentation/QA.md).

## What to keep

- Centre the mark in the existing 650-unit cell on a 1,000-unit em.
- Set the top at 736, which is 64 units below the capital height. Round the bottom of the stem outward with a radius of half the stroke width.
- Copy the dot from the same weight's lowercase `i` and set its bottom 30 units above the baseline. Leave 150 units between the dot and the lowest point of the stem, equivalent to 2.4 px at 16 px before hinting.

## Try the spacing candidate

After the [environment setup](README.md#building), run the following from the repository root.

```sh
python proofs/spacing.py
```

The script checks all seven weights and writes the **Vibes Mono Spacing Proof** TTFs and `spacing.png` to `build/exclamation/`. To compare the two columns, keep ligatures off and toggle kerning.

![B1 with a raised dot and kerning off and on](documentation/spacing.png)

The candidate removes the inherited `!!` substitution while keeping operators like `!=` and `!==`. With kerning on, it centres runs of two to five marks at 570 units between stems. Each character still advances 650 units. For six to nine marks the spacing opens up to keep the outer marks inside their cells. Longer runs use the full cell spacing. The period is unchanged.

## Original shape comparison

The original nine designs below align the dot with the period. The current candidate uses the B1 stem with the raised dot.

The letters identify the stem ending. A is flat, B rounds outward and C curves inward. The numbers 1, 2 and 3 mean short, standard and long. **B1 is the first design in the middle group.**

![Nine exclamation marks with repeated punctuation, code and all seven weights](documentation/exclamation.png)

## Reproduce the comparison

From the repository root, follow the [virtual environment setup](README.md#building) through the dependency install. The proof reads the checked-in TTFs and needs Pillow with libraqm. Run this in the activated environment.

```sh
python proofs/exclamation.py
```

Open `build/exclamation/index.html` in a browser. It works offline and opens on the three short stems with B1 highlighted. Switch between outlines and enlarged pixels or try `!`, `!!!` and `!!!!!`. The script also writes `build/exclamation/exclamation.png`. No font installation is needed.

The proof uses temporary OpenType stylistic sets (`ss04` for B1) with ligatures off. These sets belong only to the comparison. The script checks spacing, outlines and raster samples across all seven weights at each whole size from 12 to 24 px.

| FreeType gap check | Sizes and weights that passed |
| --- | ---: |
| 1.000 | 83 of 91 |
| B1 | 91 of 91 |

The check looks near the middle of the gap for a row where every pixel has at most 10% ink, with visible ink above and below. All nine alternatives passed. The choice of B1 came from visual review. Browsers and terminals can round the outlines differently.

## After the review

Read the feedback before taking B1 into the build. If the choice holds, apply the [raised B1 outline and spacing rules](proofs/spacing.py) in [design.py](sources/design.py). Rebuild with `bash sources/build.sh`, run `python sources/check.py` and review all seven weights in a terminal. Check `!`, `!!`, `!!!`, `!!!!!` and `!=` with kerning and ligatures toggled independently before tagging a release.
