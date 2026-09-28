# SHCDE Military Orders colour study

This is the first visual proof for an optional Swordsman and Knight colour scheme.
The **same native units** keep their combat, recruitment, animation timing, and
owner colour. The intended change is a different team-colour mask: white fabric
and tunic trim receive the owner's colour; the existing crosses become white.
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
the native `SpriteMapping.SetBodySprite` first, then change the material's
`_TeamMask` for an eligible live Swordsman (GM 42) or Knight (GM 44). A white
Swordsman shield cross also needs an alternate source sprite or overlay: its
stock source pixels are gray, so swapping the team mask alone leaves it gray.
Native draw state, including remapped owner colour, foot cutaway, and
transparency, stays intact. Renderers are pooled, so the hook must re-evaluate
ownership on every draw and remove bindings on unit removal. It should skip sprites replaced by
another mod. This is an implementation contract, **not an installed plugin**.

## Current art proof

`tools/concept_frames.py` hand-bounds one Swordsman pose and one Knight pose.
It colours the Swordsman's chest, skirt, hem trim, and cloth around the belt;
the Knight's tabard and the **full rear and front horse barding** take the owner
colour. The barding includes the white upper covering above the rear cross,
its lower edges, and the covering over the horse's neck and head. Neutral
white fabric is added to the native owner-colour mask while leather tack,
the sword, armored arm, horse legs, and the dark bridle stay outside it.
The head covering is team coloured, while the visible ear and muzzle tip
retain their source colours.
The Swordsman's chest mask curves below the aventail; two small shoulder
cloth regions are bounded separately, and the lower mail edge is protected.
The Knight's torso mask follows the inner edge of the armored arm and the
cloth behind the saddle remains included. The sword has a separate exclusion
that follows its outer edge through the torso; its isolated upper tip is
located in each walking frame. The grey shoulder armor
remains grey. Pale, partially transparent pixels along the horse
covering's outline are included where they belong to the barding.

The native mask already contains the team-coloured crosses. The `uniform`
preview shows the cloth layer with those cross pixels still tinted. For the
desired `inverse` result, the generator isolates cross components in the native
mask and removes owner tint there. The original white sprite shows through as
a white cross. The Swordsman's small cross uses the native mask's soft edge
to keep its original width through walking frames. Native team-coloured hem
trim is retained. No cross shape or source sprite RGB is repainted.
`out/concept-layered/` contains the
stock, cloth-layer, and final red/blue comparison plus extracted white-cross
overlay PNGs. Mask G/B/A, silhouette, and pivots are preserved.

`tools/propagate_walk.py` now carries that corrected mask through **16 walking
phases for each unit**, in the same facing as the hand-bounded pose (Swordsman
facing 3, Knight facing 2). It aligns frames by native pivots, propagates the
solid cloth mask with optical flow, then cuts out the white cross from each
target frame's own native red mask. It also traces the Swordsman's hem trim
to keep new colour off his legs, carries the Knight's armor and hoof protection
and a separate sword exclusion, and closes isolated pale pinholes inside the
barding. The rider's outer red trim stays team-coloured. Inspect
`out/walk-layered/swordsman-walk.gif` and `knight-walk.gif`; each compares stock
red on the left with the layered mask on the right. The contact sheets show all
32 source and candidate frames. The generator checks the Knight cross cutout,
the Swordsman's native cross alpha, protected mail, armor, and hoof pixels,
the sword exclusion and tip, and byte-identical
mask G/B/A.
`--style uniform` saves the solid-colour cloth layer separately for inspection.

This is a **walking-direction art proof**, not a complete or installed mod.
Other facings, attacks, death, and alternate sprites still need authored and
reviewed masks. The map/player config above is a planned runtime contract; no
hook currently loads it. The previews do not establish that every animation
will look correct in game.

## Photoshop handoff

`tools/extract_unit_sprites.py` exports every `body_swordsman-*` and
`body_knight-*` sprite from the local game, including `x` alternates. The
result in ignored `out/photoshop-handoff/` contains 1,184 Swordsman and 2,080
Knight PNG sets. Each set has the original sprite, original four-channel mask,
original team channel, editable draft team channel, and a red preview, all
with matching names and pixel dimensions. `README-EDITING.txt` in that folder
explains the Photoshop workflow: white in the draft mask takes team color;
black keeps the sprite's original color. The source sprite remains unchanged.

`tools/build_photoshop_handoff.py` uses the earlier hand-bounded walking masks
for 32 frames and a rough automatic first pass for the other 3,232. Those
automatic masks need further art correction and review, not game installation.
`handoff-report.json` identifies the origin of each draft. The originally
drawn Knight cross remains the reference; no replacement cross is used.

