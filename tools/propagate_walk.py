"""Try pivot-aligned optical-flow propagation of the corrected mask through a walk cycle.

This is an evaluation tool. It does not install assets, and failed frames remain visible in the
contact sheet instead of being silently accepted as production art.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, label

from concept_frames import mask_for_frame
from prototype_masks import PALETTE, simulate

CANVAS = 256
ANCHOR = (128, 190)
WALKS = {"swordsman": 3, "knight": 2}


def placement(record: dict) -> tuple[int, int]:
    w, h = record["size"]
    return (round(ANCHOR[0] - record["pivot"]["x"] * w),
            round(ANCHOR[1] - (1 - record["pivot"]["y"]) * h))


def put(array: np.ndarray, record: dict, channels: int) -> np.ndarray:
    canvas = np.zeros((CANVAS, CANVAS, channels), dtype=np.uint8)
    x, y = placement(record)
    h, w = array.shape[:2]
    if x < 0 or y < 0 or x + w > CANVAS or y + h > CANVAS:
        raise ValueError(f"Frame exceeds propagation canvas: {record['name']}")
    canvas[y:y+h, x:x+w] = array.reshape(h, w, channels)
    return canvas


def take(canvas: np.ndarray, record: dict) -> np.ndarray:
    x, y = placement(record)
    h, w = record["size"][1], record["size"][0]
    return canvas[y:y+h, x:x+w]


def flow_image(colour_canvas: np.ndarray) -> np.ndarray:
    rgb = colour_canvas[:, :, :3].copy()
    alpha = colour_canvas[:, :, 3:4].astype(np.float32) / 255
    rgb = np.rint(rgb * alpha + 96 * (1 - alpha)).astype(np.uint8)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)


def remap(source: np.ndarray, flow: np.ndarray) -> np.ndarray:
    yy, xx = np.indices(source.shape[:2], dtype=np.float32)
    return cv2.remap(source, xx + flow[:, :, 0], yy + flow[:, :, 1],
                     cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def native_cross_pixels(colour: np.ndarray, original: np.ndarray, unit: str) -> np.ndarray:
    """Classify native red-mask components as crosses, leaving hem/waist trim tinted."""
    solid = (colour[:, :, 3] >= 32) & (original[:, :, 0] >= 80)
    components, count = label(solid)
    selected = np.zeros(solid.shape, dtype=bool)
    for component in range(1, count + 1):
        part = components == component
        ys = np.where(part)[0]
        if len(ys) < 10:
            continue
        if unit == "swordsman":
            is_cross = len(ys) >= 15 and ys.mean() < colour.shape[0] * 0.55
        else:
            is_cross = len(ys) >= 180 or (len(ys) >= 10 and ys.mean() < colour.shape[0] * 0.35)
        if is_cross:
            selected |= part
    # Clear a one-pixel edge too: the warped cloth mask can otherwise paint
    # anti-aliased gaps through the middle of a white cross.
    return binary_dilation(selected, iterations=1) & (colour[:, :, 3] >= 32)


def trim_floor(colour: np.ndarray, original: np.ndarray) -> np.ndarray | None:
    """Trace the Swordsman's native hem trim to keep propagated cloth off his legs."""
    solid = (colour[:, :, 3] >= 32) & (original[:, :, 0] >= 80)
    components, count = label(solid)
    hem = np.zeros(solid.shape, dtype=bool)
    for component in range(1, count + 1):
        ys, _ = np.where(components == component)
        if len(ys) >= 8 and colour.shape[0] * 0.48 < ys.mean() < colour.shape[0] * 0.75:
            hem |= components == component
    xx = np.where(hem.any(axis=0))[0]
    if len(xx) < 3:
        return None
    bottom = np.where(hem, np.arange(hem.shape[0])[:, None], -1).max(axis=0)
    return np.interp(np.arange(hem.shape[1]), xx, bottom[xx])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("out/source/walk"))
    parser.add_argument("--out", type=Path, default=Path("out/walk-propagation"))
    parser.add_argument("--mode", choices=("direct", "sequential"), default="direct")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((args.source / "frames.json").read_text(encoding="utf-8"))
    records = {row["name"]: row for row in meta}
    metrics = []
    for unit, facing in WALKS.items():
        sequence = []
        prev_gray = prev_mask = None
        anchor_gray = anchor_mask = None
        for phase in range(16):
            name = f"body_{unit}-{facing + 8 * phase}"
            record = records[name]
            colour = np.asarray(Image.open(args.source / f"{name}.png").convert("RGBA"))
            native = np.asarray(Image.open(args.source / f"{name}_m.png").convert("RGBA"))
            colour_canvas = put(colour, record, 4)
            native_canvas = put(native, record, 4)
            gray = flow_image(colour_canvas)
            if phase == 0:
                final = mask_for_frame(colour, native, unit, facing)
                final[:, :, 0][native_cross_pixels(colour, native, unit)] = 0
                mask_canvas = put(final[:, :, 0:1], record, 1)[:, :, 0]
                anchor_gray, anchor_mask = gray, mask_canvas.copy()
            else:
                # Backward flow maps each target pixel to its source frame.
                source_gray = anchor_gray if args.mode == "direct" else prev_gray
                source_mask = anchor_mask if args.mode == "direct" else prev_mask
                flow = cv2.calcOpticalFlowFarneback(gray, source_gray, None,
                                                    0.5, 5, 21, 4, 7, 1.5, 0)
                mask_canvas = remap(source_mask, flow)
                mask_canvas = np.maximum(mask_canvas, native_canvas[:, :, 0])
                # Use this target frame's exact native cross geometry. Its hem
                # and waist trim remain part of the owner-colour mask.
                cross = native_cross_pixels(colour, native, unit)
                mask_canvas[put(cross.astype(np.uint8)[:, :, None], record, 1)[:, :, 0] > 0] = 0
                mask_canvas[colour_canvas[:, :, 3] < 32] = 0
            final = native.copy()
            final[:, :, 0] = take(mask_canvas, record)
            cross = native_cross_pixels(colour, native, unit)
            if np.any(final[:, :, 0][cross]):
                raise AssertionError(f"Cross has owner-colour pixels: {name}")
            if unit == "swordsman":
                floor = trim_floor(colour, native)
                if floor is not None:
                    yy = np.arange(colour.shape[0])[:, None]
                    new_below_hem = (yy > floor[None, :] + 1) & (native[:, :, 0] < 80)
                    final[:, :, 0][new_below_hem] = 0
                    mask_canvas = put(final[:, :, 0:1], record, 1)[:, :, 0]
            if not np.array_equal(final[:, :, 1:], native[:, :, 1:]):
                raise AssertionError(f"Native non-team mask channels changed: {name}")
            Image.fromarray(final, "RGBA").save(args.out / f"{name}_m.png")
            sequence.append((record, colour, native, final))
            metrics.append({"name": name, "phase": phase,
                            "newTeamPixels": int((final[:, :, 0] >= 128).sum()),
                            "nativeTeamPixels": int((native[:, :, 0] >= 128).sum()),
                            "nonTeamChannelsExact": bool(np.array_equal(final[:, :, 1:], native[:, :, 1:]))})
            prev_gray, prev_mask = gray, mask_canvas

        cell_w, cell_h = 320, 280
        sheet = Image.new("RGB", (cell_w * 8, cell_h * 4), (92, 92, 87))
        draw = ImageDraw.Draw(sheet)
        for phase, (_, colour, native, final) in enumerate(sequence):
            for side, (text, mask) in enumerate((('stock', native), ('propagated', final))):
                col = phase % 8
                row = phase // 8 * 2 + side
                x, y = col * cell_w, row * cell_h
                view = simulate(colour, mask, PALETTE["red"])
                sheet.paste(view, (x + 70, y + 30), view)
                draw.text((x + 5, y + 5), f"{unit} {phase:02d} {text}", fill=(255, 226, 153))
        sheet.save(args.out / f"{unit}-walk-review.png")
        animation = []
        for phase, (record, colour, native, final) in enumerate(sequence):
            panels = []
            for mask in (native, final):
                image = simulate(put(colour, record, 4), put(mask, record, 4), PALETTE["red"])
                backdrop = Image.new("RGBA", image.size, (92, 92, 87, 255))
                backdrop.alpha_composite(image)
                panels.append(backdrop.crop((25, 20, 230, 235)).convert("RGB").resize(
                    (615, 645), Image.Resampling.NEAREST))
            frame = Image.new("RGB", (1230, 675), (92, 92, 87))
            frame.paste(panels[0], (0, 30))
            frame.paste(panels[1], (615, 30))
            pen = ImageDraw.Draw(frame)
            pen.text((8, 7), f"{unit.title()} stock | phase {phase:02d}", fill=(255, 226, 153))
            pen.text((623, 7), f"{unit.title()} inverse | phase {phase:02d}", fill=(255, 226, 153))
            animation.append(frame)
        animation[0].save(args.out / f"{unit}-walk.gif", save_all=True,
                          append_images=animation[1:], duration=110, loop=0, optimize=False)
    (args.out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
