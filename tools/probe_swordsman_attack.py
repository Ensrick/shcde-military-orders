"""Probe SAM 2 masks for the first front-facing Swordsman sword action."""

from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


SOURCE = Path("out/photoshop-handoff/swordsman/source/body_swordsman-152.png")
OUT = Path("out/sam2-swordsman-attack-trial")
SCALE = 8
PROMPTS = {
    "chest": ([(27, 32), (27, 20), (42, 31), (28, 40)], [1, 0, 0, 0],
              (17, 23, 38, 38)),
    "skirt": ([(23, 55), (25, 40), (22, 75), (40, 55)], [1, 0, 0, 0],
              (14, 43, 40, 69)),
    "shield": ([(52, 31), (35, 30), (45, 45), (52, 18)], [1, 0, 0, 0],
               (42, 18, 64, 46)),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sprite = Image.open(SOURCE).convert("RGBA")
    background = Image.new("RGBA", sprite.size, (65, 65, 65, 255))
    background.alpha_composite(sprite)
    rgb = background.convert("RGB")
    enlarged = rgb.resize((rgb.width * SCALE, rgb.height * SCALE),
                           Image.Resampling.NEAREST)
    predictor = SAM2ImagePredictor(build_sam2(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt", device="cuda"))
    panels = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        predictor.set_image(np.asarray(enlarged).copy())
        for region, (points, labels, box) in PROMPTS.items():
            masks, scores, _ = predictor.predict(
                point_coords=np.array([((x * SCALE) + SCALE // 2,
                                        (y * SCALE) + SCALE // 2) for x, y in points]),
                point_labels=np.array(labels),
                box=np.array([v * SCALE for v in box]),
                multimask_output=True,
            )
            for variant, (mask, score) in enumerate(zip(masks, scores)):
                coverage = mask.reshape(rgb.height, SCALE, rgb.width,
                                        SCALE).mean(axis=(1, 3)) > 0.5
                Image.fromarray((coverage * 255).astype(np.uint8)).save(
                    OUT / f"{region}-{variant}-mask.png")
                shown = np.asarray(rgb).copy()
                shown[coverage] = (0.35 * shown[coverage] +
                                   0.65 * np.array([0, 255, 255])).astype(np.uint8)
                panel = Image.fromarray(shown).resize(
                    (rgb.width * 5, rgb.height * 5), Image.Resampling.NEAREST)
                panels.append((f"{region} #{variant} score={score:.2f}", panel))
    cell_w, cell_h = panels[0][1].width, panels[0][1].height + 28
    sheet = Image.new("RGB", (cell_w * 3, cell_h * len(PROMPTS)), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (label, panel) in enumerate(panels):
        x, y = (i % 3) * cell_w, (i // 3) * cell_h
        draw.text((x + 5, y + 5), label, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 28))
    sheet.save(OUT / "anchor-candidates.png")
    print(f"Saved {len(panels)} proposals: {OUT}")


if __name__ == "__main__":
    main()
