"""Prompt SAM 2 for the silver shield face on Swordsman sprite 316."""

from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


SOURCE = Path("out/photoshop-handoff/swordsman/source")
OUT = Path("out/sam2-swordsman-turning-shields")
SCALE = 8
PROMPTS = {
    316: ([(85, 55), (76, 52), (86, 72), (97, 50)],
          [1, 0, 0, 0], (75, 40, 97, 71)),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    predictor = SAM2ImagePredictor(build_sam2(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt", device="cuda"))
    panels = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        for index, (points, labels, box) in PROMPTS.items():
            sprite = Image.open(SOURCE / f"body_swordsman-{index}.png").convert("RGBA")
            background = Image.new("RGBA", sprite.size, (55, 55, 55, 255))
            background.alpha_composite(sprite)
            rgb = background.convert("RGB")
            large = rgb.resize((rgb.width * SCALE, rgb.height * SCALE),
                               Image.Resampling.NEAREST)
            predictor.set_image(np.asarray(large).copy())
            masks, scores, _ = predictor.predict(
                point_coords=np.array([((x * SCALE) + SCALE // 2,
                                        (y * SCALE) + SCALE // 2) for x, y in points]),
                point_labels=np.array(labels),
                box=np.array([v * SCALE for v in box]),
                multimask_output=True)
            for variant, (mask, score) in enumerate(zip(masks, scores)):
                coverage = mask.reshape(rgb.height, SCALE, rgb.width,
                                        SCALE).mean(axis=(1, 3)) > 0.5
                Image.fromarray((coverage * 255).astype(np.uint8)).save(
                    OUT / f"body_swordsman-{index}-shield-{variant}.png")
                shown = np.asarray(rgb).copy()
                shown[coverage] = (0.35 * shown[coverage] +
                                   0.65 * np.array([0, 255, 255])).astype(np.uint8)
                panel = Image.new("RGB", (rgb.width * 5, rgb.height * 5 + 25),
                                  (55, 55, 55))
                panel.paste(Image.fromarray(shown).resize(
                    (rgb.width * 5, rgb.height * 5), Image.Resampling.NEAREST),
                    (0, 25))
                ImageDraw.Draw(panel).text((5, 5), f"{index} #{variant} {score:.2f}",
                                           fill=(255, 230, 150))
                panels.append(panel)
    cell_w = max(p.width for p in panels)
    cell_h = max(p.height for p in panels)
    sheet = Image.new("RGB", (cell_w * 3, cell_h), (55, 55, 55))
    for i, panel in enumerate(panels):
        sheet.paste(panel, ((i % 3) * cell_w, (i // 3) * cell_h))
    sheet.save(OUT / "shield-proposals.png")
    print(f"Saved {len(panels)} shield proposals to {OUT}")


if __name__ == "__main__":
    main()
