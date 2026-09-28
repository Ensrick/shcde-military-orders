"""Track Swordsman cloth and shield through sprites 152–175 with SAM 2."""

import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sam2.build_sam import build_sam2_video_predictor


ROOT = Path("out/photoshop-handoff")
PROPOSALS = Path("out/sam2-swordsman-attack-trial")
OUT = Path("out/sam2-swordsman-attack-track")
NAMES = [f"body_swordsman-{index}" for index in range(152, 176)]
REGIONS = ("chest", "skirt", "shield")
CANVAS = 320
ANCHOR = (160, 245)
SCALE = 3


def position(pivot: dict, width: int, height: int) -> tuple[int, int]:
    return (round(ANCHOR[0] - pivot["x"] * width),
            round(ANCHOR[1] - (1 - pivot["y"]) * height))


def place(image: Image.Image, pivot: dict, background: tuple) -> Image.Image:
    canvas = Image.new(image.mode, (CANVAS, CANVAS), background)
    canvas.paste(image, position(pivot, *image.size),
                 image if image.mode == "RGBA" else None)
    return canvas


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    video = OUT / "video"
    video.mkdir(exist_ok=True)
    pivots = json.loads((ROOT / "pivots.json").read_text())
    sprites = []
    for i, name in enumerate(NAMES):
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
        for object_id, region in enumerate(REGIONS, 1):
            native = Image.open(PROPOSALS / f"{region}-2-mask.png").convert("L")
            canvas = place(native, pivots[NAMES[0]], 0)
            input_mask = np.asarray(canvas.resize(
                (CANVAS * SCALE, CANVAS * SCALE), Image.Resampling.NEAREST)) >= 128
            predictor.add_new_mask(state, frame_idx=0, obj_id=object_id,
                                   mask=input_mask)
        for i, object_ids, logits in predictor.propagate_in_video(state):
            sprite = sprites[i]
            left, top = position(pivots[NAMES[i]], *sprite.size)
            for object_id, logit in zip(object_ids, logits):
                coverage = (logit > 0).cpu().numpy().squeeze()
                coverage = coverage.reshape(CANVAS, SCALE, CANVAS,
                                            SCALE).mean(axis=(1, 3)) > 0.5
                local = coverage[top:top + sprite.height,
                                 left:left + sprite.width]
                if local.shape != (sprite.height, sprite.width):
                    raise ValueError(f"Canvas clipped {NAMES[i]}")
                region = REGIONS[int(object_id) - 1]
                Image.fromarray((local * 255).astype(np.uint8)).save(
                    OUT / f"{NAMES[i]}-{region}.png")
        predictor.reset_state(state)
    print(f"Tracked {len(REGIONS)} regions across {len(NAMES)} frames: {OUT}")


if __name__ == "__main__":
    main()
