"""Two hand-bounded concept frames; these are not a full animation atlas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_closing, binary_dilation, label

from prototype_masks import PALETTE, simulate


GARMENTS = {
    ("swordsman", 3): [
        [(10, 34), (12, 32), (15, 32), (25, 32), (28, 33),
         (30, 36), (30, 40), (28, 43), (11, 43), (9, 37)],  # chest below mail
        [(10, 30), (13, 30), (14, 31), (14, 33), (10, 34)],  # left shoulder cloth
        [(29, 30), (30, 30), (30, 35), (27, 35), (27, 32)],  # right shoulder cloth
        [(10, 41), (29, 41), (31, 50), (9, 50)],  # cloth bordering belt
        [(9, 47), (32, 47), (37, 71), (34, 79), (10, 77), (7, 69)],  # tabard and hem
    ],
    ("knight", 2): [
        [(57, 32), (64, 31), (66, 34), (66, 41), (64, 43),
         (57, 43)],  # chest cloth starts below the neck mail
        [(58, 42), (70, 42), (69, 50), (56, 53)],  # waist around belt
        [(51, 46), (80, 45), (91, 48), (95, 57), (85, 69),
         (50, 70)],  # rider skirt and the white flap beside the shield
        [(16, 40), (31, 38), (45, 38), (55, 48), (55, 79), (51, 95),
         (50, 118), (40, 128), (9, 127), (2, 106), (7, 72)],  # rear caparison and outer hem
        [(65, 77), (84, 76), (96, 83), (99, 98), (100, 133),
         (86, 138), (59, 138), (53, 114)],  # front caparison and outer hem
        [(82, 63), (93, 59), (108, 60), (117, 75), (108, 96),
         (93, 103), (79, 92), (77, 78)],  # covering over neck
        [(110, 61), (121, 60), (133, 67), (137, 80), (133, 95),
         (121, 100), (111, 91), (105, 76)],  # covering over head and face
    ],
}

PROTECTED = {
    ("swordsman", 3): [
        [(14, 29), (26, 29), (26, 31), (15, 31)],  # lower aventail edge
    ],
    ("knight", 2): [
        [(47, 17), (55, 18), (56, 30), (55, 39),
         (51, 42), (47, 40)],  # armored arm, including its inner outline
        [(10, 114), (23, 115), (24, 148), (3, 151)],  # rear hoof below the caparison
    ],
}

WEAPONS = {
    ("swordsman", 3): [],
    ("knight", 2): [
        [(81, 2), (85, 3), (70, 30), (66, 38), (63, 46),
         (60, 50), (58, 48), (62, 41), (65, 34), (68, 28)],  # blade and its red outer edge
    ],
}


def native_cross_pixels(colour: np.ndarray, original: np.ndarray, unit: str) -> np.ndarray:
    """Separate native team-mask crosses from native team-mask trim and straps."""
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
            # Small marks low on the rider are tabard-edge trim, not crosses.
            is_cross = len(ys) >= 180 or (len(ys) >= 10 and ys.mean() < colour.shape[0] * 0.24)
        if is_cross:
            selected |= part
    # The Swordsman's cross is small, so expanding beyond the native team mask
    # makes it visibly too thick. Knight crosses tolerate the one-pixel edge.
    edge = binary_dilation(selected, iterations=1)
    if unit == "swordsman":
        edge &= original[:, :, 0] > 0
    return edge & (colour[:, :, 3] >= 32)


def knight_chest_mark_pixels(colour: np.ndarray, original: np.ndarray) -> np.ndarray:
    """The native torso mark is partly hidden by the diagonal sword in this facing."""
    cross = native_cross_pixels(colour, original, "knight")
    return cross & (np.indices(cross.shape)[0] < 50)


def knight_neck_mail_pixels(size: tuple[int, int]) -> np.ndarray:
    mail = Image.new("L", size, 0)
    ImageDraw.Draw(mail).polygon([(57, 29), (65, 29), (65, 31), (57, 31)], fill=255)
    return np.asarray(mail) > 0


def knight_visible_chest_cross_pixels(size: tuple[int, int]) -> np.ndarray:
    """A small interim cross on visible cloth, clear of mail, arm, and sword."""
    cross = np.zeros((size[1], size[0]), dtype=bool)
    cross[34:41, 60:62] = True
    cross[36:38, 59:64] = True
    return cross


def cut_out_cross(team_r: np.ndarray, original_r: np.ndarray,
                  cross: np.ndarray, unit: str) -> np.ndarray:
    """Use the native cross as a white cutout in an otherwise team-coloured mask."""
    result = team_r.copy()
    if unit == "swordsman":
        # Complement the native alpha, including its soft edge, so the cross
        # keeps the source art's apparent width instead of growing one pixel.
        result[cross] = np.minimum(result[cross], 255 - original_r[cross])
    else:
        result[cross] = 0
    return result


def fill_barding_pinholes(colour: np.ndarray, team_r: np.ndarray) -> np.ndarray:
    """Close isolated pale pixels inside the Knight's caparison and lower edge."""
    rgb = colour[:, :, :3].astype(np.int16)
    neutral = (rgb.min(axis=2) >= 49) & ((rgb.max(axis=2) - rgb.min(axis=2)) <= 64)
    yy, xx = np.indices(team_r.shape)
    lower_barding = (yy >= colour.shape[0] * 0.37) & (xx < colour.shape[1] * 0.75)
    closed = binary_closing(team_r >= 128, structure=np.ones((3, 3), dtype=bool))
    pinholes = closed & (team_r < 128) & neutral & (colour[:, :, 3] >= 32) & lower_barding
    result = team_r.copy()
    result[pinholes] = 255
    return result


