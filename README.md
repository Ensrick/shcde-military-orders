# SHCDE Military Orders colour study

This is the first visual proof for an optional Swordsman and Knight colour scheme.
The **same native units** keep their combat, recruitment, animation timing, and
owner colour. The intended change is a different team-colour mask: white fabric
receives the owner's colour; the existing crosses and trim are left white.
Changing the cross silhouette into a Knights of Saint John / Hospitaller cross is
a later art pass.

## Map and player selection contract

`rules.example.json` shows the intended config. Each `name` is an exact,
case-insensitive map name, and `players` lists the game's player IDs (1 through 8)
whose Swordsmen and Knights get the new mask. A map absent from the list, or a
player absent from that map's list, keeps stock art. A save loaded on a listed map
must use the same rule. No palette slot is changed globally, so other units and
flags retain their stock colours.

The installed game's `GameData.Instance.currentMapName` is the source for the map
name; live unit ownership comes from `GameUnit.r_ControllableForPlayerId`. Both
are available in the game's managed/runtime APIs. The eventual hook should call
the native `SpriteMapping.SetBodySprite` first, then change only the material's
`_TeamMask` for an eligible live Swordsman (GM 42) or Knight (GM 44). Native draw
state, including remapped owner colour, foot cutaway, and transparency, stays
intact. Renderers are pooled, so the hook must re-evaluate ownership on every
draw and remove bindings on unit removal. It should skip sprites replaced by
another mod. This is an implementation contract, **not an installed plugin**.

## Current art proof

`tools/concept_frames.py` produces `out/concept/inverse-colour-concept.png` from
the local game's extracted native sprite and mask pairs. It hand-bounds one
Swordsman facing and one Knight facing, so it can show the intended colours
without tinting armor or the horse. The native sprite RGB, silhouette, pivot,
and mask G/B/A are preserved. Red and blue are synthetic previews using the
game's audited team-colour formula. The cross shape remains native.

Run with the project virtual environment and a local extraction of `body_swordsman-3`
and `body_knight-2` colour and `_m` mask PNGs:

```powershell
.\.venv\Scripts\python.exe tools\concept_frames.py --native <directory-with-native-pairs>
```

`tools/prototype_masks.py` is a **rejected automatic segmentation experiment**.
Its eight-facing sheets show why a brightness-based mask cannot be used for the
mod: it colours bright weapon and armor pixels and portions of the white horse.
Do not install its output. The approved path to a game-ready build is to author
or accurately propagate cloth masks over the complete Swordsman and Knight
normal/alternate animation frames, check all facings and action blocks, then
build the per-map/per-player runtime hook. No game files were changed by this
study.

The local extraction used for this study is in the paused Ranger project's
ignored `output/color-detail-review/native-military` directory. This project
does not copy or commit Firefly game art.
