"""Small, source-pixel spot corrections for the Swordsman sword-motion draft."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


# Coordinates are in each original sprite, not in the enlarged review sheets.
# Limit each polygon by source color and alpha so nearby leather or background
# pixels cannot enter the team channel.
SPOTS = {
    176: {
        "cloth": [
            ([(41, 92), (48, 91), (48, 104), (41, 104)], 85, 55),
        ],
        "shield": [
            ([(31, 76), (42, 77), (45, 86), (42, 93),
              (32, 92), (30, 84)], 45, 60),
        ],
    },
    247: {"cloth": [
        ([(13, 65), (16, 65), (16, 71), (13, 71)], 95, 45),
    ]},
    256: {"cloth": [
        ([(44, 40), (50, 40), (54, 43), (54, 57),
          (52, 59), (43, 59), (42, 53)], 75, 55),
    ]},
    274: {"cloth": [
        ([(22, 89), (26, 89), (26, 95), (22, 95)], 95, 45),
        ([(42, 89), (46, 89), (46, 94), (42, 94)], 95, 45),
    ]},
    318: {"cloth": [
        ([(38, 48), (44, 48), (44, 51),
          (40, 52), (38, 50)], 110, 45),
        ([(41, 50), (55, 49), (59, 53), (58, 65),
          (53, 69), (44, 70), (42, 64)], 90, 55),
        ([(49, 68), (60, 66), (62, 80), (54, 81),
          (49, 77)], 85, 55),
    ]},
    319: {
        "cloth": [
            ([(27, 39), (31, 38), (47, 39), (49, 43),
              (49, 48), (27, 48)], 100, 50),
            ([(27, 35), (30, 34), (34, 39), (31, 42), (27, 41)], 110, 45),
        ],
        "shield": [
            ([(8, 35), (16, 35), (18, 43), (18, 50),
              (15, 50), (8, 45), (7, 40)], 75, 55),
        ],
    },
}
SAM_SHIELD_VARIANTS = {316: 2}
SAM_SHIELDS = Path("out/sam2-swordsman-turning-shields")


def spot_masks(index: int, source: np.ndarray, rough: np.ndarray | None = None
               ) -> tuple[np.ndarray, np.ndarray]:
    """Return cloth and shield additions for one native-size sprite."""
    height, width = source.shape[:2]
    cloth = np.zeros((height, width), dtype=bool)
    shield = np.zeros_like(cloth)
    rgb = source[:, :, :3].astype(np.int16)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    visible = source[:, :, 3] >= 32
    for key, target in (("cloth", cloth), ("shield", shield)):
        for polygon, min_low, max_spread in SPOTS.get(index, {}).get(key, []):
            selected = Image.new("L", (width, height), 0)
            ImageDraw.Draw(selected).polygon(polygon, fill=255)
            chosen = ((np.asarray(selected) > 0) & visible &
                      (low >= min_low) & (spread <= max_spread))
            if index == 256 and rough is not None:
                chosen &= rough >= 64
            target |= chosen
    if index in SAM_SHIELD_VARIANTS:
        proposal = np.asarray(Image.open(
            SAM_SHIELDS / f"body_swordsman-{index}-shield-"
            f"{SAM_SHIELD_VARIANTS[index]}.png").convert("L")) >= 128
        if proposal.shape != shield.shape:
            raise ValueError(f"Shield proposal size differs for {index}")
        shield |= proposal & visible
    return cloth, shield
