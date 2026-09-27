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

Meta's [SAM 2](https://github.com/facebookresearch/sam2) can propagate masks
through video frames after an object is prompted. Its public method is a
possible replacement for optical flow if a cycle drifts. [SAM 3](https://github.com/facebookresearch/sam3)
adds text and exemplar prompting, which may help find cloth in different
views. Neither model has been tested on these small game sprites here; they
must not be assumed to solve the horse/cloth ambiguity or edge cleanup.

## Working method

1. Identify one keyframe per facing in each animation block, starting with
   walking. Use the extracted source sprite and native cross mask to make a
   good base selection for the tunic, tabard, and barding.
2. Apply a verbal correction to that keyframe (for example, exclude the sword
   edge or include the rear barding corner). Save the revised red-channel mask.
3. Run `tools/propagate_correction.py` to transfer **only the correction** to
   the matching frames, using the native sprite pivots and optical flow. It
   retains the original cross area and grayscale edge values.
4. Inspect the generated contact sheet and fix any frames where cloth becomes
   hidden, changes shape, or crosses a weapon/armour boundary. Repeat from the
   corrected keyframe or add another keyframe where motion is too large.

The user can direct corrections from contact sheets in conversation. They do
not need to paint hundreds of individual PNGs in Photoshop. The generated
first-pass masks remain drafts until all facings and actions have been checked.

## Reproduce the walking-cycle pilot

Extracted game art is in ignored `out/photoshop-handoff/`. Its inventory records
the installed `resources.assets` path. First save the native pivots:

```powershell
.\.venv\Scripts\python.exe tools\extract_sprite_pivots.py
```

Save a corrected grayscale team mask for a keyframe under `out/`, then run:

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

For the next verbal correction on the same sequence, start from the first
pass's masks with `--mask-source out\knight-walk-correction`, edit one of those
masks, and write a new `--out` directory. This carries all earlier corrections
forward instead of resetting to the rough draft.

## First authored correction

The user clarified that the Knight's **head covering stays team coloured**;
only the visible ear and a little of the muzzle tip retain their source colour.
An earlier full-white-face trial was rejected. `keyframes/knight-walk-facing2.json`
records the narrower authored edit. Generate the edited keyframe, propagate it
directly to the 16 matching walking phases, and make an enlarged review animation:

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

The direct transfer removed 70–76 mask pixels per phase and kept the native
crosses unchanged. Sequential optical flow visibly drifted near the eye in
the rejected full-face trial, so `direct` is the default. The enlarged
four-phase sheet is
`out/review-knight-walk-current/head-red-ear-muzzle-contact.png`.
The user's phase-10 "before" eye socket is the visual reference. The current
candidate selects the long ear, the dark pixels and one bright horizontal row
of the shorter ear behind it on the image's left, and the muzzle tip. The
shorter ear's bright row is specified as an exact pixel run. A broad polygon
exposed white head pixels beneath that second ear; the narrowed edit avoids
those pixels. Its
four-panel source/selection comparison is
`out/review-knight-walk-current/head-selection-review.png`.
Other facings and actions still need their own review.
