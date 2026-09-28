"""Track Swordsman cloth through one 24-sprite sword-motion group with SAM 2."""

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sam2.build_sam import build_sam2_video_predictor


ROOT = Path("out/photoshop-handoff")
CANVAS = 320
ANCHOR = (160, 245)
SCALE = 3
REGION_VARIANTS = {
    128: {"chest": 1, "skirt": 2},
    152: {"chest": 2, "skirt": 2, "shield": 2},
    176: {"chest": 2, "skirt": 2, "shield": 0},
    200: {"chest": 2, "skirt": 2, "shield": 2},
    224: {"chest": 1, "skirt": 2},
    248: {"skirt": 2},
    272: {"chest": 2, "skirt": 2},
    296: {"chest": 2, "skirt": 2, "shield": 2},
}


def position(pivot: dict, width: int, height: int) -> tuple[int, int]:
    return (round(ANCHOR[0] - pivot["x"] * width),
            round(ANCHOR[1] - (1 - pivot["y"]) * height))


def place(image: Image.Image, pivot: dict, background: tuple) -> Image.Image:
    canvas = Image.new(image.mode, (CANVAS, CANVAS), background)
    canvas.paste(image, position(pivot, *image.size),
                 image if image.mode == "RGBA" else None)
    return canvas


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, choices=tuple(REGION_VARIANTS), default=152)
    args = parser.parse_args()
    start = args.start
    names = [f"body_swordsman-{index}" for index in range(start, start + 24)]
    regions = tuple(REGION_VARIANTS[start])
    proposals = (Path("out/sam2-swordsman-attack-trial") if start == 152 else
                 Path(f"out/sam2-swordsman-attack-{start}-trial"))
    out = (Path("out/sam2-swordsman-attack-track") if start == 152 else
           Path(f"out/sam2-swordsman-attack-{start}-track"))
    out.mkdir(parents=True, exist_ok=True)
    video = out / "video"
    video.mkdir(exist_ok=True)
    pivots = json.loads((ROOT / "pivots.json").read_text())
    sprites = []
    for i, name in enumerate(names):
        sprite = Image.open(ROOT / "swordsman" / "source" / f"{name}.png").convert("RGBA")
        sprites.append(sprite)
        frame = place(sprite, pivots[name], (65, 65, 65, 255))
        frame.convert("RGB").resize((CANVAS * SCALE, CANVAS * SCALE),
                                     Image.Resampling.NEAREST).save(
            video / f"{i:05d}.jpg", quality=100, subsampling=0)
    predictor = build_sam2_video_predictor(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt",
        device="cuda", apply_postprocessing=False)
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        state = predictor.init_state(str(video), offload_video_to_cpu=True,
                                     offload_state_to_cpu=True)
        for object_id, region in enumerate(regions, 1):
            variant = REGION_VARIANTS[start][region]
            native = np.asarray(Image.open(
                proposals / f"{region}-{variant}-mask.png").convert("L")) >= 128
            if start == 128 and region == "skirt":
                extra = np.asarray(Image.open(
                    proposals / "skirt-0-mask.png").convert("L")) >= 128
                yy, xx = np.indices(native.shape)
                native |= extra & (xx < 18) & (yy >= 48)
            if start == 176 and region == "shield":
                yy, xx = np.indices(native.shape)
                native &= (xx >= 39) & (xx <= 57) & (yy >= 68) & (yy <= 97)
            canvas = place(Image.fromarray((native * 255).astype(np.uint8)),
                           pivots[names[0]], 0)
            input_mask = np.asarray(canvas.resize(
                (CANVAS * SCALE, CANVAS * SCALE), Image.Resampling.NEAREST)) >= 128
            predictor.add_new_mask(state, frame_idx=0, obj_id=object_id,
                                   mask=input_mask)
        for i, object_ids, logits in predictor.propagate_in_video(state):
            sprite = sprites[i]
            left, top = position(pivots[names[i]], *sprite.size)
            for object_id, logit in zip(object_ids, logits):
                coverage = (logit > 0).cpu().numpy().squeeze()
                coverage = coverage.reshape(CANVAS, SCALE, CANVAS,
                                            SCALE).mean(axis=(1, 3)) > 0.5
                local = coverage[top:top + sprite.height,
                                 left:left + sprite.width]
                if local.shape != (sprite.height, sprite.width):
                    raise ValueError(f"Canvas clipped {names[i]}")
                region = regions[int(object_id) - 1]
                Image.fromarray((local * 255).astype(np.uint8)).save(
                    out / f"{names[i]}-{region}.png")
        predictor.reset_state(state)
    print(f"Tracked {len(regions)} regions across {len(names)} frames: {out}")


if __name__ == "__main__":
    main()
