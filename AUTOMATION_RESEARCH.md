# Automating the inverse-colour masks

The local extraction contains 3,264 Swordsman and Knight body sprites. The
game's native mask has a team-colour red channel, but it does not contain a
separate cloth selection. The knight's white barding and white horse coat can
have almost the same colour. An automatic colour threshold therefore cannot
identify the material reliably.

## What was tested

| Method | Local result |
| --- | --- |
| Brightness/colour threshold | Tinted swords, armour, and bare horse. The existing draft masks use this as a rough starting point only. |
| Random-forest pixel classifier trained on the 32 walking masks | The Knight's bare horse was repeatedly classified as barding. Local colour and position features were not enough. |
| GrabCut seeded by native cross pixels | Selected much of the Swordsman's front tunic and crossed horse panels. It missed hidden-cross views, and its combination with the existing draft left serious horse and armour bleed. The eight-facing comparison is in ignored `out/automated-v2-sample/`. It was not adopted. |
| Keyframe correction plus pivot-aligned optical flow | A local Knight walking-cycle pilot transferred a deliberately small mask removal from one pose to all 16 phases. The anchor output matched the edited mask byte for byte. The changed region stayed near the horse muzzle across the cycle, but every result still needs visual review. |
| SAM 2.1 tiny, prompted on source sprites | Local GPU trials produced useful whole-panel proposals for the Knight's rear and front barding and the Swordsman's chest and skirt. A tight box plus foreground/background points often helped. The model did not isolate the Knight's short ear, with either a close crop or the full sprite. Native-cross points sometimes selected only the cross. The scores shown on trial sheets are the model's estimates, not measured art accuracy. |
| SAM 2.1 video tracking | One accepted rear-barding proposal and one front-barding proposal from `body_knight-2` were tracked through all 16 phases of that walking direction. Four sampled frames show the cloth selection following the moving panels. This is a useful first pass; edge precision and other animation blocks still need review. |
| Occlusion correction on Swordsman | Tracking chest and skirt from `body_swordsman-3` initially selected the moving sword in phases 5–10. A second chest proposal on phase 6, with a separate sword proposal subtracted, carried a better separation through that part of the cycle. The before/after contact shows the blade no longer included. This still needs edge review and another anchor for any other weapon pose. |

