"""Trial SAM 2 video propagation for two cloth masks, with no game edits."""

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFilter
from sam2.build_sam import build_sam2_video_predictor


ROOT = Path("out/photoshop-handoff")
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--unit", choices=("knight", "swordsman"), default="knight")
    parser.add_argument("--sword-correction", action="store_true",
                        help="Add a second Swordsman chest anchor where the blade occludes it")
    args = parser.parse_args()
    if args.sword_correction and args.unit != "swordsman":
        parser.error("--sword-correction applies only to Swordsman")
    if args.unit == "knight":
        facing = 2
        output = Path("out/sam2-walk-trial")
        proposal_dir = Path("out/sam2-barding-trial")
        mask_names = ("rear-point-1-mask.png", "front-box-2-mask.png")
    else:
        facing = 3
        output = Path("out/sam2-swordsman-walk-trial-corrected" if args.sword_correction
                      else "out/sam2-swordsman-walk-trial")
        proposal_dir = Path("out/sam2-swordsman-trial")
        mask_names = ("chest-box-2-mask.png", "skirt-box-2-mask.png")
    video = output / "video"
    video.mkdir(parents=True, exist_ok=True)
    pivots = json.loads((ROOT / "pivots.json").read_text())
    names = [f"body_{args.unit}-{facing + 8 * i}" for i in range(16)]
    originals = []
    for i, name in enumerate(names):
        sprite = Image.open(ROOT / args.unit / "source" / f"{name}.png").convert("RGBA")
        originals.append(sprite)
        canvas = place(sprite, pivots[name], (65, 65, 65, 255))
        canvas.convert("RGB").resize((CANVAS * SCALE, CANVAS * SCALE),
                                      Image.Resampling.NEAREST).save(
            video / f"{i:05d}.jpg", quality=100, subsampling=0)
    predictor = build_sam2_video_predictor(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt",
        device="cuda", apply_postprocessing=False)
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        state = predictor.init_state(str(video), offload_video_to_cpu=True,
                                     offload_state_to_cpu=True)
        for obj_id, mask_name in enumerate(mask_names, 1):
            native = Image.open(proposal_dir / mask_name).convert("L")
            canvas = place(native, pivots[names[0]], 0)
            input_mask = np.asarray(canvas.resize((CANVAS * SCALE, CANVAS * SCALE),
                                                   Image.Resampling.NEAREST)) >= 128
            predictor.add_new_mask(state, frame_idx=0, obj_id=obj_id, mask=input_mask)
        if args.sword_correction:
            correction_dir = Path("out/sam2-sword-occlusion-trial")
            chest = Image.open(correction_dir / "chest-box-2-mask.png").convert("L")
            blade = Image.open(correction_dir / "sword-box-2-mask.png").convert("L")
            blade = blade.filter(ImageFilter.MaxFilter(3))
            clear_cloth = (np.asarray(chest) >= 128) & (np.asarray(blade) < 128)
            anchor = Image.fromarray((clear_cloth * 255).astype(np.uint8))
            anchor = place(anchor, pivots[names[6]], 0)
            anchor = anchor.resize((CANVAS * SCALE, CANVAS * SCALE),
                                   Image.Resampling.NEAREST)
            predictor.add_new_mask(state, frame_idx=6, obj_id=1,
                                   mask=np.asarray(anchor) >= 128)
        samples = []
        all_panels = []
        for i, obj_ids, logits in predictor.propagate_in_video(state):
            union = np.zeros((CANVAS, CANVAS), dtype=bool)
            for obj_id, logit in zip(obj_ids, logits):
                coverage = (logit > 0).cpu().numpy().squeeze()
                coverage = coverage.reshape(CANVAS, SCALE, CANVAS,
                                            SCALE).mean(axis=(1, 3)) > 0.5
                union |= coverage
            Image.fromarray((union * 255).astype(np.uint8)).save(output / f"{i:02d}-canvas-mask.png")
            sprite = originals[i]
            left, top = position(pivots[names[i]], *sprite.size)
            local = union[top:top + sprite.height, left:left + sprite.width]
            Image.fromarray((local * 255).astype(np.uint8)).save(output / f"{names[i]}-cloth.png")
            base = Image.new("RGBA", sprite.size, (65, 65, 65, 255))
            base.alpha_composite(sprite)
            shown = np.asarray(base.convert("RGB")).copy()
            shown[local] = (0.35 * shown[local] +
                            0.65 * np.array([0, 255, 255])).astype(np.uint8)
            panel = Image.fromarray(shown).resize(
                (sprite.width * 4, sprite.height * 4), Image.Resampling.NEAREST)
            all_panels.append((names[i], panel))
            if i in (0, 5, 10, 15):
                samples.append((names[i], panel))
        predictor.reset_state(state)
    width = max(image.width for _, image in samples)
    height = max(image.height for _, image in samples) + 25
    sheet = Image.new("RGB", (width * 4, height), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (name, image) in enumerate(samples):
        draw.text((i * width + 4, 4), name, fill=(255, 230, 150))
        sheet.paste(image, (i * width, 25))
    sheet.save(output / "walk-contact.png")
    all_sheet = Image.new("RGB", (width * 4, height * 4), (65, 65, 65))
    all_draw = ImageDraw.Draw(all_sheet)
    for i, (name, panel) in enumerate(all_panels):
        x, y = (i % 4) * width, (i // 4) * height
        all_draw.text((x + 4, y + 4), name, fill=(255, 230, 150))
        all_sheet.paste(panel, (x, y + 25))
    all_sheet.save(output / "walk-all-frames.png")
    print(f"Tracked {len(mask_names)} {args.unit} cloth masks across {len(names)} frames: {output}")


if __name__ == "__main__":
    main()
