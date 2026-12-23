# Vibes Mono 1.02 handoff

The 1.02 release uses OpenType version 1.020 in both editions. The [alignment comparison](documentation/alignment.png) shows the changes from 1.01. In [design.py](sources/design.py), set the x-height from the actual `x` before scaling donor letters. Keep the dot adjustments local to the letter components so the shared accent and punctuation stay intact.

Run the [FreeType check](documentation/QA.md#letter-alignment) after packaging. The ExtraBold dot height affects how the autohinter positions the tops of `bdhkl`. Test both the individual TTFs and the full collection.

Keep the seven TTFs and the TTC with its licenses under `fonts/`. Publish both ZIPs from `build/release/` as GitHub release assets.

## Punctuation

Since 1.01, Vibes Mono has used the [B1 design](sources/punctuation.py) in both editions. The approved mark has a 736-unit top, 150-unit clear gap and 30-unit dot lift. Runs of two through nine marks move inside the original cells with kerning enabled.

Use [the build instructions](README.md#building) to regenerate the standard family and both release archives. The [prepared symbols](sources/nerd-fonts) contain no text alphabet. Always build the collection from the current standard faces. Check [QA](documentation/QA.md) and compare the [spacing specimen](documentation/spacing.png) before tagging.

The [Google Fonts submission](https://github.com/google/fonts/issues/11713) originally covered 1.000. Keep that tag available for comparison. The older Fontspector results apply to 1.000.

Run `python proofs/exclamation.py` to recreate the nine historical stem options alongside the current released mark. Open `build/exclamation/index.html` to inspect the comparison. The temporary stylistic sets stay in the proof.
