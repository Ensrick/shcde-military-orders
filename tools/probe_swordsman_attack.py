"""Probe SAM 2 cloth masks at the start of a Swordsman sword-motion group."""

import argparse
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


SCALE = 8
FRONT_PROMPTS = {
    "chest": ([(27, 32), (27, 20), (42, 31), (28, 40)], [1, 0, 0, 0],
              (17, 23, 38, 38)),
    "skirt": ([(23, 55), (25, 40), (22, 75), (40, 55)], [1, 0, 0, 0],
              (14, 43, 40, 69)),
    "shield": ([(52, 31), (35, 30), (45, 45), (52, 18)], [1, 0, 0, 0],
               (42, 18, 64, 46)),
}
SIDE_PROMPTS = {
    "chest": ([(19, 34), (15, 28), (21, 18), (34, 36), (25, 45)],
              [1, 1, 0, 0, 0], (10, 20, 31, 44)),
    "skirt": ([(17, 57), (27, 67), (20, 77), (10, 42), (40, 62)],
              [1, 1, 0, 0, 0], (9, 46, 41, 76)),
}
PROMPTS_BY_START = {
    128: SIDE_PROMPTS,
    152: FRONT_PROMPTS,
    176: {
        "chest": ([(33, 66), (32, 56), (37, 58), (33, 74)], [1, 0, 0, 0],
                  (25, 59, 43, 76)),
        "skirt": ([(25, 87), (33, 97), (41, 83), (26, 106)], [1, 1, 0, 0],
                  (18, 76, 44, 104)),
        "shield": ([(47, 82), (37, 82), (56, 81)], [1, 0, 0],
                   (39, 68, 59, 97)),
    },
    200: {
        "chest": ([(53, 60), (52, 49), (65, 66), (49, 74)], [1, 0, 0, 0],
                  (45, 52, 65, 74)),
        "skirt": ([(52, 85), (58, 94), (53, 102), (39, 78)], [1, 1, 0, 0],
                  (44, 74, 68, 102)),
        "shield": ([(26, 69), (35, 77), (51, 74), (12, 69)], [1, 1, 0, 0],
                   (15, 52, 50, 96)),
    },
    224: {
        "chest": ([(39, 34), (42, 19), (53, 34), (36, 47)], [1, 0, 0, 0],
                  (27, 23, 54, 47)),
        "skirt": ([(38, 60), (51, 69), (38, 80), (23, 63)], [1, 1, 0, 0],
                  (26, 48, 60, 80)),
    },
    248: {
        "skirt": ([(22, 64), (30, 73), (20, 48), (38, 86)], [1, 1, 0, 0],
                  (10, 49, 43, 83)),
    },
    272: {
        "chest": ([(73, 43), (75, 49), (65, 40), (85, 40), (78, 56)],
                  [1, 1, 0, 0, 0], (66, 35, 83, 56)),
        "skirt": ([(75, 68), (83, 75), (75, 57), (85, 85)], [1, 1, 0, 0],
                  (64, 56, 95, 86)),
    },
    296: {
        "chest": ([(53, 45), (62, 50), (69, 51), (55, 34), (60, 58)],
                  [1, 1, 0, 0, 0], (39, 35, 74, 60)),
        "skirt": ([(51, 68), (64, 78), (40, 70), (60, 88)], [1, 1, 0, 0],
                  (42, 58, 78, 89)),
        "shield": ([(35, 45), (38, 56), (51, 50), (25, 30)], [1, 1, 0, 0],
                   (26, 30, 49, 68)),
    },
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, choices=tuple(PROMPTS_BY_START), default=152)
    args = parser.parse_args()
    out = Path("out/sam2-swordsman-attack-trial") if args.start == 152 else Path(
        f"out/sam2-swordsman-attack-{args.start}-trial")
    prompts = PROMPTS_BY_START[args.start]
    out.mkdir(parents=True, exist_ok=True)
    sprite = Image.open(
        f"out/photoshop-handoff/swordsman/source/body_swordsman-{args.start}.png"
    ).convert("RGBA")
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
        for region, (points, labels, box) in prompts.items():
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
                    out / f"{region}-{variant}-mask.png")
                shown = np.asarray(rgb).copy()
                shown[coverage] = (0.35 * shown[coverage] +
                                   0.65 * np.array([0, 255, 255])).astype(np.uint8)
                panel = Image.fromarray(shown).resize(
                    (rgb.width * 5, rgb.height * 5), Image.Resampling.NEAREST)
                panels.append((f"{region} #{variant} score={score:.2f}", panel))
    cell_w, cell_h = panels[0][1].width, panels[0][1].height + 28
    sheet = Image.new("RGB", (cell_w * 3, cell_h * len(prompts)), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (label, panel) in enumerate(panels):
        x, y = (i % 3) * cell_w, (i // 3) * cell_h
        draw.text((x + 5, y + 5), label, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 28))
    sheet.save(out / "anchor-candidates.png")
    print(f"Saved {len(panels)} proposals: {out}")


if __name__ == "__main__":
    main()
