"""Apply small, repeatable cloth-mask edits described by a JSON keyframe file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from concept_frames import native_cross_pixels
from prototype_masks import PALETTE, simulate


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    parser.add_argument("--source", type=Path, default=Path("out/photoshop-handoff"))
    parser.add_argument("--mask-source", type=Path,
                        help="Prior correction output, for an iterative edit")
    parser.add_argument("--out", type=Path, default=Path("out/keyframe-corrections"))
    args = parser.parse_args()

    plan = json.loads(args.config.read_text(encoding="utf-8"))
    name = plan["name"]
    unit = name.removeprefix("body_").split("-")[0]
    base = args.source / unit
    colour = np.asarray(Image.open(base / "source" / f"{name}.png").convert("RGBA"))
    native = np.asarray(Image.open(base / "native-mask" / f"{name}.png").convert("RGBA"))
    mask_path = ((args.mask_source / f"{name}.png") if args.mask_source else
                 (base / "draft-team-mask" / f"{name}.png"))
    original = np.asarray(Image.open(mask_path).convert("L"))
    if list(Image.open(mask_path).size) != plan["size"]:
        raise ValueError(f"Unexpected image size for {name}")
    if not (colour.shape[:2] == native.shape[:2] == original.shape):
        raise ValueError("Source, native mask, and team mask sizes differ")

    edited = original.copy()
    cross = native_cross_pixels(colour, native, unit)
    for index, operation in enumerate(plan["operations"], 1):
        selection = Image.new("L", (original.shape[1], original.shape[0]), 0)
        if "polygon" in operation:
            ImageDraw.Draw(selection).polygon(operation["polygon"], fill=255)
        elif "runs" in operation:
            for y, x_start, x_end in operation["runs"]:
                ImageDraw.Draw(selection).line((x_start, y, x_end, y), fill=255)
        else:
            raise ValueError(f"Operation {index} needs polygon or runs")
        selected = (np.asarray(selection) > 0) & (colour[:, :, 3] >= 32)
        if "max_luma" in operation:
            rgb = colour[:, :, :3].astype(np.float32)
            luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
            selected &= luma <= operation["max_luma"]
        if np.any(selected & cross):
            raise ValueError(f"Operation {index} touches the native cross")
        if operation["action"] == "remove":
            edited[selected] = 0
        elif operation["action"] == "add":
            edited[selected] = 255
        else:
            raise ValueError(f"Unknown action in operation {index}")

    args.out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(edited, "L").save(args.out / f"{name}.png")
    preview_mask = native.copy()
    preview_mask[:, :, 0] = edited
    simulate(colour, preview_mask, PALETTE["red"]).save(args.out / f"{name}-preview.png")
    print(f"{name}: {int((edited > original).sum())} added, "
          f"{int((edited < original).sum())} removed pixels")


if __name__ == "__main__":
    main()
