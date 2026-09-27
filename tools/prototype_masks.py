"""Build an eight-facing, native-pixel colour-mask study from locally extracted SHCDE art.

The source directory is deliberately external to this project. Game art and derivatives stay in
the ignored out/ folder; the source tree contains only the reproducible transformation.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, label

PALETTE = {"red": (0.800, 0.109, 0.219), "blue": (0.058, 0.572, 0.831)}
UNITS = ("swordsman", "knight")


def invert_mask(colour: np.ndarray, mask: np.ndarray, unit: str) -> np.ndarray:
    """Replace only mask R: take the cross out of team tint, tint nearby neutral cloth.

    This is an art candidate, not a claim that a colour threshold recognizes all cloth.
    The original G/B/A channels are byte-identical so foot cutaway and other shader data survive.
    """
    source_r = mask[:, :, 0].astype(np.float32) / 255.0
    source_alpha = colour[:, :, 3]
    rgb = colour[:, :, :3].astype(np.float32)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    seed = (mask[:, :, 0] >= 96) & (source_alpha >= 32)
    if not seed.any():
        return mask.copy()

    yy, xx = np.indices(source_alpha.shape)
    if unit == "swordsman":
        # The linen is bright and broad. Opening rejects the sword blade, trim reflections,
        # and boot highlights before putting back one-pixel garment edges.
        distance = distance_transform_edt(~seed)
        y_min = int(np.where(seed)[0].min())
        cloth = (low >= 108) & (spread <= 36) & (distance <= 49) & (yy >= y_min - 3)
        cloth = binary_dilation(binary_opening(cloth, structure=np.ones((3, 3))), iterations=1)
        garment = cloth.astype(np.float32) * np.clip((low - 92.0) / 36.0, 0.0, 1.0)
    else:
        # Work outward from each original marking, which identifies the rider tabard,
        # shield, and horse trappings. Their cloth is darker than the white horse coat.
        garment = np.zeros(source_alpha.shape, dtype=np.float32)
        components, count = label(seed)
        for component in range(1, count + 1):
            ys, xs = np.where(components == component)
            if len(xs) < 5:
                continue
            cx, cy = float(xs.mean()), float(ys.mean())
            component_seed = components == component
            distance = distance_transform_edt(~component_seed)
            rider = cy < colour.shape[0] * 0.52 and len(xs) < 90
            if rider:
                section = (low >= 113) & (spread <= 38) & (distance <= 27)
            else:
                # A bounded field keeps the nearby horse face and flank outside the drape.
                section = ((low >= 65) & (low <= 157) & (spread <= 36) &
                           (distance <= 31) & (np.abs(xx - cx) <= 32) &
                           (np.abs(yy - cy) <= 35))
            section = binary_dilation(binary_opening(section, structure=np.ones((3, 3))), iterations=1)
            garment = np.maximum(garment, section.astype(np.float32))
    garment *= source_alpha >= 32
    # Existing team pixels are marking/trim, so they become untinted even if bright.
    garment *= 1.0 - source_r
    result = mask.copy()
    result[:, :, 0] = np.rint(np.clip(garment, 0.0, 1.0) * 255.0).astype(np.uint8)
    return result


def simulate(colour: np.ndarray, mask: np.ndarray, team: tuple[float, float, float]) -> Image.Image:
    result = colour.copy()
    amount = mask[:, :, 0].astype(np.float32)[:, :, None] / 255.0
    rgb = colour[:, :, :3].astype(np.float32)
    result[:, :, :3] = np.rint(rgb * ((1.0 - amount) + amount * np.asarray(team))).astype(np.uint8)
    return Image.fromarray(result, "RGBA")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", type=Path, required=True, help="Directory of extracted native colour/_m PNG pairs")
    parser.add_argument("--out", type=Path, default=Path("out/prototype"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    details = []
    for unit in UNITS:
        frames = []
        for facing in range(8):
            name = f"body_{unit}-{facing}"
            colour = np.asarray(Image.open(args.native / f"{name}.png").convert("RGBA"))
            mask = np.asarray(Image.open(args.native / f"{name}_m.png").convert("RGBA"))
            changed = invert_mask(colour, mask, unit)
            if not np.array_equal(mask[:, :, 1:], changed[:, :, 1:]):
                raise AssertionError("Non-team shader channels changed")
            if not np.array_equal(colour[:, :, 3], np.asarray(Image.open(args.native / f"{name}.png").convert("RGBA"))[:, :, 3]):
                raise AssertionError("Source silhouette changed")
            Image.fromarray(changed, "RGBA").save(args.out / f"{name}_m.png")
            frames.append((name, colour, mask, changed))
            details.append({"name": name, "oldTeamPixels": int((mask[:, :, 0] >= 128).sum()),
                            "newTeamPixels": int((changed[:, :, 0] >= 128).sum()),
                            "maskGreenBlueAlphaExact": True})
        cell_w = max(f[1].shape[1] for f in frames) * 3 + 22
        cell_h = max(f[1].shape[0] for f in frames) * 3 + 23
        sheet = Image.new("RGB", (cell_w * 8, cell_h * 4), (96, 96, 91))
        draw = ImageDraw.Draw(sheet)
        for col, (name, colour, mask, changed) in enumerate(frames):
            for row, (label, shown_mask, team) in enumerate((
                ("native red", mask, PALETTE["red"]),
                ("inverse red", changed, PALETTE["red"]),
                ("inverse blue", changed, PALETTE["blue"]),
                ("inverse mask R", changed, None),
            )):
                x, y = col * cell_w, row * cell_h
                if team is None:
                    a = shown_mask[:, :, 0]
                    view = Image.fromarray(np.stack((a, a, a), axis=2), "RGB")
                else:
                    view = simulate(colour, shown_mask, team)
                view = view.resize((view.width * 3, view.height * 3), Image.Resampling.NEAREST)
                sheet.paste(view, (x, y + 20), view if view.mode == "RGBA" else None)
                draw.text((x + 2, y + 2), f"{label} / {col}", fill=(255, 230, 140))
        sheet.save(args.out / f"{unit}-comparison.png")
    (args.out / "measurements.json").write_text(json.dumps(details, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
