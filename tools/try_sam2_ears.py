"""Probe whether SAM 2 can isolate the Knight's short horse ear at sprite scale.

Run from the repository root with the optional SAM 2 environment installed.
This writes only ignored review images and does not alter any game mask.
"""

import argparse
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


ROOT = Path("out/photoshop-handoff/knight/source/body_knight-2.png")
def to_model_point(x: int, y: int, image_box: tuple, scale: int) -> tuple[int, int]:
    return ((x - image_box[0]) * scale + scale // 2,
            (y - image_box[1]) * scale + scale // 2)


def to_model_box(left: int, top: int, right: int, bottom: int,
                 image_box: tuple, scale: int) -> np.ndarray:
    return np.array([(left - image_box[0]) * scale, (top - image_box[1]) * scale,
                     (right - image_box[0]) * scale, (bottom - image_box[1]) * scale])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-context", action="store_true")
    args = parser.parse_args()
    if args.full_context:
        image_box, scale = (0, 0, 138, 177), 6
        output = Path("out/sam2-ear-trial-full")
    else:
        image_box, scale = (101, 55, 138, 95), 8
        output = Path("out/sam2-ear-trial")
    output.mkdir(parents=True, exist_ok=True)
    source = Image.open(ROOT).convert("RGBA").crop(image_box)
    background = Image.new("RGBA", source.size, (65, 65, 65, 255))
    background.alpha_composite(source)
    native = background.convert("RGB")
    enlarged = native.resize((native.width * scale, native.height * scale),
                             Image.Resampling.NEAREST)
    config = "configs/sam2.1/sam2.1_hiera_t.yaml"
    checkpoint = "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt"
    predictor = SAM2ImagePredictor(build_sam2(config, checkpoint, device="cuda"))
    scenarios = [
        ("point", [(111, 64)], [1], None),
        ("point-eye-negative", [(111, 64), (115, 69), (119, 77)], [1, 0, 0], None),
        ("box-point-negative", [(111, 64), (115, 69), (119, 77)],
         [1, 0, 0], (108, 61, 122, 68)),
    ]
    columns = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        predictor.set_image(np.asarray(enlarged).copy())
        for name, points, labels, box in scenarios:
            masks, scores, _ = predictor.predict(
                point_coords=np.array([to_model_point(*p, image_box, scale)
                                       for p in points]),
                point_labels=np.array(labels),
                box=to_model_box(*box, image_box, scale) if box else None,
                multimask_output=True,
            )
            for variant, (mask, score) in enumerate(zip(masks, scores)):
                coverage = mask.reshape(native.height, scale, native.width,
                                        scale).mean(axis=(1, 3)) > 0.5
                view = np.asarray(native).copy()
                view[coverage] = (0.35 * view[coverage] +
                                  0.65 * np.array([0, 255, 255])).astype(np.uint8)
                shown = Image.fromarray(view)
                if args.full_context:
                    shown = shown.crop((101, 55, 138, 95))
                panel = shown.resize((shown.width * 12,
                                      shown.height * 12),
                                                     Image.Resampling.NEAREST)
                columns.append((f"{name} #{variant} score={score:.2f}", panel))
                Image.fromarray((coverage * 255).astype(np.uint8)).save(
                    output / f"{name}-{variant}-mask.png")
    sheet = Image.new("RGB", (columns[0][1].width * 3,
                              (columns[0][1].height + 30) * 3), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (label, panel) in enumerate(columns):
        x = (i % 3) * panel.width
        y = (i // 3) * (panel.height + 30)
        draw.text((x + 5, y + 5), label, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 30))
    sheet.save(output / "ear-candidates.png")
    if args.full_context:
        native = native.crop((101, 55, 138, 95))
    native.resize((native.width * 12, native.height * 12),
                  Image.Resampling.NEAREST).save(output / "source-head.png")
    print(f"Saved {len(columns)} candidate masks to {output}")


if __name__ == "__main__":
    main()
