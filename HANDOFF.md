# Vibes Mono 1.01 handoff

The 1.01 release uses the [B1 design](sources/punctuation.py) in both editions. The standard TTFs and UFOs use the OpenType version 1.010. The approved mark has a 736-unit top, 150-unit clear gap and 30-unit dot lift. Runs of two through nine marks move inside the original cells with kerning enabled.

Use [the build instructions](README.md#building) to regenerate the standard family and both release archives. The [prepared symbols](sources/nerd-fonts) contain no text alphabet. Always build the collection from the current standard faces. Check [QA](documentation/QA.md) and compare the [spacing specimen](documentation/spacing.png) before tagging.

The [Google Fonts submission](https://github.com/google/fonts/issues/11713) originally covered 1.000. Keep that tag available for comparison. The older Fontspector results apply to 1.000.

Run `python proofs/exclamation.py` to recreate the nine historical stem options alongside the current released mark. Open `build/exclamation/index.html` to inspect the comparison. The temporary stylistic sets stay in the proof.
