"""Two hand-bounded concept frames; these are not a full animation atlas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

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
        [(10, 72), (19, 68), (36, 69), (48, 76), (52, 91),
         (48, 114), (39, 124), (11, 122), (4, 103)],  # rear caparison below the exposed rump
        [(62, 100), (78, 100), (89, 108), (96, 119), (93, 129),
         (84, 134), (60, 132), (55, 113)],  # front caparison below the exposed shoulder
    ],
}

CROSSES = {
    ("swordsman", 3): [[(10, 31), (28, 31), (29, 42), (9, 42)]],
    ("knight", 2): [
        [(58, 30), (70, 30), (70, 43), (57, 43)],  # rider cross
        [(18, 82), (49, 82), (49, 114), (17, 114)],  # rear barding cross
        [(63, 98), (92, 98), (92, 129), (62, 129)],  # front barding cross
        [(78, 26), (93, 26), (93, 53), (77, 53)],  # shield cross, if visible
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


def mask_for_frame(colour: np.ndarray, original: np.ndarray, unit: str, facing: int) -> np.ndarray:
    size = (colour.shape[1], colour.shape[0])
    garment = Image.new("L", size, 0)
    crosses = Image.new("L", size, 0)
    protected = Image.new("L", size, 0)
    for polygon in GARMENTS[unit, facing]:
        ImageDraw.Draw(garment).polygon(polygon, fill=255)
    for polygon in CROSSES[unit, facing]:
        ImageDraw.Draw(crosses).polygon(polygon, fill=255)
    for polygon in PROTECTED[unit, facing]:
        ImageDraw.Draw(protected).polygon(polygon, fill=255)
    roi = np.asarray(garment) > 0
    cross_roi = np.asarray(crosses) > 0
    protected_roi = np.asarray(protected) > 0
    rgb = colour[:, :, :3].astype(np.int16)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    # Only neutral fabric within these two known poses. Native team pixels are the
    # original crosses/trim and become white. All other mask channels are identical.
    selected = roi & (low >= 49) & (spread <= 64) & (colour[:, :, 3] >= 64)
    result = original.copy()
    # Keep the stock team tint on hem/waist trim. Only actual cross locations
    # lose their old tint; the colour spread is then filled into the garment.
    result[:, :, 0] = np.where(selected, 255, original[:, :, 0]).astype(np.uint8)
    result[:, :, 0] = np.where(cross_roi & (original[:, :, 0] >= 80), 0, result[:, :, 0]).astype(np.uint8)
    result[:, :, 0] = np.where(protected_roi, 0, result[:, :, 0]).astype(np.uint8)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("out/concept"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    items = []
    evidence = []
    for (unit, facing) in GARMENTS:
        name = f"body_{unit}-{facing}"
        colour = np.asarray(Image.open(args.native / f"{name}.png").convert("RGBA"))
        original = np.asarray(Image.open(args.native / f"{name}_m.png").convert("RGBA"))
        inverse = mask_for_frame(colour, original, unit, facing)
        assert np.array_equal(inverse[:, :, 1:], original[:, :, 1:])
        Image.fromarray(inverse, "RGBA").save(args.out / f"{name}_m.png")
        items.append((unit, colour, original, inverse))
        evidence.append({"sprite": name,
                         "originalTeamPixels": int((original[:, :, 0] >= 128).sum()),
                         "newTeamPixels": int((inverse[:, :, 0] >= 128).sum()),
                         "oldMarkingPixelsStillTinted": int(((original[:, :, 0] >= 128) &
                                                               (inverse[:, :, 0] >= 128)).sum()),
                         "maskGreenBlueAlphaUnchanged": True,
                         "sourceColourAndSilhouetteUnchanged": True})

    card_w, card_h, row_h = 400, 1190, 385
    sheet = Image.new("RGB", (card_w * len(items), card_h), (91, 91, 86))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for column, (unit, colour, native, inverse) in enumerate(items):
        x = column * card_w
        draw.text((x + 12, 10), unit.title(), fill="white", font=font)
        for row, (label, mask, team) in enumerate((
            ("Stock red", native, PALETTE["red"]),
            ("Inverse red", inverse, PALETTE["red"]),
            ("Inverse blue", inverse, PALETTE["blue"]),
        )):
            y = 35 + row * row_h
            draw.text((x + 10, y), label, fill=(244, 222, 157), font=font)
            image = simulate(colour, mask, team)
            image = image.resize((image.width * 2, image.height * 2), Image.Resampling.NEAREST)
            sheet.paste(image, (x + 100, y + 22), image)
    sheet.save(args.out / "inverse-colour-concept.png")
    (args.out / "evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
