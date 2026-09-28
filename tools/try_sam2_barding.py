"""Probe SAM 2 proposals for the rear and front Knight horse barding."""

from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


SOURCE = Path("out/photoshop-handoff/knight/source/body_knight-2.png")
OUT = Path("out/sam2-barding-trial")
SCALE = 6


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    original = Image.open(SOURCE).convert("RGBA")
    neutral = Image.new("RGBA", original.size, (65, 65, 65, 255))
    neutral.alpha_composite(original)
    native = neutral.convert("RGB")
    enlarged = native.resize((native.width * SCALE, native.height * SCALE),
                             Image.Resampling.NEAREST)
    predictor = SAM2ImagePredictor(build_sam2(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt", device="cuda"))
    scenarios = [
        ("rear-point", [(28, 65)], [1], None, (5, 35, 57, 130)),
        ("rear-box", [(28, 65), (56, 75), (65, 115)], [1, 0, 0],
         (8, 38, 52, 125), (5, 35, 57, 130)),
        ("rear-cross", [(28, 88)], [1], None, (5, 35, 57, 130)),
        ("front-point", [(77, 113)], [1], None, (52, 87, 107, 143)),
        ("front-box", [(77, 113), (93, 91), (110, 135)], [1, 0, 0],
         (57, 91, 102, 137), (52, 87, 107, 143)),
        ("front-cross", [(72, 112)], [1], None, (52, 87, 107, 143)),
    ]
    panels = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        predictor.set_image(np.asarray(enlarged).copy())
        for name, points, labels, box, crop in scenarios:
            masks, scores, _ = predictor.predict(
                point_coords=np.array([((x * SCALE) + SCALE // 2,
                                        (y * SCALE) + SCALE // 2) for x, y in points]),
                point_labels=np.array(labels),
                box=np.array([v * SCALE for v in box]) if box else None,
                multimask_output=True,
            )
            for variant, (mask, score) in enumerate(zip(masks, scores)):
                coverage = mask.reshape(native.height, SCALE, native.width,
                                        SCALE).mean(axis=(1, 3)) > 0.5
                view = np.asarray(native).copy()
                view[coverage] = (0.35 * view[coverage] +
                                  0.65 * np.array([0, 255, 255])).astype(np.uint8)
                image = Image.fromarray(view).crop(crop)
                image = image.resize((image.width * 5, image.height * 5),
                                     Image.Resampling.NEAREST)
                panels.append((f"{name} #{variant} score={score:.2f}", image))
                Image.fromarray((coverage * 255).astype(np.uint8)).save(
                    OUT / f"{name}-{variant}-mask.png")
    cell_w = max(p.width for _, p in panels)
    cell_h = max(p.height for _, p in panels) + 30
    sheet = Image.new("RGB", (cell_w * 3, cell_h * len(scenarios)), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (label, panel) in enumerate(panels):
        x, y = (i % 3) * cell_w, (i // 3) * cell_h
        draw.text((x + 5, y + 5), label, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 30))
    sheet.save(OUT / "barding-candidates.png")
    print(f"Saved {len(panels)} candidate masks to {OUT}")


if __name__ == "__main__":
    main()
