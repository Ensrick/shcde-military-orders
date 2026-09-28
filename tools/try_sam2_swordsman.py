"""Probe SAM 2's ability to segment Swordsman tunic cloth from armor."""

from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


SOURCE = Path("out/photoshop-handoff/swordsman/source/body_swordsman-3.png")
OUT = Path("out/sam2-swordsman-trial")
SCALE = 8


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    source = Image.open(SOURCE).convert("RGBA")
    background = Image.new("RGBA", source.size, (65, 65, 65, 255))
    background.alpha_composite(source)
    native = background.convert("RGB")
    enlarged = native.resize((native.width * SCALE, native.height * SCALE),
                             Image.Resampling.NEAREST)
    predictor = SAM2ImagePredictor(build_sam2(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt", device="cuda"))
    scenarios = [
        ("chest-point", [(23, 37)], [1], None),
        ("chest-box", [(23, 37), (28, 25), (36, 38)], [1, 0, 0],
         (12, 29, 36, 49)),
        ("skirt-point", [(22, 65)], [1], None),
        ("skirt-box", [(22, 65), (16, 81), (40, 65)], [1, 0, 0],
         (8, 48, 38, 81)),
    ]
    panels = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        predictor.set_image(np.asarray(enlarged).copy())
        for name, points, labels, box in scenarios:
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
                panel = Image.fromarray(view).resize((native.width * 5,
                                                      native.height * 5),
                                                     Image.Resampling.NEAREST)
                panels.append((f"{name} #{variant} score={score:.2f}", panel))
                Image.fromarray((coverage * 255).astype(np.uint8)).save(
                    OUT / f"{name}-{variant}-mask.png")
    cell_w, cell_h = panels[0][1].width, panels[0][1].height + 30
    sheet = Image.new("RGB", (cell_w * 3, cell_h * len(scenarios)), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (label, panel) in enumerate(panels):
        x, y = (i % 3) * cell_w, (i // 3) * cell_h
        draw.text((x + 3, y + 4), label, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 30))
    sheet.save(OUT / "swordsman-candidates.png")
    print(f"Saved {len(panels)} candidate masks to {OUT}")


if __name__ == "__main__":
    main()