Meta's [SAM 2](https://github.com/facebookresearch/sam2) supplies both image
prompting and video tracking; the local trial uses its public tiny checkpoint.
[SAM 3](https://github.com/facebookresearch/sam3) adds text and exemplar
prompting, but its checkpoint currently requires access approval and it has
not been tested here. [SAM 2's published fine-tuning example](https://github.com/facebookresearch/sam2/blob/main/training/README.md)
assumes eight 80 GB GPUs, so directly fine-tuning that model is not the next step on the
local 12 GB GPU. A small sprite-specific segmentation model trained on
accepted SAM 2 proposals and corrected examples is the practical training
candidate; its quality is unproven until evaluated on withheld facings and
actions.

## Model-assisted pilot

The trial programs are `tools/try_sam2_barding.py`,
`tools/try_sam2_swordsman.py`, `tools/try_sam2_ears.py`, and
`tools/try_sam2_walk_tracking.py`, plus
`tools/try_sam2_sword_occlusion.py`. They read extracted sprites, write only
ignored `out/sam2-*-trial/` images, and do not alter the game's assets or the
draft handoff masks. SAM 2.1 tiny was run in WSL with CUDA on a local RTX 3080
Ti. Review images:

- `out/sam2-barding-trial/barding-candidates.png`: rear and front barding
  proposals, including native-cross prompt failures.
- `out/sam2-swordsman-trial/swordsman-candidates.png`: chest and skirt proposals.
- `out/sam2-ear-trial/ear-candidates.png` and
  `out/sam2-ear-trial-full/ear-candidates.png`: the short ear remains unresolved.
- `out/sam2-walk-trial/walk-contact.png`: two Knight barding masks tracked from
  phase 0 to phases 5, 10, and 15; all 16 native-size masks are saved in the
  same directory. `walk-all-frames.png` shows the entire walking cycle.
- `out/sam2-swordsman-walk-trial-corrected/sword-before-after.png`: model
  correction at phase 6 stops the tracked cloth mask from spilling onto the
  blade. `walk-all-frames.png` shows its effect across all 16 phases.

The next production workflow is to propose masks on representative frames,
accept or correct the useful proposals, track accepted material regions within
each animation cycle, and train a small multi-class model from that reviewed
data. Its classes should distinguish fabric, exposed horse, armor/weapons,
and uncertain pixels. The native cross mask remains an exact cutout. Select
new frames for review by uncertain boundaries and genuinely different poses,
then validate on **whole held-out facings/actions**, not random neighboring
walking frames. No rejected ear correction should enter the training labels.
The ear requires an accurately labeled seed or a stronger local method before
that region is propagated to other frames.

### Reproduce the local model trial

The scripts expect the official SAM 2 source at ignored `out/sam2-src/` and
its `sam2.1_hiera_tiny.pt` checkpoint under `out/sam2-src/checkpoints/`.
The tested SAM 2 commit was `2b90b9f5ceec907a1c18123530e92e794ad901a4`;
the checkpoint SHA-256 was
`7402e0d864fa82708a20fbd15bc84245c2f26dff0eb43a4b5b93452deb34be69`.
The WSL environment used Python 3.11 and PyTorch 2.7.1+cu126. After installing
the [official SAM 2 dependencies](https://github.com/facebookresearch/sam2#installation)
and its public checkpoint, run from this repository root:

```powershell
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_barding.py'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_swordsman.py'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_ears.py'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_ears.py --full-context'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_walk_tracking.py'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_sword_occlusion.py'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_walk_tracking.py --unit swordsman --sword-correction'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_sword_tracking.py'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_shield.py'
wsl -d Debian -- bash -lc '~/.cache/shcde-sam2-venv/bin/python tools/try_sam2_shield_tracking.py'
.\.venv\Scripts\python.exe tools\preview_sam2_swordsman.py
```

The Swordsman cloth track still reached the diagonal sword in walking phases
5–10. A separate SAM 2 sword track seeded from the broad `sword-box-2`
proposal was rejected: it followed the tunic and removed large cloth areas.
The narrower `sword-box-1` proposal follows the upper blade. The current trial
subtracts that blade only in the six crossing poses, protects its dark outline,
and extends the blade line through the chest and waist in phases 5 and 8–10.
The first extension stopped at the waist and still coloured the sword below it;
the current pass follows the source sword across the top of the skirt. The close
review is `out/sam2-sword-refined-trial/sword-before-after-detail.png`; all 16 resulting
cloth masks and their contact sheet are in that same ignored directory. The
six-pose comparison shows the blade returned to its source gray while the
chest remains selected. This is a reviewed proposal for one facing's walking
cycle, not a validated mask for the remaining sprite set. The red composition
also removes stock team-mask pixels from the protected sword. Merely removing
the added cloth mask left those stock pixels on the blade.

The shield-face proposal from `body_swordsman-59` tracks through the same 16
walk frames. `out/sam2-swordsman-red-preview/red-walk-all-frames.png` combines
the cloth, shield, and cross cutouts in red; the enlarged sword and shield
comparison is `red-shield-sword-detail.png` in that directory. Each frame also
has an editable team-mask PNG and a source variant PNG. The stock shield cross
is gray underneath its team tint, so the preview brightens those source pixels
to render a white cross. A runtime version will need an alternate sprite source
or overlay for that white shield cross; replacing `_TeamMask` alone cannot
produce white from the gray source.

## Working method

1. Split the sprites into actual action/facing sequences and choose a varied
   set of anchor frames. Use SAM 2 point/box proposals for each visible cloth
   part. Reject proposals that include the horse coat, armor, weapons, or trim.
2. Save accepted masks as separate semantic regions: rider cloth, rear and
   front barding, head covering, and protected material. Preserve the native
   cross mask separately for the final white cutout.
3. Track accepted regions through their action sequence with SAM 2 video
   propagation. Review contact sheets and add another anchor where a part is
   occluded, changes shape, or drifts.
4. Build a reviewed training set across actions and facings. Train a small
   sprite-specific model and score it on held-out groups. Use low confidence
   regions to choose the next frames for correction. Keep the tiny ear region
   out of training until an accurate seed is available.

The user can direct corrections from contact sheets in conversation; the
agent should make the actual mask changes. Generated masks remain drafts
until all facings and actions have been checked.

## Earlier correction propagation experiment

Extracted game art is in ignored `out/photoshop-handoff/`. Its inventory records
the installed `resources.assets` path. First save the native pivots:

```powershell
.\.venv\Scripts\python.exe tools\extract_sprite_pivots.py
```

The earlier optical-flow experiment saved a corrected grayscale team mask
for one keyframe under `out/`, then ran:

```powershell
.\.venv\Scripts\python.exe tools\propagate_correction.py `
  --anchor body_knight-2 `
  --corrected out\corrected-knight-2.png `
  --start 0 --phases 16 `
  --out out\knight-walk-correction
```

`--start` is the first numeric sprite index of an eight-facing animation block;
`--phases` is the number of phases for each facing. The output contains masks,
red previews, a contact sheet, and a count report. For different action blocks,
confirm their actual phase grouping before running this tool. It does not
write to the game installation or the original handoff set.

For another correction on the same sequence, `--mask-source` can still carry
earlier masks forward. SAM 2 tracking is the better-tested approach for the
large cloth regions in this walking direction.

## Rejected ear correction experiment

The user clarified that the Knight's **head covering stays team coloured**;
only the visible ear and a little of the muzzle tip retain their source colour.
An earlier full-white-face trial was rejected. `keyframes/knight-walk-facing2.json`
records the narrower authored edit, which still leaves the short ear red.
These commands reproduce it for comparison only:

```powershell
.\.venv\Scripts\python.exe tools\apply_keyframe_edits.py keyframes\knight-walk-facing2.json
.\.venv\Scripts\python.exe tools\propagate_correction.py `
  --anchor body_knight-2 --corrected out\keyframe-corrections\body_knight-2.png `
  --mode direct --out out\review-knight-walk-current
.\.venv\Scripts\python.exe tools\make_correction_animation.py `
  --unit knight --facing 2 --crop 96 57 138 106 `
  --revised out\review-knight-walk-current `
  --out out\review-knight-walk-current\head-red-ear-muzzle.gif
```

The direct transfer removed 64–70 mask pixels per phase and kept the native
crosses unchanged. Sequential optical flow visibly drifted near the eye in
the rejected full-face trial, so `direct` is the default. The enlarged
four-phase sheet is
`out/review-knight-walk-current/head-red-ear-muzzle-contact.png`.
The user's phase-10 "before" eye socket is the visual reference. The remaining
pixel-authored candidate selects the long ear, only the dark pixels of the
shorter ear behind it on the image's left, and the muzzle tip. The user has
rejected this as a solution: the short ear is still red. A later bright-row
extension widened the wrong gap and was reverted. Its
four-panel source/selection comparison is
`out/review-knight-walk-current/head-selection-review.png`.
Other facings and actions still need their own review.
