# Terminal symbol source

`Symbols.ttf` supplies the icon outlines for [the collection builder](../release.py). Use the [release download](../../README.md#download-101) to install the complete font.

The source is a subset of the project's earlier VibesMono Nerd Font build. That build used the official [Nerd Fonts 3.5.1](https://github.com/ryanoasis/nerd-fonts/releases/tag/v3.5.1) patcher with `--complete --mono` and image `nerdfonts/patcher@sha256:5afde49c2b29eb5628bcae0b5e814acc32d39335631228d6532455f9dbe02d3a`. The symbols were fitted to the 650-unit cell with vertical limits of −288 and 1,152 units. All seven original weights had identical symbol outlines.

The subset retains 11,025 new mappings and 15 shared box and block characters in U+2500–U+259F so terminal rules join consistently. The release script takes all lettering, punctuation, ligatures and spacing from the current standard TTFs. Keep [the upstream notices](LICENSES.txt) with the collection.
