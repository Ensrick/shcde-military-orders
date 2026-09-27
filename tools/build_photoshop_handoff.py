"""Make editable grayscale team masks and red previews for every extracted unit PNG.

The broadly generated masks are rough art drafts for manual Photoshop cleanup.
The 16 reviewed walking frames in one facing per unit use the hand-bounded work.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, binary_opening

from prototype_masks import PALETTE, invert_mask, simulate


def recover_unmarked_back_cloth(colour: np.ndarray, native: np.ndarray,
                                attempted: np.ndarray) -> np.ndarray:
    """The back-facing Swordsman has only a hem seed, above which the draft misses his tunic."""
    alpha = colour[:, :, 3] >= 32
    seed = (native[:, :, 0] >= 96) & alpha
    if not seed.any() or np.where(seed)[0].min() <= colour.shape[0] * 0.48:
        return attempted
    rgb = colour[:, :, :3].astype(np.int16)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    yy = np.indices(alpha.shape)[0]
    mid_body = (yy >= colour.shape[0] * 0.22) & (yy <= colour.shape[0] * 0.70)
    neutral = alpha & mid_body & (low >= 108) & (spread <= 36)
    broad = binary_dilation(binary_opening(neutral, structure=np.ones((3, 3))), iterations=1)
    recovered = broad & neutral
    result = attempted.copy()
    result[:, :, 0][recovered] = 255
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--reviewed", type=Path, default=Path("out/walk-layered"))
    args = parser.parse_args()
    records = json.loads((args.root / "frames.json").read_text(encoding="utf-8"))
    summary = {"total": len(records), "reviewed": [], "automatic": [], "emptyDraft": []}
    for index, record in enumerate(records, 1):
        unit = record["unit"]
        name = record["name"]
        base = args.root / unit
        colour = np.asarray(Image.open(base / "source" / f"{name}.png").convert("RGBA"))
        native = np.asarray(Image.open(base / "native-mask" / f"{name}.png").convert("RGBA"))
        reviewed_path = args.reviewed / f"{name}_m.png"
        if reviewed_path.exists():
            attempted = np.asarray(Image.open(reviewed_path).convert("RGBA"))
            summary["reviewed"].append(name)
        else:
            attempted = invert_mask(colour, native, unit)
            if unit == "swordsman":
                attempted = recover_unmarked_back_cloth(colour, native, attempted)
            summary["automatic"].append(name)
        if attempted.shape != native.shape:
            raise ValueError(f"Mask dimensions differ for {name}")
        if not np.array_equal(attempted[:, :, 1:], native[:, :, 1:]):
            raise ValueError(f"Non-team mask channels differ for {name}")
        visible = colour[:, :, 3] > 0
        native_r = native[:, :, 0].copy()
        draft_r = attempted[:, :, 0].copy()
        native_r[~visible] = 0
        draft_r[~visible] = 0
        if not np.any(draft_r[visible] >= 128):
            summary["emptyDraft"].append(name)
        for folder, image in (("native-team-mask", native_r),
                              ("draft-team-mask", draft_r)):
            target = base / folder
            target.mkdir(parents=True, exist_ok=True)
            Image.fromarray(image, "L").save(target / f"{name}.png")
        preview_mask = native.copy()
        preview_mask[:, :, 0] = draft_r
        target = base / "preview-red"
        target.mkdir(parents=True, exist_ok=True)
        simulate(colour, preview_mask, PALETTE["red"]).save(target / f"{name}.png")
        if index % 200 == 0 or index == len(records):
            print(f"Prepared {index}/{len(records)}", flush=True)
    (args.root / "handoff-report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Reviewed: {len(summary['reviewed'])}; automatic: {len(summary['automatic'])}; "
          f"empty: {len(summary['emptyDraft'])}", flush=True)


if __name__ == "__main__":
    main()
