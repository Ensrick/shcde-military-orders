"""Prompt SAM 2 for the Swordsman's shield face in a walking anchor pose."""

from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


SOURCE = Path("out/photoshop-handoff/swordsman/source/body_swordsman-59.png")
OUT = Path("out/sam2-shield-trial")
SCALE = 8


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sprite = Image.open(SOURCE).convert("RGBA")
    base = Image.new("RGBA", sprite.size, (65, 65, 65, 255))
    base.alpha_composite(sprite)
    rgb = base.convert("RGB")
    enlarged = rgb.resize((rgb.width * SCALE, rgb.height * SCALE),
                           Image.Resampling.NEAREST)
    predictor = SAM2ImagePredictor(build_sam2(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt", device="cuda"))
    scenarios = [
        ("face-point", [(43, 55), (31, 46), (36, 69)], [1, 0, 0], None),
        ("face-box", [(43, 55), (31, 46), (46, 26), (36, 69)], [1, 0, 0, 0],
         (34, 29, 50, 67)),
        ("face-two-points", [(43, 55), (45, 40), (31, 46), (46, 26)],
         [1, 1, 0, 0], (34, 29, 50, 67)),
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
                coverage = mask.reshape(rgb.height, SCALE, rgb.width,
                                        SCALE).mean(axis=(1, 3)) > 0.5
                Image.fromarray((coverage * 255).astype(np.uint8)).save(
                    OUT / f"{name}-{variant}-mask.png")
                shown = np.asarray(rgb).copy()
                shown[coverage] = (0.35 * shown[coverage] +
                                   0.65 * np.array([145, 50, 185])).astype(np.uint8)
                panel = Image.fromarray(shown).crop((25, 20, 50, 76)).resize(
                    (25 * 10, 56 * 10), Image.Resampling.NEAREST)
                panels.append((f"{name} #{variant} score={score:.2f}", panel))
    cell_w, cell_h = panels[0][1].width, panels[0][1].height + 25
    sheet = Image.new("RGB", (cell_w * 3, cell_h * len(scenarios)), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (label, panel) in enumerate(panels):
        x, y = (i % 3) * cell_w, (i // 3) * cell_h
        draw.text((x + 4, y + 4), label, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 25))
    sheet.save(OUT / "shield-candidates.png")
    print(f"Saved {len(panels)} shield candidates: {OUT}")


if __name__ == "__main__":
    main()
