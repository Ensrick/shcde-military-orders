"""Save native sprite pivots for aligning mask corrections across animation frames.

The installed game art remains in ignored out/; this file contains no game assets.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import UnityPy


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path,
                        default=Path("out/photoshop-handoff/inventory.json"))
    parser.add_argument("--out", type=Path,
                        default=Path("out/photoshop-handoff/pivots.json"))
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    wanted = set().union(*[set(names) for names in inventory["names"].values()])
    environment = UnityPy.load(inventory["resources"])
    pivots = {}
    for obj in environment.objects:
        if obj.type.name != "Sprite":
            continue
        name = obj.peek_name()
        if name not in wanted:
            continue
        raw = obj.read_typetree()
        pivots[name] = raw["m_Pivot"]
    missing = wanted - pivots.keys()
    if missing:
        raise ValueError(f"Missing pivots: {len(missing)} (first: {sorted(missing)[0]})")
    args.out.write_text(json.dumps(pivots, indent=2), encoding="utf-8")
    print(f"Saved {len(pivots)} native pivots to {args.out}")


if __name__ == "__main__":
    main()
