"""Render the 24-frame Swordsman sword action with numbered review assets."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from concept_frames import cut_out_cross, native_cross_pixels
from prototype_masks import PALETTE, simulate


ROOT = Path("out/photoshop-handoff")
TRACK = Path("out/sam2-swordsman-attack-track")
OUT = Path("out/sam2-swordsman-attack-preview")
REVIEW = OUT / "review-frames"
NAMES = [f"body_swordsman-{index}" for index in range(152, 176)]
CANVAS = (80, 155)
ANCHOR = (30, 125)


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


def load_region(name: str, region: str) -> np.ndarray:
    return np.asarray(Image.open(TRACK / f"{name}-{region}.png").convert("L")) >= 128


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    REVIEW.mkdir(parents=True, exist_ok=True)
    pivots = json.loads((ROOT / "pivots.json").read_text())
    collage_frames = []
    mask_frames = []
    animation = []
    label_font = ImageFont.load_default(size=18)
    for phase, name in enumerate(NAMES, 1):
        colour = np.asarray(Image.open(
            ROOT / "swordsman" / "source" / f"{name}.png").convert("RGBA"))
        native = np.asarray(Image.open(
            ROOT / "swordsman" / "native-mask" / f"{name}.png").convert("RGBA"))
        chest, skirt, shield = (load_region(name, region)
                                for region in ("chest", "skirt", "shield"))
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
        shield_cross = painted_shield & (native[:, :, 0] > 0)
        team[:, :, 0][shield_cross] = np.minimum(
            team[:, :, 0][shield_cross], 255 - native[:, :, 0][shield_cross])
        if not np.array_equal(team[:, :, 1:], native[:, :, 1:]):
            raise AssertionError(f"Non-team mask channels changed for {name}")
        Image.fromarray(team, "RGBA").save(OUT / f"{name}-team-mask.png")
        preview_source = colour.copy()
        base_rgb = colour[:, :, :3].astype(np.float32)
        white_rgb = np.minimum(245.0, 180.0 + 0.45 * base_rgb)
        strength = native[:, :, 0].astype(np.float32)[:, :, None] / 255.0
        mixed = base_rgb * (1.0 - strength) + white_rgb * strength
        preview_source[:, :, :3][shield_cross] = np.rint(
            mixed[shield_cross]).astype(np.uint8)
        Image.fromarray(preview_source, "RGBA").save(
            OUT / f"{name}-source-white-shield-cross.png")
        red = simulate(preview_source, team, PALETTE["red"])
        red.save(REVIEW / f"{name}-red.png")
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
        review.save(REVIEW / f"{name}-red-5x.png")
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
            draw.text((x + 8, y + 4), f"{i + 1:02d}/24   sprite {152 + i}",
                      fill=(255, 230, 150), font=label_font)
            sheet.paste(frame.resize((tile_w, tile_h),
                                     Image.Resampling.NEAREST), (x, y + header))
        sheet.save(OUT / filename)
    animation[0].save(OUT / "red-action.gif", save_all=True,
                      append_images=animation[1:], duration=130,
                      loop=0, disposal=2, optimize=False)
    with ZipFile(OUT / "red-action-review.zip", "w", compression=ZIP_DEFLATED) as archive:
        for filename in ("red-action.gif", "red-action-numbered-collage.png",
                         "region-mask-numbered-collage.png"):
            archive.write(OUT / filename, filename)
        for path in sorted(REVIEW.glob("*.png")):
            archive.write(path, f"review-frames/{path.name}")


if __name__ == "__main__":
    main()
