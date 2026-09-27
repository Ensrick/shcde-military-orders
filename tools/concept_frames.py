"""Two hand-bounded concept frames; these are not a full animation atlas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from prototype_masks import PALETTE, simulate


POLYGONS = {
    ("swordsman", 3): [
        [(10, 29), (27, 28), (31, 36), (27, 43), (12, 43), (9, 38)],  # chest
        [(11, 47), (31, 46), (36, 70), (32, 79), (11, 76), (8, 69)],  # tabard skirt
    ],
    ("knight", 2): [
        [(50, 29), (70, 30), (72, 43), (53, 46)],  # rider chest
        [(48, 47), (75, 46), (84, 62), (69, 70), (49, 66)],  # rider skirt
        [(13, 72), (44, 71), (51, 83), (48, 114), (39, 124), (13, 123), (4, 102)],  # rear drape
        [(64, 85), (96, 87), (99, 109), (93, 128), (61, 133), (56, 118)],  # front drape
    ],
}


def mask_for_frame(colour: np.ndarray, original: np.ndarray, unit: str, facing: int) -> np.ndarray:
    shapes = Image.new("L", (colour.shape[1], colour.shape[0]), 0)
    draw = ImageDraw.Draw(shapes)
    for polygon in POLYGONS[unit, facing]:
        draw.polygon(polygon, fill=255)
    roi = np.asarray(shapes) > 0
    rgb = colour[:, :, :3].astype(np.int16)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    # Only neutral fabric within these two known poses. Native team pixels are the
    # original crosses/trim and become white. All other mask channels are identical.
    selected = roi & (low >= 69) & (spread <= 53) & (colour[:, :, 3] >= 64)
    result = original.copy()
    result[:, :, 0] = np.where(selected & (original[:, :, 0] < 80), 255, 0).astype(np.uint8)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("out/concept"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    items = []
    evidence = []
    for (unit, facing) in POLYGONS:
        name = f"body_{unit}-{facing}"
        colour = np.asarray(Image.open(args.native / f"{name}.png").convert("RGBA"))
        original = np.asarray(Image.open(args.native / f"{name}_m.png").convert("RGBA"))
        inverse = mask_for_frame(colour, original, unit, facing)
        assert np.array_equal(inverse[:, :, 1:], original[:, :, 1:])
        assert not np.any(inverse[:, :, 0][original[:, :, 0] >= 80])
        Image.fromarray(inverse, "RGBA").save(args.out / f"{name}_m.png")
        items.append((unit, colour, original, inverse))
        evidence.append({"sprite": name,
                         "originalTeamPixels": int((original[:, :, 0] >= 128).sum()),
                         "newTeamPixels": int((inverse[:, :, 0] >= 128).sum()),
                         "oldCrossPixelsStillTinted": 0,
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
