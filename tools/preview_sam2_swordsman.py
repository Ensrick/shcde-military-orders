"""Render a red review of SAM 2 Swordsman cloth, sword protection, and shield."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, label

from concept_frames import cut_out_cross, native_cross_pixels
from prototype_masks import PALETTE, simulate


ROOT = Path("out/photoshop-handoff/swordsman")
CLOTH = Path("out/sam2-sword-refined-trial")
SHIELD = Path("out/sam2-shield-walk-trial")
OUT = Path("out/sam2-swordsman-red-preview")
NAMES = [f"body_swordsman-{3 + 8 * i}" for i in range(16)]
REVIEW = OUT / "review-frames"


def shoulder_cloth(colour: np.ndarray, pivot: dict,
                   sword: np.ndarray, cross: np.ndarray) -> np.ndarray:
    """Select the pale cloth between the aventail and chainmail sleeves."""
    height, width = colour.shape[:2]
    left = round(38 - pivot["x"] * width)
    top = round(106 - (1 - pivot["y"]) * height)
    yy, xx = np.indices((height, width))
    aligned_x, aligned_y = xx + left, yy + top
    rgb = colour[:, :, :3].astype(np.int16)
    neutral = (rgb.max(axis=2) - rgb.min(axis=2)) <= 35
    light = rgb.mean(axis=2)
    left_strip = ((aligned_x >= 20) & (aligned_x <= 27) &
                  (aligned_y >= 31) & (aligned_y <= 45) &
                  (aligned_x <= 22 + 0.6 * (aligned_y - 31)) &
                  (light >= 145))
    right_strip = ((aligned_x >= 42) & (aligned_x <= 47) &
                   (aligned_y >= 30) & (aligned_y <= 44) &
                   (light >= 130))
    sword_edge = binary_dilation(sword, iterations=2)
    selected = ((left_strip | right_strip) & neutral &
                (colour[:, :, 3] >= 32) & ~sword_edge & ~cross)
    components, _ = label(selected, structure=np.ones((3, 3), dtype=np.uint8))
    sizes = np.bincount(components.ravel())
    return selected & (sizes[components] >= 3)


def pale_left_skirt_edge(colour: np.ndarray, cloth: np.ndarray,
                         team_r: np.ndarray, cross: np.ndarray,
                         phase: int) -> np.ndarray:
    """Close pale one-pixel gaps at the left fabric edge, clear of the blade."""
    if phase not in (0, 1, 2, 3, 11, 12, 13, 14, 15):
        return np.zeros(cloth.shape, dtype=bool)
    yy, xx = np.indices(cloth.shape)
    bottom = np.where(cloth & (yy >= 48), yy, -1).max(axis=0)
    rgb = colour[:, :, :3].astype(np.int16)
    light = rgb.mean(axis=2) > 150
    neutral = rgb.max(axis=2) - rgb.min(axis=2) < 30
    return ((yy >= 49) & (yy <= 82) & (yy < bottom[None, :] - 1) &
            (xx < colour.shape[1] * 0.4) & (colour[:, :, 3] >= 32) &
            light & neutral & binary_dilation(cloth, iterations=2) &
            (team_r < 100) & ~cross)


def save_motion_review(frames: list[tuple[str, Image.Image]]) -> None:
    """Keep sprite pixels and pivots stable in a slow, zoomed review GIF."""
    REVIEW.mkdir(parents=True, exist_ok=True)
    pivots = json.loads(Path("out/photoshop-handoff/pivots.json").read_text())
    canvas_size = (72, 176)
    anchor = (38, 106)
    zoom = 5
    label_height = 28
    animation = []
    for index, (name, red) in enumerate(frames, 1):
        red.save(REVIEW / f"{name}-red.png")
        pivot = pivots[name]
        left = round(anchor[0] - pivot["x"] * red.width)
        top = round(anchor[1] - (1 - pivot["y"]) * red.height)
        if not (0 <= left and 0 <= top and
                left + red.width <= canvas_size[0] and
                top + red.height <= canvas_size[1]):
            raise ValueError(f"Review canvas clips {name}")
        canvas = Image.new("RGBA", canvas_size, (55, 55, 55, 255))
        canvas.alpha_composite(red, (left, top))
        large = canvas.convert("RGB").resize(
            (canvas_size[0] * zoom, canvas_size[1] * zoom),
            Image.Resampling.NEAREST)
        review = Image.new("RGB", (large.width, large.height + label_height),
                           (55, 55, 55))
        review.paste(large, (0, label_height))
        ImageDraw.Draw(review).text(
            (8, 4), f"{index:02d}/16  {name}", fill=(255, 230, 150),
            font=ImageFont.load_default(size=18))
        review.save(REVIEW / f"{name}-red-5x.png")
        animation.append(review.quantize(colors=256, dither=Image.Dither.NONE))
    animation[0].save(OUT / "red-walk.gif", save_all=True,
                      append_images=animation[1:], duration=170,
                      loop=0, disposal=2, optimize=False)
    with ZipFile(OUT / "red-walk-review.zip", "w", compression=ZIP_DEFLATED) as archive:
        archive.write(OUT / "red-walk.gif", "red-walk.gif")
        archive.write(OUT / "red-walk-numbered-collage.png",
                      "red-walk-numbered-collage.png")
        for path in sorted(REVIEW.glob("*.png")):
            archive.write(path, f"review-frames/{path.name}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pivots = json.loads(Path("out/photoshop-handoff/pivots.json").read_text())
    panels = []
    details = []
    animation_frames = []
    for phase, name in enumerate(NAMES):
        colour = np.asarray(Image.open(ROOT / "source" / f"{name}.png").convert("RGBA"))
        native = np.asarray(Image.open(ROOT / "native-mask" / f"{name}.png").convert("RGBA"))
        cloth = np.asarray(Image.open(CLOTH / f"{name}-cloth-protected.png").convert("L")) >= 128
        sword = np.asarray(Image.open(CLOTH / f"{name}-sword-protection.png").convert("L")) >= 128
        face = np.asarray(Image.open(SHIELD / f"{name}-face.png").convert("L")) >= 128
        if not (colour.shape[:2] == native.shape[:2] == cloth.shape == face.shape == sword.shape):
            raise ValueError(f"Image dimensions differ for {name}")
        team = native.copy()
        team[:, :, 0][cloth | face] = 255
        cross = native_cross_pixels(colour, native, "swordsman")
        team[:, :, 0] = cut_out_cross(team[:, :, 0], native[:, :, 0], cross, "swordsman")
        # The shield cross can fragment when edge-on; use every native cross
        # pixel that intersects the separately tracked shield face.
        shield_cross = face & (native[:, :, 0] > 0)
        team[:, :, 0][shield_cross] = np.minimum(
            team[:, :, 0][shield_cross], 255 - native[:, :, 0][shield_cross])
        shoulders = shoulder_cloth(colour, pivots[name], sword,
                                   cross | shield_cross)
        team[:, :, 0][shoulders] = 255
        Image.fromarray((shoulders * 255).astype(np.uint8)).save(
            OUT / f"{name}-shoulder-additions.png")
        skirt_edge = pale_left_skirt_edge(colour, cloth, team[:, :, 0],
                                          cross | shield_cross, phase)
        team[:, :, 0][skirt_edge] = 255
        Image.fromarray((skirt_edge * 255).astype(np.uint8)).save(
            OUT / f"{name}-skirt-edge-additions.png")
        # The stock mask also touches the sword in crossing poses. Remove
        # those native team pixels as well as the new cloth selection.
        team[:, :, 0][sword] = 0
        if not np.array_equal(team[:, :, 1:], native[:, :, 1:]):
            raise AssertionError(f"Non-team mask channels changed for {name}")
        if np.any(team[:, :, 0][sword] != 0):
            raise AssertionError(f"Sword retained team color for {name}")
        Image.fromarray(team, "RGBA").save(OUT / f"{name}-team-mask.png")
        # The shield art is gray under its team-color cross. Mask inversion
        # alone reveals a gray cross, so brighten those source pixels in this
        # preview to show the requested white shield cross.
        preview_source = colour.copy()
        base_rgb = colour[:, :, :3].astype(np.float32)
        white_rgb = np.minimum(245.0, 180.0 + 0.45 * base_rgb)
        strength = native[:, :, 0].astype(np.float32)[:, :, None] / 255.0
        mixed = base_rgb * (1.0 - strength) + white_rgb * strength
        preview_source[:, :, :3][shield_cross] = np.rint(mixed[shield_cross]).astype(np.uint8)
        Image.fromarray(preview_source, "RGBA").save(
            OUT / f"{name}-source-white-shield-cross.png")
        red = simulate(preview_source, team, PALETTE["red"])
        red.save(OUT / f"{name}-red.png")
        animation_frames.append((name, red))
        background = Image.new("RGBA", red.size, (55, 55, 55, 255))
        background.alpha_composite(red)
        panel = background.convert("RGB").resize(
            (red.width * 4, red.height * 4), Image.Resampling.NEAREST)
        panels.append((name, panel))
        if name in {f"body_swordsman-{n}" for n in (43, 51, 59, 67, 75, 83)}:
            details.append((name, colour, red))
        print(name, "cloth", int(cloth.sum()), "shield", int(face.sum()),
              "shoulders", int(shoulders.sum()), "skirt edge", int(skirt_edge.sum()),
              "cross", int(cross.sum()))
    width = max(panel.width for _, panel in panels)
    header = 32
    height = max(panel.height for _, panel in panels) + header
    sheet = Image.new("RGB", (width * 4, height * 4), (55, 55, 55))
    draw = ImageDraw.Draw(sheet)
    for i, (name, panel) in enumerate(panels):
        x, y = (i % 4) * width, (i // 4) * height
        draw.text((x + 6, y + 3), f"{i + 1:02d} / 16   sprite {3 + 8 * i}",
                  fill=(255, 230, 150), font=ImageFont.load_default(size=20))
        sheet.paste(panel, (x, y + header))
    sheet.save(OUT / "red-walk-all-frames.png")
    sheet.save(OUT / "red-walk-numbered-collage.png")
    crop = (5, 12, 50, 76)
    zoom = 10
    detail_width = (crop[2] - crop[0]) * zoom
    detail_height = (crop[3] - crop[1]) * zoom + 25
    detail = Image.new("RGB", (detail_width * 2, detail_height * len(details)),
                       (55, 55, 55))
    draw = ImageDraw.Draw(detail)
    for row, (name, source, red) in enumerate(details):
        for col, (label, sprite) in enumerate((("source", Image.fromarray(source)),
                                                ("red preview", red))):
            base = Image.new("RGBA", sprite.size, (55, 55, 55, 255))
            base.alpha_composite(sprite)
            panel = base.convert("RGB").crop(crop).resize(
                (detail_width, detail_height - 25), Image.Resampling.NEAREST)
            x, y = col * detail_width, row * detail_height
            draw.text((x + 4, y + 4), f"{name} {label}", fill=(255, 230, 150))
            detail.paste(panel, (x, y + 25))
    detail.save(OUT / "red-shield-sword-detail.png")
    save_motion_review(animation_frames)


if __name__ == "__main__":
    main()