def protected_pixels(size: tuple[int, int], unit: str, facing: int) -> np.ndarray:
    protected = Image.new("L", size, 0)
    for polygon in PROTECTED[unit, facing]:
        ImageDraw.Draw(protected).polygon(polygon, fill=255)
    return np.asarray(protected) > 0


def weapon_pixels(size: tuple[int, int], unit: str, facing: int) -> np.ndarray:
    weapon = Image.new("L", size, 0)
    for polygon in WEAPONS[unit, facing]:
        ImageDraw.Draw(weapon).polygon(polygon, fill=255)
    result = np.asarray(weapon) > 0
    if unit == "knight":
        # The broad exclusion used on the blade also erased the cloth directly
        # beside it. Follow the blade itself while it crosses the rider's chest.
        result = result.copy()
        result[29:47] = False
        for y in range(29, 47):
            x = 85 - y // 2
            result[y, x-2:x+1] = True
    return result


def sword_tip_pixels(colour: np.ndarray) -> np.ndarray:
    """Find the Knight's isolated blade tip above the rider in this walk facing."""
    upper = colour[:, :, 3] >= 32
    upper[12:, :] = False
    components, count = label(upper, structure=np.ones((3, 3), dtype=bool))
    candidates = []
    for component in range(1, count + 1):
        ys, xs = np.where(components == component)
        if len(xs) >= 10 and xs.min() >= 69 and ys.min() <= 6:
            candidates.append((xs.mean(), component))
    if not candidates:
        raise ValueError("Knight sword tip was not found in the walking frame")
    return components == max(candidates)[1]


