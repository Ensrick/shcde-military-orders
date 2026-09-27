"""Two hand-bounded concept frames; these are not a full animation atlas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, label

from prototype_masks import PALETTE, simulate


GARMENTS = {
    ("swordsman", 3): [
        [(10, 29), (26, 29), (30, 36), (28, 43), (11, 43), (9, 37)],  # chest
        [(10, 41), (29, 41), (31, 50), (9, 50)],  # cloth bordering belt
        [(9, 47), (32, 47), (37, 71), (34, 79), (10, 77), (7, 69)],  # tabard and hem
    ],
    ("knight", 2): [
        [(58, 30), (69, 30), (69, 40), (66, 44), (57, 43)],  # chest, inside the armored arm
        [(58, 42), (70, 42), (69, 50), (56, 53)],  # waist around belt
        [(51, 48), (72, 47), (83, 60), (82, 68), (50, 68)],  # rider skirt and trim
        [(17, 42), (31, 39), (44, 42), (53, 54), (54, 79), (50, 94),
         (49, 117), (39, 126), (11, 125), (4, 105), (10, 73)],  # entire rear caparison
        [(66, 78), (83, 77), (94, 84), (96, 98), (95, 132),
         (84, 136), (60, 136), (55, 113)],  # front caparison, including lower hem
    ],
}

PROTECTED = {
    ("swordsman", 3): [],
    ("knight", 2): [
        [(47, 17), (54, 18), (55, 39), (50, 48), (46, 45)],  # armored forearm
        [(10, 114), (23, 115), (24, 148), (3, 151)],  # rear hoof below the caparison
        [(95, 55), (138, 50), (138, 113), (100, 109)],  # exposed horse head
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
            is_cross = len(ys) >= 180 or (len(ys) >= 10 and ys.mean() < colour.shape[0] * 0.35)
        if is_cross:
            selected |= part
    # A one-pixel edge keeps the warped cloth from leaking through antialiasing.
    return binary_dilation(selected, iterations=1) & (colour[:, :, 3] >= 32)


def mask_for_frame(colour: np.ndarray, original: np.ndarray, unit: str, facing: int,
                   style: str = "inverse") -> np.ndarray:
    if style not in {"inverse", "uniform"}:
        raise ValueError(f"Unknown colour style: {style}")
    size = (colour.shape[1], colour.shape[0])
    garment = Image.new("L", size, 0)
    protected = Image.new("L", size, 0)
    for polygon in GARMENTS[unit, facing]:
        ImageDraw.Draw(garment).polygon(polygon, fill=255)
    for polygon in PROTECTED[unit, facing]:
        ImageDraw.Draw(protected).polygon(polygon, fill=255)
    roi = np.asarray(garment) > 0
    protected_roi = np.asarray(protected) > 0
    rgb = colour[:, :, :3].astype(np.int16)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    # Add neutral fabric within these two known poses. The native cross and trim
    # pixels already belong to the owner-colour mask.
    selected = roi & (low >= 49) & (spread <= 64) & (colour[:, :, 3] >= 64)
    result = original.copy()
    # Form a solid team-colour cloth layer first. The inverse style then turns
    # off team tint precisely where the original mask already marks a cross.
    # The untouched source RGB underneath those pixels is white.
    result[:, :, 0] = np.where(selected, 255, original[:, :, 0]).astype(np.uint8)
    if style == "inverse":
        result[:, :, 0][native_cross_pixels(colour, original, unit)] = 0
    result[:, :, 0] = np.where(protected_roi, 0, result[:, :, 0]).astype(np.uint8)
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
            overlay = np.zeros_like(colour)
            overlay[:, :, :3] = 255
            overlay[:, :, 3] = cross.astype(np.uint8) * 255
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
