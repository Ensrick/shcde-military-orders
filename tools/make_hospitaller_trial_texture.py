"""Create reversible Hospitaller UV trials without modifying purchased source art."""

from pathlib import Path

import numpy as np
import cv2
from PIL import Image


ROOT = Path(__file__).resolve().parent.parent
TEXTURES = ROOT / "out/source/crusader-knights/textures"
OUT_DIR = ROOT / "out/hospitaller-trial"
SOURCE = TEXTURES / "Sword_and_Shield_Base_color.png"
OUT = OUT_DIR / "Sword_and_Shield_Hospitaller_trial.png"


def paste_cross(image, center, size, scale):
    emblem_path = Path.home() / "Downloads/Cross_of_the_Knights_Hospitaller.svg.webp"
    emblem = Image.open(emblem_path).convert("L")
    emblem = emblem.crop((25, 25, emblem.width - 25, emblem.height - 25))
    emblem_size = round(size * scale)
    emblem = emblem.resize((emblem_size, emblem_size), Image.Resampling.LANCZOS)
    cross_color = Image.new("RGB", emblem.size, (226, 223, 209))
    image.paste(cross_color, (round(center[0] * scale - emblem_size / 2),
                              round(center[1] * scale - emblem_size / 2)), emblem)

source = Image.open(SOURCE).convert("RGB")
scale = source.width / 1600.0
pixels = np.asarray(source, dtype=np.float32)
gray = pixels.mean(axis=2)
low = pixels.min(axis=2)
high = pixels.max(axis=2)
white = (low > 95) & ((high - low) < 45)
red = (pixels[:, :, 0] > pixels[:, :, 1] * 1.35) & (pixels[:, :, 0] > 48)
composite = pixels.copy()
tone = np.clip(22 + (gray - 160) * 0.035, 16, 34)
composite[white | red] = np.repeat(tone[:, :, None], 3, axis=2)[white | red]
result = Image.fromarray(np.uint8(np.clip(composite, 0, 255)))

paste_cross(result, (900, 856), 280, scale)

OUT.parent.mkdir(parents=True, exist_ok=True)
result.save(OUT)
print(OUT)

body_source = Image.open(TEXTURES / "Templar_Base_color.png").convert("RGB")
body_pixels = np.asarray(body_source, dtype=np.float32)
body_scale = body_source.width / 1600.0
body_gray = body_pixels.mean(axis=2)
low_channel = body_pixels.min(axis=2)
high_channel = body_pixels.max(axis=2)
by, bx = np.ogrid[:body_source.height, :body_source.width]
cloth_region = ((bx > 450 * body_scale) & (bx < 1340 * body_scale) &
                (by > 655 * body_scale) & (by < 1580 * body_scale))
cloth = cloth_region & (low_channel > 100) & ((high_channel - low_channel) < 38)
body_result = body_pixels.copy()
cloth_tone = np.clip(15 + (body_gray - 170) * 0.08, 13, 33)
body_result[cloth] = np.repeat(cloth_tone[:, :, None], 3, axis=2)[cloth]
old_cross_region = ((bx > 975 * body_scale) & (bx < 1240 * body_scale) &
                    (by > 1100 * body_scale) & (by < 1300 * body_scale))
old_cross = (body_pixels[:, :, 0] > body_pixels[:, :, 1] * 1.3) & old_cross_region
old_cross_mask = cv2.dilate(
    old_cross.astype(np.uint8),
    cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)),
)
body_clean = cv2.inpaint(np.uint8(np.clip(body_result, 0, 255)),
                         old_cross_mask, 5, cv2.INPAINT_TELEA)
body_image = Image.fromarray(body_clean)
body_out = OUT_DIR / "Templar_Hospitaller_trial.png"
body_image.save(body_out)
print(body_out)