def mask_for_frame(colour: np.ndarray, original: np.ndarray, unit: str, facing: int,
                   style: str = "inverse") -> np.ndarray:
    if style not in {"inverse", "uniform"}:
        raise ValueError(f"Unknown colour style: {style}")
    size = (colour.shape[1], colour.shape[0])
    garment = Image.new("L", size, 0)
    for polygon in GARMENTS[unit, facing]:
        ImageDraw.Draw(garment).polygon(polygon, fill=255)
    roi = np.asarray(garment) > 0
    protected_roi = protected_pixels(size, unit, facing)
    rgb = colour[:, :, :3].astype(np.int16)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    # Add neutral fabric within these two known poses. The native cross and trim
    # pixels already belong to the owner-colour mask.
    # Keep partially transparent cloth pixels at the outline so a pale fringe
    # does not remain between the caparison and the background.
    edge_alpha = 32 if unit == "knight" else 64
    selected = roi & (low >= 49) & (spread <= 64) & (colour[:, :, 3] >= edge_alpha)
    result = original.copy()
    base_r = original[:, :, 0].copy()
    if unit == "knight":
        base_r[knight_chest_mark_pixels(colour, original)] = 0
    # Form a solid team-colour cloth layer first. The inverse style then turns
    # off team tint precisely where the original mask already marks a cross.
    # The untouched source RGB underneath those pixels is white.
    result[:, :, 0] = np.where(selected, 255, base_r).astype(np.uint8)
    if unit == "knight":
        result[:, :, 0] = fill_barding_pinholes(colour, result[:, :, 0])
    if style == "inverse":
        cross = native_cross_pixels(colour, original, unit)
        if unit == "knight":
            cross &= ~knight_chest_mark_pixels(colour, original)
        result[:, :, 0] = cut_out_cross(result[:, :, 0], original[:, :, 0], cross, unit)
    result[:, :, 0] = np.where(protected_roi, original[:, :, 0],
                               result[:, :, 0]).astype(np.uint8)
    result[:, :, 0][weapon_pixels(size, unit, facing)] = 0
    if unit == "knight":
        result[:, :, 0][knight_neck_mail_pixels(size)] = 0
        result[:, :, 0][sword_tip_pixels(colour)] = 0
        if style == "inverse":
            result[:, :, 0][knight_visible_chest_cross_pixels(size)] = 0
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("out/concept"))
    parser.add_argument("--style", choices=("inverse", "uniform"), default="inverse")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    items = []
    evidence = []
    for (unit, facing) in GARMENTS:
        name = f"body_{unit}-{facing}"
        colour = np.asarray(Image.open(args.native / f"{name}.png").convert("RGBA"))
        original = np.asarray(Image.open(args.native / f"{name}_m.png").convert("RGBA"))
        candidate = mask_for_frame(colour, original, unit, facing, args.style)
        assert np.array_equal(candidate[:, :, 1:], original[:, :, 1:])
        Image.fromarray(candidate, "RGBA").save(args.out / f"{name}_m.png")
        if args.style == "inverse":
            cross = native_cross_pixels(colour, original, unit)
            if unit == "knight":
                cross &= ~knight_chest_mark_pixels(colour, original)
                cross |= knight_visible_chest_cross_pixels((colour.shape[1], colour.shape[0]))
            overlay = np.zeros_like(colour)
            overlay[:, :, :3] = 255
            overlay[:, :, 3] = np.where(cross,
                                         original[:, :, 0] if unit == "swordsman" else 255,
                                         0).astype(np.uint8)
            Image.fromarray(overlay, "RGBA").save(args.out / f"{name}_white-cross-overlay.png")
        items.append((unit, facing, colour, original, candidate))
        evidence.append({"sprite": name,
                         "style": args.style,
                         "originalTeamPixels": int((original[:, :, 0] >= 128).sum()),
                         "newTeamPixels": int((candidate[:, :, 0] >= 128).sum()),
                         "oldMarkingPixelsStillTinted": int(((original[:, :, 0] >= 128) &
                                                               (candidate[:, :, 0] >= 128)).sum()),
                         "maskGreenBlueAlphaUnchanged": True,
                         "sourceColourAndSilhouetteUnchanged": True})

    card_w, row_h = 400, 385
    card_h = 1585 if args.style == "inverse" else 1200
    sheet = Image.new("RGB", (card_w * len(items), card_h), (91, 91, 86))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for column, (unit, facing, colour, native, candidate) in enumerate(items):
        x = column * card_w
        draw.text((x + 12, 10), unit.title(), fill="white", font=font)
        rows = [("Stock red", native, PALETTE["red"])]
        if args.style == "inverse":
            rows.append(("Cloth layer, red", mask_for_frame(colour, native, unit,
                                                              facing,
                                                              "uniform"), PALETTE["red"]))
        rows.extend(((f"{args.style.title()} red", candidate, PALETTE["red"]),
                     (f"{args.style.title()} blue", candidate, PALETTE["blue"])))
        for row, (label, mask, team) in enumerate(rows):
            y = 35 + row * row_h
            draw.text((x + 10, y), label, fill=(244, 222, 157), font=font)
            image = simulate(colour, mask, team)
            image = image.resize((image.width * 2, image.height * 2), Image.Resampling.NEAREST)
            sheet.paste(image, (x + 100, y + 22), image)
    sheet.save(args.out / f"{args.style}-colour-concept.png")
    (args.out / "evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
