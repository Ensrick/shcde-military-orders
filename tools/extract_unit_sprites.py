"""Export every native Swordsman and Knight body sprite and its shader mask as PNGs.

The input is the user's installed resources.assets. Extracted game art stays in out/.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path

import UnityPy


NAME = re.compile(r"body_(swordsman|knight)-(\d+)(x?)$")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resources", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    env = UnityPy.load(str(args.resources))
    sprites = {}
    textures = {}
    for obj in env.objects:
        if obj.type.name == "Sprite":
            name = obj.peek_name()
            if NAME.fullmatch(name):
                sprites[name] = obj
        elif obj.type.name == "Texture2D":
            textures[obj.peek_name()] = obj
    if not sprites:
        raise ValueError("No Swordsman or Knight body sprites found")
    inventory = {unit: sorted((name for name in sprites if name.startswith(f"body_{unit}-")),
                              key=lambda name: (name.endswith("x"), int(NAME.fullmatch(name)[2])))
                 for unit in ("swordsman", "knight")}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "inventory.json").write_text(json.dumps({
        "resources": str(args.resources),
        "counts": {unit: len(names) for unit, names in inventory.items()},
        "names": inventory,
    }, indent=2), encoding="utf-8")
    print("Inventory: " + ", ".join(f"{unit}={len(names)}" for unit, names in inventory.items()), flush=True)
    records = []
    for unit, names in inventory.items():
        colour_dir = args.out / unit / "source"
        mask_dir = args.out / unit / "native-mask"
        colour_dir.mkdir(parents=True, exist_ok=True)
        mask_dir.mkdir(parents=True, exist_ok=True)
        for index, name in enumerate(names, 1):
            sprite = sprites[name].read()
            original_ref = sprite.m_RD.texture
            texture = original_ref.deref_parse_as_object()
            mask_name = texture.m_Name + "_m"
            if mask_name not in textures:
                raise ValueError(f"Missing native mask texture {mask_name} for {name}")
            colour = sprite.image.convert("RGBA")
            sprite.m_RD.texture = copy.copy(original_ref)
            sprite.m_RD.texture.m_PathID = textures[mask_name].path_id
            mask = sprite.image.convert("RGBA")
            sprite.m_RD.texture = original_ref
            if colour.size != mask.size:
                raise ValueError(f"Colour and mask sizes differ for {name}")
            colour.save(colour_dir / f"{name}.png")
            mask.save(mask_dir / f"{name}.png")
            records.append({"name": name, "unit": unit, "size": list(colour.size)})
            if index % 100 == 0 or index == len(names):
                print(f"{unit}: {index}/{len(names)}", flush=True)
    (args.out / "frames.json").write_text(json.dumps(records, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