The [automation research](AUTOMATION_RESEARCH.md) records the failed color and
pixel classifiers and a local SAM 2.1 pilot. Prompted SAM 2 masks separated
large Knight barding panels and Swordsman cloth in selected frames, then
tracked both units' cloth regions across 16 walking phases. A second Swordsman
anchor corrected a tracked mask that had reached the moving sword. A narrower
SAM 2 sword track now excludes the remaining blade pixels in that walking
direction; its enlarged before/after review is
`out/sam2-sword-refined-trial/sword-before-after-detail.png`. The tiny
horse ear remains unresolved; the previous pixel-by-pixel correction was
rejected. Other facings and actions still need model-assisted proposals and
review.

The newer Swordsman red preview also tracks the shield face, changes it to the
owner colour, and uses the stock shield-cross pixels as a white cross. It clears
team tint from both the added cloth mask and the stock sword-mask pixels in the
crossing poses. See `out/sam2-swordsman-red-preview/red-walk-all-frames.png` and
the enlarged `red-shield-sword-detail.png`. The narrow raised shield tip in
walking poses 35, 43, 51, and 59 is included in the shield mask. For motion
review, `red-walk.gif` shows all 16 phases at 5x scale with pivot alignment,
and `red-walk-numbered-collage.png` labels every pose from 01 to 16. The
cross detector keeps the lower hem trim team-coloured; a narrow shoulder
selection covers pale cloth beside the aventail, and the sword exclusion is
limited to the blade and its dark edge. Small pale gaps on the left skirt edge
are closed in non-crossing poses.
`review-frames/` has each phase as both an original-size RGBA PNG and a 5x
labelled PNG; `red-walk-review.zip` bundles those PNGs, the collage, and the GIF. The preview
also stores separate team masks and source variants as PNGs. The shield-cross
source brightening is a preview requirement, not yet a runtime mod implementation.

The next Swordsman sword-motion range is sprites **128–319**. It is divided into
eight contiguous 24-sprite review groups starting at 128, 152, 176, 200, 224,
248, 272, and 296. The later groups turn through multiple facings; the review
numbers refer to sprite indices and should not be mistaken for one fixed-angle
animation. `tools/probe_swordsman_attack.py` seeds cloth and visible shield
regions; `tools/track_swordsman_attack.py` follows them with SAM 2; and
`tools/preview_swordsman_attack.py` writes a red numbered collage, 24-frame GIF,
team masks, and native/5x PNG review ZIP for each group. Groups other than 152
use `out/sam2-swordsman-attack-<start>-preview/`; 152 uses the original
`out/sam2-swordsman-attack-preview/` path. The wooden shield reverse stays
brown. `tools/package_swordsman_sword_motion.py` combines all **192** sprites
into `out/swordsman-sword-motion-review/swordsman-sword-motion-all-192.zip`,
including source PNGs, native and draft team masks, red PNGs, numbered sheets,
and GIFs. `all-192-numbered-contact-sheet.png` shows every current draft frame
with its sprite index; `overview-numbered.png` shows four representative
sprites per group.

These masks remain review drafts. The turning group 272–295 still has visible
silver shield faces that need inversion, and group 296–319 has pale tunic
regions in some fast turns. The 296–319 render intersects tracked chest and
shield proposals with the earlier broad draft to prevent the fast-turning
tracker from colouring the steel helmet. Other animations, Knight actions,
and the runtime map/player hook still need work.

`tools/swordsman_sword_motion_spots.py` applies small source-pixel corrections
to sprites 176, 247, 256, 274, 318, and 319: exposed shield and tabard pixels
on 176, belt-adjacent cloth, the exposed 256 chest, the 318 back and belt-gap
fabric, and the 319 tabard shoulder and shield tip.
`tools/probe_swordsman_turning_shields.py` uses SAM 2 proposals
to select the visible shield face on sprite 316. The previously reported
white shield with a red cross appears on sprite 316 in the numbered sheet;
319 already has a red face and white cross. Sprite 274 also restores the
existing solid chest-cross pixels to white below the older cross detector's
height cutoff. Regenerating the affected numbered sheets and GIFs and running
`tools/package_swordsman_sword_motion.py` refreshes the 192-frame handoff ZIP.

Extract the walking frames from your local game, then regenerate the preview:

```powershell
.\.venv\Scripts\python.exe tools\extract_walk_samples.py --resources "<game-data>/resources.assets"
.\.venv\Scripts\python.exe tools\concept_frames.py --native out\source\walk --style inverse --out out\concept-layered
.\.venv\Scripts\python.exe tools\propagate_walk.py --mode direct --style inverse --out out\walk-layered
```

`tools/prototype_masks.py` is a **rejected automatic segmentation experiment**.
Its eight-facing sheets show why a brightness-based mask cannot be used for the
mod: it colours bright weapon and armor pixels and portions of the white horse.
Do not install its output. A game-ready build still needs cloth masks for the
complete Swordsman and Knight animation sets, visual review of every facing
and action, and the per-map/per-player runtime hook. No game files were changed
by this study.

The local extraction used for this study is in the paused Ranger project's
ignored `output/color-detail-review/native-military` directory. This project
does not copy or commit Firefly game art.
