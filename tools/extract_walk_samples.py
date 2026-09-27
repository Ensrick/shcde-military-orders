"""Extract one native walking facing for each target unit from the installed game.

Local game pixels go to ignored out/source. They are never bundled with this source tree.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

import UnityPy

WALKS = {"swordsman": 3, "knight": 2}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resources", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("out/source/walk"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    environment = UnityPy.load(str(args.resources))
    wanted = {f"body_{unit}-{facing + 8 * phase}"
              for unit, facing in WALKS.items() for phase in range(16)}
    sprites = {obj.peek_name(): obj for obj in environment.objects
               if obj.type.name == "Sprite" and obj.peek_name() in wanted}
    textures = {obj.peek_name(): obj for obj in environment.objects
                if obj.type.name == "Texture2D"}
    missing = wanted - sprites.keys()
    if missing:
        raise ValueError(f"Missing native sprites: {sorted(missing)}")
    records = []
    for unit, facing in WALKS.items():
        for phase in range(16):
            name = f"body_{unit}-{facing + 8 * phase}"
            sprite = sprites[name].read()
            original = sprite.m_RD.texture
            texture = original.deref_parse_as_object()
            mask_name = texture.m_Name + "_m"
            if mask_name not in textures:
                raise ValueError(f"No native mask texture: {mask_name}")
            colour = sprite.image.convert("RGBA")
            sprite.m_RD.texture = copy.copy(original)
            sprite.m_RD.texture.m_PathID = textures[mask_name].path_id
            mask = sprite.image.convert("RGBA")
            sprite.m_RD.texture = original
            if colour.size != mask.size:
                raise ValueError(f"Colour/mask dimensions differ for {name}")
            colour.save(args.out / f"{name}.png")
            mask.save(args.out / f"{name}_m.png")
            raw = sprites[name].read_typetree()
            records.append({"name": name, "unit": unit, "facing": facing,
                            "phase": phase, "size": colour.size,
                            "pivot": raw["m_Pivot"],
                            "pixelsPerUnit": raw["m_PixelsToUnits"]})
        print(f"Extracted {unit} walk facing {facing}", flush=True)
    (args.out / "frames.json").write_text(json.dumps(records, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
