"""Track the Swordsman's blade and exclude it from walking cloth proposals.

This is a research trial: it writes review masks under out/ and never changes
the extracted art, native team masks, or Photoshop handoff.
"""

import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFilter
from sam2.build_sam import build_sam2_video_predictor

from try_sam2_walk_tracking import CANVAS, SCALE, ROOT, place, position


CHECKPOINT = "out/sam2-src/checkpoints/sam2.1_hiera_tiny.pt"
VIDEO = Path("out/sam2-swordsman-walk-trial-corrected/video")
CLOTH = Path("out/sam2-swordsman-walk-trial-corrected")
OUT = Path("out/sam2-sword-refined-trial")
NAMES = [f"body_swordsman-{3 + 8 * i}" for i in range(16)]


def make_sheet(panels: list[tuple[str, Image.Image]], path: Path) -> None:
    width = max(panel.width for _, panel in panels)
    height = max(panel.height for _, panel in panels) + 25
    sheet = Image.new("RGB", (width * 4, height * 4), (65, 65, 65))
    draw = ImageDraw.Draw(sheet)
    for i, (name, panel) in enumerate(panels):
        x, y = (i % 4) * width, (i // 4) * height
        draw.text((x + 4, y + 4), name, fill=(255, 230, 150))
        sheet.paste(panel, (x, y + 25))
    sheet.save(path)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pivots = json.loads((ROOT / "pivots.json").read_text())
    seed = Image.open("out/sam2-sword-occlusion-trial/sword-box-1-mask.png").convert("L")
    seed = place(seed, pivots[NAMES[6]], 0)
    seed = seed.resize((CANVAS * SCALE, CANVAS * SCALE), Image.Resampling.NEAREST)
    predictor = build_sam2_video_predictor(
        "configs/sam2.1/sam2.1_hiera_t.yaml", CHECKPOINT,
        device="cuda", apply_postprocessing=False)
    tracked: dict[int, np.ndarray] = {}
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        state = predictor.init_state(str(VIDEO), offload_video_to_cpu=True,
                                     offload_state_to_cpu=True)
        predictor.add_new_mask(state, frame_idx=6, obj_id=1,
                               mask=np.asarray(seed) >= 128)
        for reverse in (False, True):
            for frame_index, _, logits in predictor.propagate_in_video(
                    state, start_frame_idx=6, reverse=reverse):
                mask = (logits[0] > 0).cpu().numpy().squeeze()
                tracked[frame_index] = mask.reshape(CANVAS, SCALE, CANVAS,
                                                     SCALE).mean(axis=(1, 3)) > 0.5
        predictor.reset_state(state)
    if set(tracked) != set(range(16)):
        raise RuntimeError(f"Incomplete sword track: {sorted(tracked)}")

    sword_panels = []
    cloth_panels = []
    detail_frames = []
    for frame_index, name in enumerate(NAMES):
        sprite = Image.open(ROOT / "swordsman" / "source" / f"{name}.png").convert("RGBA")
        left, top = position(pivots[name], *sprite.size)
        sword = tracked[frame_index][top:top + sprite.height,
                                     left:left + sprite.width]
        sword_image = Image.fromarray((sword * 255).astype(np.uint8))
        sword_image.save(OUT / f"{name}-sword.png")
        cloth = np.asarray(Image.open(CLOTH / f"{name}-cloth.png").convert("L")) >= 128
        if sword.shape != cloth.shape:
            raise ValueError(f"Mask size differs for {name}: {sword.shape} vs {cloth.shape}")
        base = Image.new("RGBA", sprite.size, (65, 65, 65, 255))
        base.alpha_composite(sprite)
        rgb = np.asarray(base.convert("RGB"))
        protected_sword = np.zeros_like(sword)
        # The blade crosses the tunic only during the middle of this walk.
        # The narrow SAM proposal is accurate there but ends before the hilt.
        if 5 <= frame_index <= 10:
            luma = rgb.mean(axis=2)
            dilated = np.asarray(sword_image.filter(ImageFilter.MaxFilter(3))) >= 128
            # SAM includes the blade core. Extend only into its dark edge;
            # the broad luma<190 guard removed white tabard beside the sword.
            protected_sword = sword | (dilated & (luma < 120))
            if frame_index in (5, 8, 9, 10):
                yy, xx = np.nonzero(sword)
                last_row = int(yy.max())
                center_at_last_row = float(xx[yy == last_row].mean())
                # The model stops at the middle of the blade. Continue its
                # straight lower edge through the waist and top of the skirt.
                # This angle was checked against the source pixels in all
                # four crossing poses; the shallow upper-blade fit missed it.
                for y in range(last_row + 1, min(56, sprite.height)):
                    center = center_at_last_row - 0.8 * (y - last_row)
                    for x in range(max(0, int(np.floor(center - 3))),
                                   min(sprite.width, int(np.ceil(center + 3)) + 1)):
                        distance = abs(x - center)
                        if distance <= 1.25 or (distance <= 2.0 and luma[y, x] < 120):
                            protected_sword[y, x] = True
        protected_cloth = cloth & ~protected_sword
        Image.fromarray((protected_sword * 255).astype(np.uint8)).save(
            OUT / f"{name}-sword-protection.png")
        Image.fromarray((protected_cloth * 255).astype(np.uint8)).save(
            OUT / f"{name}-cloth-protected.png")
        for selected, colour, panels in ((sword, (255, 0, 190), sword_panels),
                                         (protected_cloth, (0, 255, 255), cloth_panels)):
            shown = rgb.copy()
            shown[selected] = (0.35 * shown[selected] +
                               0.65 * np.asarray(colour)).astype(np.uint8)
            panel = Image.fromarray(shown).resize(
                (sprite.width * 4, sprite.height * 4), Image.Resampling.NEAREST)
            panels.append((name, panel))
        if 5 <= frame_index <= 10:
            detail_frames.append((name, rgb, cloth, protected_cloth))
        print(f"{name}: removed {int((cloth & protected_sword).sum())} "
              f"of {int(cloth.sum())} cloth pixels")
    make_sheet(sword_panels, OUT / "sword-track-all-frames.png")
    make_sheet(cloth_panels, OUT / "cloth-protected-all-frames.png")
    crop = (5, 12, 47, 66)
    zoom = 10
    cell_width = (crop[2] - crop[0]) * zoom
    cell_height = (crop[3] - crop[1]) * zoom + 26
    detail = Image.new("RGB", (cell_width * 3, cell_height * len(detail_frames)),
                       (65, 65, 65))
    draw = ImageDraw.Draw(detail)
    for row, (name, rgb, before, after) in enumerate(detail_frames):
        for col, (label, mask) in enumerate((("source", None), ("before", before),
                                             ("after", after))):
            shown = rgb.copy()
            if mask is not None:
                shown[mask] = (0.35 * shown[mask] +
                               0.65 * np.array([0, 255, 255])).astype(np.uint8)
            panel = Image.fromarray(shown).crop(crop).resize(
                (cell_width, cell_height - 26), Image.Resampling.NEAREST)
            x, y = col * cell_width, row * cell_height
            draw.text((x + 4, y + 4), f"{name} {label}", fill=(255, 230, 150))
            detail.paste(panel, (x, y + 26))
    detail.save(OUT / "sword-before-after-detail.png")
    print(f"Tracked sword and protected cloth across {len(NAMES)} frames: {OUT}")


if __name__ == "__main__":
    main()
