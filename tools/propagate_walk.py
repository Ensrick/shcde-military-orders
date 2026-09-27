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
from scipy.ndimage import label

from concept_frames import (cut_out_cross, fill_barding_pinholes,
                            knight_chest_mark_pixels, knight_neck_mail_pixels,
                            knight_visible_chest_cross_pixels, mask_for_frame,
                            native_cross_pixels, protected_pixels, sword_tip_pixels,
                            weapon_pixels)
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
    parser.add_argument("--style", choices=("inverse", "uniform"), default="inverse")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((args.source / "frames.json").read_text(encoding="utf-8"))
    records = {row["name"]: row for row in meta}
    metrics = []
    for unit, facing in WALKS.items():
        sequence = []
        prev_gray = prev_mask = prev_protected = prev_weapon = None
        prev_mail = prev_chest_cross = None
        anchor_gray = anchor_mask = anchor_protected = anchor_weapon = None
        anchor_mail = anchor_chest_cross = None
        for phase in range(16):
            name = f"body_{unit}-{facing + 8 * phase}"
            record = records[name]
            colour = np.asarray(Image.open(args.source / f"{name}.png").convert("RGBA"))
            native = np.asarray(Image.open(args.source / f"{name}_m.png").convert("RGBA"))
            colour_canvas = put(colour, record, 4)
            native_canvas = put(native, record, 4)
            gray = flow_image(colour_canvas)
            if unit == "knight":
                chest_mark = knight_chest_mark_pixels(colour, native)
                chest_mark_canvas = put(chest_mark.astype(np.uint8)[:, :, None], record, 1)[:, :, 0]
                native_team_canvas = native_canvas[:, :, 0].copy()
                native_team_canvas[chest_mark_canvas > 0] = 0
            else:
                native_team_canvas = native_canvas[:, :, 0]
            if phase == 0:
                cloth = mask_for_frame(colour, native, unit, facing, "uniform")
                mask_canvas = put(cloth[:, :, 0:1], record, 1)[:, :, 0]
                anchor_gray, anchor_mask = gray, mask_canvas.copy()
                protected = protected_pixels((colour.shape[1], colour.shape[0]), unit, facing)
                protected_canvas = put(protected.astype(np.uint8)[:, :, None], record, 1)[:, :, 0]
                anchor_protected = protected_canvas.copy()
                weapon = weapon_pixels((colour.shape[1], colour.shape[0]), unit, facing)
                weapon_canvas = put(weapon.astype(np.uint8)[:, :, None], record, 1)[:, :, 0]
                anchor_weapon = weapon_canvas.copy()
                if unit == "knight":
                    size = (colour.shape[1], colour.shape[0])
                    mail = knight_neck_mail_pixels(size)
                    chest_cross = knight_visible_chest_cross_pixels(size)
                    mail_canvas = put(mail.astype(np.uint8)[:, :, None], record, 1)[:, :, 0]
                    chest_cross_canvas = put(chest_cross.astype(np.uint8)[:, :, None], record, 1)[:, :, 0]
                    anchor_mail = mail_canvas.copy()
                    anchor_chest_cross = chest_cross_canvas.copy()
            else:
                # Backward flow maps each target pixel to its source frame.
                source_gray = anchor_gray if args.mode == "direct" else prev_gray
                source_mask = anchor_mask if args.mode == "direct" else prev_mask
                source_protected = anchor_protected if args.mode == "direct" else prev_protected
                source_weapon = anchor_weapon if args.mode == "direct" else prev_weapon
                if unit == "knight":
                    source_mail = anchor_mail if args.mode == "direct" else prev_mail
                    source_chest_cross = anchor_chest_cross if args.mode == "direct" else prev_chest_cross
                flow = cv2.calcOpticalFlowFarneback(gray, source_gray, None,
                                                    0.5, 5, 21, 4, 7, 1.5, 0)
                mask_canvas = remap(source_mask, flow)
                protected_canvas = remap(source_protected, flow)
                weapon_canvas = remap(source_weapon, flow)
                if unit == "knight":
                    mail_canvas = remap(source_mail, flow)
                    chest_cross_canvas = remap(source_chest_cross, flow)
                mask_canvas = np.maximum(mask_canvas, native_team_canvas)
                mask_canvas[protected_canvas > 0] = native_team_canvas[protected_canvas > 0]
                mask_canvas[weapon_canvas > 0] = 0
                mask_canvas[colour_canvas[:, :, 3] < 32] = 0
            cloth_r = take(mask_canvas, record).copy()
            local_protected = take(protected_canvas, record) > 0
            if unit == "knight":
                cloth_r = fill_barding_pinholes(colour, cloth_r)
                cloth_r[local_protected] = native[:, :, 0][local_protected]
                local_weapon = take(weapon_canvas, record) > 0
                cloth_r[local_weapon] = 0
                tip = sword_tip_pixels(colour)
                cloth_r[tip] = 0
                local_mail = take(mail_canvas, record) > 0
                cloth_r[local_mail] = 0
                mask_canvas = put(cloth_r[:, :, None], record, 1)[:, :, 0]
            final = native.copy()
            if args.style == "inverse":
                cross = native_cross_pixels(colour, native, unit)
                if unit == "knight":
                    cross &= ~chest_mark
                final[:, :, 0] = cut_out_cross(cloth_r, native[:, :, 0], cross, unit)
                if unit == "knight":
                    local_chest_cross = take(chest_cross_canvas, record) > 0
                    final[:, :, 0][local_chest_cross] = 0
            else:
                final[:, :, 0] = cloth_r
            if unit == "swordsman":
                floor = trim_floor(colour, native)
                if floor is not None:
                    yy = np.arange(colour.shape[0])[:, None]
                    new_below_hem = (yy > floor[None, :] + 1) & (native[:, :, 0] < 80)
                    final[:, :, 0][new_below_hem] = 0
                    cloth_r[new_below_hem] = 0
                    mask_canvas = put(cloth_r[:, :, None], record, 1)[:, :, 0]
            if args.style == "inverse":
                if unit == "swordsman":
                    too_tinted = final[:, :, 0][cross] > (255 - native[:, :, 0][cross])
                else:
                    too_tinted = final[:, :, 0][cross] > 0
                if np.any(too_tinted):
                    raise AssertionError(f"Cross cutout does not match native mask: {name}")
            if not np.array_equal(final[:, :, 1:], native[:, :, 1:]):
                raise AssertionError(f"Native non-team mask channels changed: {name}")
            if unit == "knight":
                protected_check = local_protected & ~local_weapon
            else:
                protected_check = local_protected
            if np.any(cloth_r[protected_check] != native[:, :, 0][protected_check]):
                raise AssertionError(f"Protected armor or mail gained team tint: {name}")
            if unit == "knight" and np.any(final[:, :, 0][local_weapon] != 0):
                raise AssertionError(f"Knight sword gained team tint: {name}")
            if unit == "knight" and np.any(final[:, :, 0][tip] != 0):
                raise AssertionError(f"Knight sword tip gained team tint: {name}")
            if unit == "knight" and np.any(final[:, :, 0][local_mail] != 0):
                raise AssertionError(f"Knight neck mail gained team tint: {name}")
            if unit == "knight" and args.style == "inverse" and np.any(final[:, :, 0][local_chest_cross] != 0):
                raise AssertionError(f"Knight chest cross gained team tint: {name}")
            Image.fromarray(final, "RGBA").save(args.out / f"{name}_m.png")
            sequence.append((record, colour, native, final))
            metrics.append({"name": name, "phase": phase, "style": args.style,
                            "newTeamPixels": int((final[:, :, 0] >= 128).sum()),
                            "nativeTeamPixels": int((native[:, :, 0] >= 128).sum()),
                            "nonTeamChannelsExact": bool(np.array_equal(final[:, :, 1:], native[:, :, 1:]))})
            prev_gray, prev_mask, prev_protected, prev_weapon = gray, mask_canvas, protected_canvas, weapon_canvas
            if unit == "knight":
                prev_mail, prev_chest_cross = mail_canvas, chest_cross_canvas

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
            pen.text((623, 7), f"{unit.title()} {args.style} | phase {phase:02d}",
                     fill=(255, 226, 153))
            animation.append(frame)
        animation[0].save(args.out / f"{unit}-walk.gif", save_all=True,
                          append_images=animation[1:], duration=110, loop=0, optimize=False)
    (args.out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
