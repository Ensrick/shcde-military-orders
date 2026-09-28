"""Render a 24-sprite Swordsman group with numbered review assets."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from concept_frames import cut_out_cross, native_cross_pixels
from prototype_masks import PALETTE, simulate
from swordsman_sword_motion_spots import spot_masks


ROOT = Path("out/photoshop-handoff")
CANVAS = (80, 185)
ANCHOR = (30, 155)


def fit_canvas(names: list[str], pivots: dict) -> None:
    """Choose a compact shared pivot-aligned view that fits every weapon pose."""
    global CANVAS, ANCHOR
    extent = []
    for name in names:
        sprite = Image.open(ROOT / "swordsman" / "source" / f"{name}.png").convert("RGBA")
        bounds = sprite.getchannel("A").getbbox()
        if bounds is None:
            raise ValueError(f"Empty sprite: {name}")
        pivot = pivots[name]
        dx = -pivot["x"] * sprite.width
        dy = -(1 - pivot["y"]) * sprite.height
        extent.append((dx + bounds[0], dy + bounds[1],
                       dx + bounds[2], dy + bounds[3]))
    left = min(box[0] for box in extent)
    top = min(box[1] for box in extent)
    right = max(box[2] for box in extent)
    bottom = max(box[3] for box in extent)
    ANCHOR = (round(5 - left), round(5 - top))
    CANVAS = (round(right - left + 12), round(bottom - top + 12))


def aligned(sprite: Image.Image, pivot: dict, background=(55, 55, 55, 255)) -> Image.Image:
    canvas = Image.new("RGBA", CANVAS, background)
    left = round(ANCHOR[0] - pivot["x"] * sprite.width)
    top = round(ANCHOR[1] - (1 - pivot["y"]) * sprite.height)
    bounds = sprite.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("Empty sprite")
    visible = sprite.crop(bounds)
    x, y = left + bounds[0], top + bounds[1]
    if not (0 <= x and 0 <= y and
            x + visible.width <= CANVAS[0] and
            y + visible.height <= CANVAS[1]):
        raise ValueError(f"Review canvas clips a {sprite.size} sprite at {(left, top)}")
    canvas.alpha_composite(visible, (x, y))
    return canvas


def load_region(track: Path, name: str, region: str) -> np.ndarray:
    return np.asarray(Image.open(track / f"{name}-{region}.png").convert("L")) >= 128


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int,
                        choices=(128, 152, 176, 200, 224, 248, 272, 296),
                        default=152)
    args = parser.parse_args()
    start = args.start
    names = [f"body_swordsman-{index}" for index in range(start, start + 24)]
    track = (Path("out/sam2-swordsman-attack-track") if start == 152 else
             Path(f"out/sam2-swordsman-attack-{start}-track"))
    out = (Path("out/sam2-swordsman-attack-preview") if start == 152 else
           Path(f"out/sam2-swordsman-attack-{start}-preview"))
    review_frames = out / "review-frames"
    out.mkdir(parents=True, exist_ok=True)
    review_frames.mkdir(parents=True, exist_ok=True)
    pivots = json.loads((ROOT / "pivots.json").read_text())
    fit_canvas(names, pivots)
    collage_frames = []
    mask_frames = []
    animation = []
    label_font = ImageFont.load_default(size=18)
    for phase, name in enumerate(names, 1):
        colour = np.asarray(Image.open(
            ROOT / "swordsman" / "source" / f"{name}.png").convert("RGBA"))
        native = np.asarray(Image.open(
            ROOT / "swordsman" / "native-mask" / f"{name}.png").convert("RGBA"))
        empty = np.zeros(colour.shape[:2], dtype=bool)
        chest = (load_region(track, name, "chest") if start != 248 else
                 empty.copy())
        skirt = load_region(track, name, "skirt")
        shield = (load_region(track, name, "shield") if start in
                  (152, 176, 200, 296) else empty.copy())
        if start == 296:
            # The fast turn makes the tracked tunic jump to the steel helmet
            # and the shield track can jump there too. The broad color draft
            # excludes helmet metal; intersect it with both tracked regions
            # without inheriting its sword and arm spill.
            rough = np.asarray(Image.open(
                ROOT / "swordsman" / "draft-team-mask" / f"{name}.png"
            ).convert("RGBA"))[:, :, 0]
            chest &= rough >= 64
            shield &= rough >= 64
            if not chest.any():
                chest = empty
        if start == 296 and chest.any():
            # Keep the remaining region close to the waistband.
            chest_bottom = int(np.where(chest)[0].max())
            skirt_top = int(np.where(skirt)[0].min())
            if skirt_top - chest_bottom > 15 or chest.sum() < 120:
                chest = empty
            elif chest.sum() < 300:
                yy = np.indices(chest.shape)[0]
                chest &= yy >= chest_bottom - 16
        rough_for_spot = None
        if start == 248 and name == "body_swordsman-256":
            rough_for_spot = np.asarray(Image.open(
                ROOT / "swordsman" / "draft-team-mask" / f"{name}.png"
            ).convert("RGBA"))[:, :, 0]
        extra_cloth, extra_shield = spot_masks(
            int(name.rsplit("-", 1)[1]), colour, rough_for_spot)
        chest |= extra_cloth
        shield |= extra_shield
        if not (colour.shape[:2] == native.shape[:2] == chest.shape ==
                skirt.shape == shield.shape):
            raise ValueError(f"Mask size differs for {name}")
        # This action faces the wooden reverse of the shield. The front face
        # has native cross-mask pixels; the reverse has none and stays wood.
        painted_shield = shield if np.any(shield & (native[:, :, 0] > 0)) else np.zeros_like(shield)
        team = native.copy()
        team[:, :, 0][chest | skirt | painted_shield] = 255
        cross = native_cross_pixels(colour, native, "swordsman")
        team[:, :, 0] = cut_out_cross(team[:, :, 0], native[:, :, 0],
                                      cross, "swordsman")
        if name == "body_swordsman-274":
            # Its chest cross sits below the old y<62 detector threshold.
            # Keep the native solid marking white without selecting the hem.
            yy = np.indices(chest.shape)[0]
            team[:, :, 0][(native[:, :, 0] >= 128) & chest &
                           (yy < int(np.where(skirt)[0].min()))] = 0
        shield_cross = painted_shield & (native[:, :, 0] > 0)
        team[:, :, 0][shield_cross] = np.minimum(
            team[:, :, 0][shield_cross], 255 - native[:, :, 0][shield_cross])
        if not np.array_equal(team[:, :, 1:], native[:, :, 1:]):
            raise AssertionError(f"Non-team mask channels changed for {name}")
        Image.fromarray(team, "RGBA").save(out / f"{name}-team-mask.png")
        preview_source = colour.copy()
        base_rgb = colour[:, :, :3].astype(np.float32)
        white_rgb = np.minimum(245.0, 180.0 + 0.45 * base_rgb)
        strength = native[:, :, 0].astype(np.float32)[:, :, None] / 255.0
        mixed = base_rgb * (1.0 - strength) + white_rgb * strength
        preview_source[:, :, :3][shield_cross] = np.rint(
            mixed[shield_cross]).astype(np.uint8)
        Image.fromarray(preview_source, "RGBA").save(
            out / f"{name}-source-white-shield-cross.png")
        red = simulate(preview_source, team, PALETTE["red"])
        red.save(review_frames / f"{name}-red.png")
        shown = aligned(red, pivots[name]).convert("RGB")
        collage_frames.append(shown)
        masked = colour.copy()
        chosen = chest | skirt | painted_shield
        masked[:, :, :3][chosen] = (0.35 * masked[:, :, :3][chosen] +
                                    0.65 * np.array([0, 255, 255])).astype(np.uint8)
        mask_frames.append(aligned(Image.fromarray(masked, "RGBA"),
                                   pivots[name]).convert("RGB"))
        large = shown.resize((CANVAS[0] * 5, CANVAS[1] * 5),
                             Image.Resampling.NEAREST)
        review = Image.new("RGB", (large.width, large.height + 28), (55, 55, 55))
        review.paste(large, (0, 28))
        ImageDraw.Draw(review).text((8, 4), f"{phase:02d}/24  {name}",
                                    fill=(255, 230, 150), font=label_font)
        review.save(review_frames / f"{name}-red-5x.png")
        animation.append(review.quantize(colors=256, dither=Image.Dither.NONE))
        print(name, "cloth", int((chest | skirt).sum()), "painted shield",
              int(painted_shield.sum()), "cross", int(cross.sum()))
    tile_w, tile_h = CANVAS[0] * 4, CANVAS[1] * 4
    header = 28
    for filename, frames in (("red-action-numbered-collage.png", collage_frames),
                             ("region-mask-numbered-collage.png", mask_frames)):
        sheet = Image.new("RGB", (tile_w * 4, (tile_h + header) * 6),
                          (55, 55, 55))
        draw = ImageDraw.Draw(sheet)
        for i, frame in enumerate(frames):
            x, y = (i % 4) * tile_w, (i // 4) * (tile_h + header)
            draw.text((x + 8, y + 4), f"{i + 1:02d}/24   sprite {start + i}",
                      fill=(255, 230, 150), font=label_font)
            sheet.paste(frame.resize((tile_w, tile_h),
                                     Image.Resampling.NEAREST), (x, y + header))
        sheet.save(out / filename)
    animation[0].save(out / "red-action.gif", save_all=True,
                      append_images=animation[1:], duration=130,
                      loop=0, disposal=2, optimize=False)
    with ZipFile(out / "red-action-review.zip", "w", compression=ZIP_DEFLATED) as archive:
        for filename in ("red-action.gif", "red-action-numbered-collage.png",
                         "region-mask-numbered-collage.png"):
            archive.write(out / filename, filename)
        for path in sorted(review_frames.glob("*.png")):
            archive.write(path, f"review-frames/{path.name}")


if __name__ == "__main__":
    main()
