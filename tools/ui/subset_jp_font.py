#!/usr/bin/env python3
"""Subset Dela Gothic One (OFL) to the glyphs the ritual cut-in draws.

The full font is ~2.5 MB; the game only needs a few dozen glyphs, so we ship
assets/ui/fonts/DelaGothicOne-cutin.ttf instead.

Re-run this whenever scripts/ui/cutin_ritual.gd gets new Japanese text:
    1. add the new characters to CHARS below
    2. python3 tools/ui/subset_jp_font.py /path/to/DelaGothicOne-Regular.ttf

Source font: https://github.com/google/fonts/tree/main/ofl/delagothicone
"""
import sys
from pathlib import Path

from fontTools import subset

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/ui/fonts/DelaGothicOne-cutin.ttf"

# Every string the cut-in draws with this font (keep in sync with cutin_ritual.gd).
CHARS = (
    "ドン!!" "ゴゴゴ" "儀式展開" "『』「」"
    "絶叫舞踏場" "漆黒の門" "推し光の舞台" "団地の掟"
    "!?・· "
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    ".,:'-"
)


def main() -> None:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/dl/DelaGothicOne-Regular.ttf")
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]  # keep copyright / licence name records
    opts.notdef_outline = True
    font = subset.load_font(str(src), opts)
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(set(CHARS))))
    sub.subset(font)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    subset.save_font(font, str(OUT), opts)
    print(f"{OUT} ({OUT.stat().st_size} bytes, {len(set(CHARS))} chars)")


if __name__ == "__main__":
    main()
