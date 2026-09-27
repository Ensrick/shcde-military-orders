"""Carry a single team-mask correction through a matching animation sequence.

This transfers only the pixels changed on the keyframe. It does not claim that
the starting masks or optical-flow transfer are final art; review the output.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from concept_frames import native_cross_pixels
from prototype_masks import PALETTE, simulate


CANVAS = 320
CANVAS_ANCHOR = (160, 245)


def put(array: np.ndarray, pivot: dict) -> tuple[np.ndarray, tuple[int, int]]:
    h, w = array.shape[:2]
    x = round(CANVAS_ANCHOR[0] - pivot["x"] * w)
    y = round(CANVAS_ANCHOR[1] - (1 - pivot["y"]) * h)
    if x < 0 or y < 0 or x + w > CANVAS or y + h > CANVAS:
        raise ValueError(f"Sprite {w}x{h} exceeds the {CANVAS}px flow canvas")
    shape = (CANVAS, CANVAS) + array.shape[2:]
    result = np.zeros(shape, dtype=array.dtype)
    result[y:y+h, x:x+w] = array
    return result, (x, y)


def flow_gray(sprite: np.ndarray, pivot: dict) -> np.ndarray:
    canvas, _ = put(sprite, pivot)
    alpha = canvas[:, :, 3:4].astype(np.float32) / 255
    rgb = np.rint(canvas[:, :, :3] * alpha + 96 * (1 - alpha)).astype(np.uint8)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)


def warp(source: np.ndarray, target_gray: np.ndarray, source_gray: np.ndarray) -> np.ndarray:
    flow = cv2.calcOpticalFlowFarneback(target_gray, source_gray, None,
                                        0.5, 5, 21, 4, 7, 1.5, 0)
    yy, xx = np.indices(source.shape, dtype=np.float32)
    return cv2.remap(source, xx + flow[:, :, 0], yy + flow[:, :, 1],
                     cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def read_frame(root: Path, mask_source: Path | None, pivots: dict, name: str) -> dict:
    unit = name.removeprefix("body_").split("-")[0]
    base = root / unit
    colour = np.asarray(Image.open(base / "source" / f"{name}.png").convert("RGBA"))
    native = np.asarray(Image.open(base / "native-mask" / f"{name}.png").convert("RGBA"))
    mask_path = ((mask_source / f"{name}.png") if mask_source else
                 (base / "draft-team-mask" / f"{name}.png"))
    mask = np.asarray(Image.open(mask_path).convert("L"))
    pivot = pivots[name]
    canvas, (x, y) = put(mask, pivot)
    return {"name": name, "unit": unit, "colour": colour, "native": native,
            "mask": mask, "gray": flow_gray(colour, pivot),
            "mask_canvas": canvas, "xy": (x, y)}


def slice_frame(canvas: np.ndarray, frame: dict) -> np.ndarray:
    x, y = frame["xy"]
    h, w = frame["mask"].shape
    return canvas[y:y+h, x:x+w]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("out/photoshop-handoff"))
    parser.add_argument("--mask-source", type=Path,
                        help="Prior correction output, for iterative passes")
    parser.add_argument("--anchor", required=True, help="Full sprite name, e.g. body_knight-2")
    parser.add_argument("--corrected", required=True, type=Path,
                        help="Corrected keyframe team mask, same size as the draft mask")
    parser.add_argument("--start", type=int, default=0,
                        help="First sprite index of an eight-facing animation block")
    parser.add_argument("--phases", type=int, default=16)
    parser.add_argument("--mode", choices=("direct", "sequential"), default="direct",
                        help="Map each frame from the anchor or from its neighbour")
    parser.add_argument("--out", type=Path, default=Path("out/correction-propagation"))
    args = parser.parse_args()
    pivots = json.loads((args.source / "pivots.json").read_text(encoding="utf-8"))
    unit = args.anchor.removeprefix("body_").split("-")[0]
    anchor_index = int(args.anchor.rsplit("-", 1)[1])
    facing = (anchor_index - args.start) % 8
    names = [f"body_{unit}-{args.start + facing + 8 * phase}"
             for phase in range(args.phases)]
    if args.anchor not in names:
        raise ValueError("Anchor is outside this animation block")
    frames = [read_frame(args.source, args.mask_source, pivots, name) for name in names]
    anchor_pos = names.index(args.anchor)
    before = frames[anchor_pos]["mask"]
    corrected = np.asarray(Image.open(args.corrected).convert("L"))
    if before.shape != corrected.shape:
        raise ValueError(f"Corrected mask is {corrected.shape}, expected {before.shape}")
    anchor_cross = native_cross_pixels(frames[anchor_pos]["colour"],
                                       frames[anchor_pos]["native"], unit)
    if np.any(corrected[anchor_cross] != before[anchor_cross]):
        raise ValueError("The corrected mask changes the native cross; this pass preserves it")
    # Transfer the signed grayscale difference, preserving feathered mask edges.
    difference = corrected.astype(np.int16) - before.astype(np.int16)
    add, _ = put(np.maximum(difference, 0).astype(np.uint8), pivots[args.anchor])
    remove, _ = put(np.maximum(-difference, 0).astype(np.uint8), pivots[args.anchor])
    if not add.any() and not remove.any():
        raise ValueError("The corrected mask is identical to the draft mask")
    changes = {anchor_pos: (add, remove)}
    if args.mode == "direct":
        for target_pos in range(len(frames)):
            if target_pos == anchor_pos:
                continue
            changes[target_pos] = (
                warp(add, frames[target_pos]["gray"], frames[anchor_pos]["gray"]),
                warp(remove, frames[target_pos]["gray"], frames[anchor_pos]["gray"]),
            )
    else:
        for direction in (1, -1):
            source_pos = anchor_pos
            while 0 <= source_pos + direction < len(frames):
                target_pos = source_pos + direction
                source_add, source_remove = changes[source_pos]
                target_add = warp(source_add, frames[target_pos]["gray"],
                                  frames[source_pos]["gray"])
                target_remove = warp(source_remove, frames[target_pos]["gray"],
                                     frames[source_pos]["gray"])
                changes[target_pos] = (target_add, target_remove)
                source_pos = target_pos
    args.out.mkdir(parents=True, exist_ok=True)
    report = []
    cell_w, cell_h = 230, 245
    sheet = Image.new("RGB", (cell_w * 8, cell_h * 2 * ((len(frames) + 7) // 8)),
                      (68, 68, 68))
    draw = ImageDraw.Draw(sheet)
    for pos, frame in enumerate(frames):
        local_add = slice_frame(changes[pos][0], frame).copy()
        local_remove = slice_frame(changes[pos][1], frame).copy()
        alpha = frame["colour"][:, :, 3] >= 32
        local_add[~alpha] = 0
        local_remove[~alpha] = 0
        # Preserve the native cross's soft outline, including edge pixels.
        cross = native_cross_pixels(frame["colour"], frame["native"], unit)
        local_add[cross] = 0
        local_remove[cross] = 0
        # Other native team-colour areas retain their old shape unless removed.
        local_add[frame["native"][:, :, 0] >= 80] = 0
        updated = np.clip(frame["mask"].astype(np.int16) + local_add.astype(np.int16)
                          - local_remove.astype(np.int16), 0, 255).astype(np.uint8)
        if not np.array_equal(updated[cross], frame["mask"][cross]):
            raise AssertionError(f"Native cross changed in {frame['name']}")
        if not np.array_equal(updated[~alpha], frame["mask"][~alpha]):
            raise AssertionError(f"Transparent background changed in {frame['name']}")
        if pos == anchor_pos and not np.array_equal(updated, corrected):
            raise ValueError("The anchor correction contains pixels outside the editable area")
        added_pixels = int((updated > frame["mask"]).sum())
        removed_pixels = int((updated < frame["mask"]).sum())
        Image.fromarray(updated, "L").save(args.out / f"{frame['name']}.png")
        for side, (label, red) in enumerate((("before", frame["mask"]),
                                             ("corrected", updated))):
            preview_mask = frame["native"].copy()
            preview_mask[:, :, 0] = red
            preview = simulate(frame["colour"], preview_mask, PALETTE["red"])
            if side == 1:
                preview.save(args.out / f"{frame['name']}-preview.png")
            thumbnail = preview.copy()
            thumbnail.thumbnail((cell_w - 12, cell_h - 26), Image.Resampling.NEAREST)
            x = (pos % 8) * cell_w + (cell_w - thumbnail.width) // 2
            row = (pos // 8) * 2 + side
            y = row * cell_h + 20 + (cell_h - 26 - thumbnail.height) // 2
            sheet.paste(thumbnail, (x, y), thumbnail)
            suffix = f" +{added_pixels} -{removed_pixels}" if side else ""
            draw.text(((pos % 8) * cell_w + 5, row * cell_h + 4),
                      f"{frame['name']} {label}{suffix}", fill=(255, 232, 168))
        report.append({"name": frame["name"],
                       "addedPixels": added_pixels,
                       "removedPixels": removed_pixels})
    sheet.save(args.out / "contact.png")
    (args.out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Propagated {args.anchor} correction to {len(frames)} frames: {args.out}")


if __name__ == "__main__":
    main()
