"""Track a prompted Swordsman shield face through one walking direction."""

import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from sam2.build_sam import build_sam2_video_predictor

from try_sam2_walk_tracking import CANVAS, SCALE, ROOT, place, position


VIDEO = Path("out/sam2-swordsman-walk-trial-corrected/video")
OUT = Path("out/sam2-shield-walk-trial")
NAMES = [f"body_swordsman-{3 + 8 * i}" for i in range(16)]
ANCHOR_INDEX = 7
# The tracker stops below the narrow raised tip of the shield in these poses.
# Coordinates are in each source sprite, and exclude the adjacent sword/armor.
SHIELD_TIP_ROWS = {
    "body_swordsman-35": {26: (49,), 27: (49,), 28: (49, 50),
                           29: (49, 50), 30: (50,), 31: (50,), 32: (50,),
                           33: (50,), 34: (49, 50), 35: (49, 50), 36: (49,)},
    "body_swordsman-43": {31: (45,), 32: (45,), 33: (45,), 34: (45,),
                           35: (44, 45), 36: (45,), 37: (44, 45),
                           38: (44, 45), 39: (44, 45)},
    "body_swordsman-51": {28: (44,), 29: (44,), 30: (44,), 31: (44,),
                           32: (44,), 33: (44,), 34: (43, 44), 35: (43, 44)},
    "body_swordsman-59": {24: (46, 47), 25: (46, 47),
                           26: (46, 47), 27: (46, 47), 28: (45, 46, 47, 48),
                           29: (45, 46, 47, 48)},
}


def include_shield_tip(name: str, face: np.ndarray, sprite: Image.Image) -> None:
    alpha = np.asarray(sprite)[:, :, 3]
    for y, xs in SHIELD_TIP_ROWS.get(name, {}).items():
        for x in xs:
            if not (0 <= y < face.shape[0] and 0 <= x < face.shape[1]) or not alpha[y, x]:
                raise ValueError(f"Shield tip point is outside {name}: {(x, y)}")
            face[y, x] = True


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pivots = json.loads((ROOT / "pivots.json").read_text())
    seed = Image.open("out/sam2-shield-trial/face-box-2-mask.png").convert("L")
    seed = place(seed, pivots[NAMES[ANCHOR_INDEX]], 0)
    seed = seed.resize((CANVAS * SCALE, CANVAS * SCALE), Image.Resampling.NEAREST)
    predictor = build_sam2_video_predictor(
        "configs/sam2.1/sam2.1_hiera_t.yaml",
        "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt",
        device="cuda", apply_postprocessing=False)
    tracked = {}
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        state = predictor.init_state(str(VIDEO), offload_video_to_cpu=True,
                                     offload_state_to_cpu=True)
        predictor.add_new_mask(state, frame_idx=ANCHOR_INDEX, obj_id=1,
                               mask=np.asarray(seed) >= 128)
        for reverse in (False, True):
            for frame_index, _, logits in predictor.propagate_in_video(
                    state, start_frame_idx=ANCHOR_INDEX, reverse=reverse):
                mask = (logits[0] > 0).cpu().numpy().squeeze()
                tracked[frame_index] = mask.reshape(CANVAS, SCALE, CANVAS,
                                                     SCALE).mean(axis=(1, 3)) > 0.5
        predictor.reset_state(state)
    if set(tracked) != set(range(16)):
        raise RuntimeError(f"Incomplete shield track: {sorted(tracked)}")
    cells = []
    for i, name in enumerate(NAMES):
        sprite = Image.open(ROOT / "swordsman" / "source" / f"{name}.png").convert("RGBA")
        left, top = position(pivots[name], *sprite.size)
        face = tracked[i][top:top + sprite.height, left:left + sprite.width]
        include_shield_tip(name, face, sprite)
        Image.fromarray((face * 255).astype(np.uint8)).save(OUT / f"{name}-face.png")
        base = Image.new("RGBA", sprite.size, (65, 65, 65, 255))
        base.alpha_composite(sprite)
        shown = np.asarray(base.convert("RGB")).copy()
        shown[face] = (0.35 * shown[face] +
                       0.65 * np.array([145, 50, 185])).astype(np.uint8)
        cells.append((name, Image.fromarray(shown).resize(
            (sprite.width * 4, sprite.height * 4), Image.Resampling.NEAREST)))
        print(name, int(face.sum()))
    width = max(panel.width for _, panel in cells)
    height = max(panel.height for _, panel in cells) + 25
    sheet = Image.new("RGB", (width * 4, height * 4), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (name, panel) in enumerate(cells):
        x, y = (i % 4) * width, (i // 4) * height
        draw.text((x + 4, y + 4), name, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 25))
    sheet.save(OUT / "shield-walk-all-frames.png")


if __name__ == "__main__":
    main()
