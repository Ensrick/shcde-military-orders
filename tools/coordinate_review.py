"""Draw a coordinate grid over an extracted source frame for manual mask review."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--source", type=Path, default=Path("out/source/walk"))
    parser.add_argument("--out", type=Path, default=Path("out/coordinate-review"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = Image.open(args.source / f"{args.name}.png").convert("RGBA")
    scale, margin = 5, 28
    canvas = Image.new("RGBA", (source.width * scale + 2 * margin,
                                  source.height * scale + 2 * margin), (83, 83, 81, 255))
    canvas.alpha_composite(source.resize((source.width * scale, source.height * scale),
                                         Image.Resampling.NEAREST), (margin, margin))
    draw = ImageDraw.Draw(canvas)
    for x in range(0, source.width, 10):
        p = margin + x * scale
        draw.line((p, margin, p, canvas.height - margin), fill=(245, 218, 75, 110))
        draw.text((p + 1, 2), str(x), fill=(255, 255, 255, 255))
    for y in range(0, source.height, 10):
        p = margin + y * scale
        draw.line((margin, p, canvas.width - margin, p), fill=(245, 218, 75, 110))
        draw.text((1, p + 1), str(y), fill=(255, 255, 255, 255))
    canvas.convert("RGB").save(args.out / f"{args.name}-grid.png")


if __name__ == "__main__":
    main()
