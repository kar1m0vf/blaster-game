# Riven Display
Original display face drawn for Blaster. It is used only for display labels and
figures, with the stock game font kept for body text. The display character set
contains A–Z (lowercase keys map to the same capital outlines), tabular 0–9, and
common punctuation. The slashed zero is intended to keep it distinct from O.

The game uses the bundled TTF directly. No system install or runtime font
package is needed. For source edits, use FontTools and run from the game root:

```sh
python tools/build_riven_display.py assets/fonts/RivenDisplay-Regular.ttf
```
