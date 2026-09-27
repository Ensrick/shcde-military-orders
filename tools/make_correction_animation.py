"""Make an enlarged before/after animation for a local mask correction."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def view(path: Path, crop: tuple[int, int, int, int], scale: int) -> Image.Image:
    sprite = Image.open(path).convert("RGBA")
    background = Image.new("RGBA", sprite.size, (72, 72, 72, 255))
    background.alpha_composite(sprite)
    return background.crop(crop).convert("RGB").resize(
        ((crop[2] - crop[0]) * scale, (crop[3] - crop[1]) * scale),
        Image.Resampling.NEAREST)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--unit", choices=("swordsman", "knight"), required=True)
    parser.add_argument("--facing", type=int, required=True)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--phases", type=int, default=16)
    parser.add_argument("--crop", type=int, nargs=4, required=True,
                        metavar=("X0", "Y0", "X1", "Y1"))
    parser.add_argument("--scale", type=int, default=8)
    parser.add_argument("--source", type=Path, default=Path("out/photoshop-handoff"))
    parser.add_argument("--revised", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    crop = tuple(args.crop)
    width = (crop[2] - crop[0]) * args.scale
    height = (crop[3] - crop[1]) * args.scale
    frames = []
    for phase in range(args.phases):
        name = f"body_{args.unit}-{args.start + args.facing + phase * 8}"
        before = view(args.source / args.unit / "preview-red" / f"{name}.png",
                      crop, args.scale)
        after = view(args.revised / f"{name}-preview.png", crop, args.scale)
        frame = Image.new("RGB", (width * 2, height + 30), (72, 72, 72))
        frame.paste(before, (0, 30))
        frame.paste(after, (width, 30))
        draw = ImageDraw.Draw(frame)
        draw.text((8, 8), f"{name} phase {phase:02d} | before", fill=(255, 240, 170))
        draw.text((width + 8, 8), "corrected", fill=(255, 240, 170))
        frames.append(frame)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(args.out, save_all=True, append_images=frames[1:],
                   duration=160, loop=0, optimize=False)
    frames[0].save(args.out.with_suffix(".png"))
    samples = sorted({0, len(frames) // 3, 2 * len(frames) // 3, len(frames) - 1})
    contact = Image.new("RGB", (frame.width * 2, frame.height * 2), (72, 72, 72))
    for slot, index in enumerate(samples):
        contact.paste(frames[index], ((slot % 2) * frame.width,
                                      (slot // 2) * frame.height))
    contact.save(args.out.with_name(args.out.stem + "-contact.png"))
    print(f"Saved {len(frames)} review frames to {args.out}")


if __name__ == "__main__":
    main()
