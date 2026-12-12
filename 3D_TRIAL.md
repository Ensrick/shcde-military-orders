# Hospitaller replacement art trial

This is a private, non-installed preview of the purchased Crusader character
and horse assets. Source meshes and derived textures remain under ignored
`out/`, so the repository does not redistribute the purchased files.

Accepted right-diagonal attack: `out/hospitaller-trial/hospitaller-shoulder-led-cut-v2.blend`.
Current left-diagonal preparation pose: `out/hospitaller-trial/hospitaller-left-shoulder-guard-v3.blend`.
Current full left-diagonal motion trial: `out/hospitaller-trial/hospitaller-left-tucked-swing-v10.blend`.
Previous low-guard thrust: `out/hospitaller-trial/hospitaller-thrust-v4.blend`.
Current raised-guard direction test: `out/hospitaller-trial/hospitaller-left-guard-thrust-v4.blend` (not approved).
Current raised-to-low thrust: `out/hospitaller-trial/hospitaller-left-guard-low-thrust-v10.blend` (review trial).
See "Left-shoulder preparation", "Shoulder-first turn", and the preceding cut sections below for the active build,
the preceding failures, and the current screening results.

## Actual Upper-Arm Swing Correction (v19)

New optional sprint candidate: `out/hospitaller-trial/hospitaller-sprint-r1.blend`.
CC0 Quaternius `Sprint_Loop`, body-led movement and raised two-handed sword carry.
Pending author review; default walk and attacks untouched. Native speed selection
and cadence are deferred. Shared Byzantine Sprint R1 notes contain the full audit.

Approved walk: `out/hospitaller-trial/hospitaller-walk-r1.blend`. Uses the
local CC0 Quaternius `Walk_Loop`, a semantic adapter to the unchanged Mixamo rig,
moving hips/chest, calibrated two-handed sword carry and evaluated boot contact
adaptation. Source attacks/meshes/materials are unchanged. Four-angle review and
original donor reference are in the shared Byzantine Hospitaller review folder.
Author visually approved it on 2026-10-01; native carrier cadence and travel-compensated sliding
remain unverified. No sprite export or game install.

The user rejected v18: its shoulder/upper-arm **roll** correction did not fix
the actual shoulder-to-elbow **swing**. At frame 46 the right humerus rises to
+71.51 degrees relative to the chest; both arms stay elevated through the finish.
The sleeve mesh follows those bones. World movement/roll passes were measuring
the wrong behavior, not proving the biceps were moving correctly with the cut.

Current non-installed review: `hospitaller-overhead-upper-swing-v19.blend`.
Both upper arms now lower during the downswing, with connected forearms and
fists fitted around the same hilt. Only Arm/ForeArm/Hand rotation channels over
40-90 are changed. Bone lengths, source body/weapon motion, finger poses and
materials are retained. Cloth remains hidden. The author visually approved the
shown attack on 2026-10-01. This does not certify all joint standards or approve
later actions. The approved scene remains unchanged and is not installed.

Shared Byzantine anatomy mapping, complaint-focused before/after stills,
continuous-motion builder and evaluated-skin audit are in
`../shcde-byzantine-mod/art/hospitaller/ANIMATION.md` and its review folder.
The old v18 is a negative fixture for an explicit chest-relative upper-arm
lowering check. Purchased models remain private under ignored `out/`.

## Previous Shoulder And Roll Review (v18, Rejected)

Rejected overhead candidate: `hospitaller-overhead-body-led-v18.blend`.
V12 remains the preserved source. Cloth is still hidden; no game files or
other attack scenes are changed. This is a motion review, not approval.

The user identified apparently stationary biceps and a return to a natural
arm shape only after the cut. Inspection found that Arm bones are connected,
deforming, and correctly weighted: 43 Right / 26 Left Body vertices have
Arm weights >.65 and follow their bones. No separate visible sleeve mesh
is bypassing the rig. However, both Shoulder local rotations are constant
throughout V12. Its humeral roll also drifts relative to the actual elbow
bend plane: maximum ready-calibration deviations 43.97 Right / 50.25 Left
degrees over 40-80. Narrow elbow coordinates and a wrist-angle screen did
not establish natural shoulder/upper-arm articulation.

V18 adds axial clavicular rotation with a smooth 15-degree raised peak,
settles back to the original shoulder finish, and adds a gentle five-degree
recovery excursion. Shoulder sockets do not translate. Upper-arm axial
rotation follows the ready pose's elbow-plane calibration, regularized with
a .75-frame Gaussian window so pole changes do not produce sleeve snaps.
The held finish is excluded from filtering. On the Left, ease off correction
at the finish: that source pose is already within four degrees of calibration.
Taper back to the exact original ready orientation by 90. All original
elbow, wrist, sword, torso/head and foot trajectories are retained; weights,
geometry, materials and armature deformation mode are not edited.

Intentional changes: Shoulder and Arm rotations from 12 to 90. The previous
V12 audit's requirement to preserve these rotations through 40/from 80 is
therefore not the contract for this version. The dedicated audit preserves
all other bone transforms, both hand transforms, the full weapon path,
limb lengths, connected joints, the held finish and exact ready pose. It
also samples actual heavily Arm-weighted vertices every eighth-frame.

V18 screening results:

- Shoulder excursion 15 degrees on both sides; sockets remain connected.
- Maximum calibration error Right 7.835 / Left 7.297 degrees. This is a
  regularized rig-calibration tolerance, not a researched anatomical limit.
- Maximum eighth-frame joint step Right 4.848 / Left 4.858 degrees, below
  the six-degree screen. Maximum upper-arm skin second difference
  .015278/.015824 model units, below .025. Check the mesh, not just bones.
- Final skin step from 89.5 onward .000141/.000135 model units; exact
  source ready transforms are restored from 90. No detected join snap.
- Both hand transforms remain within .000022 units/.0022 degrees of V12;
  wrist proxy <=35.001 degrees during 40-90. Sword path remains unchanged.
- Independent forearm-surface regression screen passes against V3. Left
  torso minimum -.007314 (46 inside samples), back to V12's level. Right
  torso +.065996. The inherited raised Right/helmet contact remains
  (-.147283 versus V3 -.146843). These are convex-hull screens, not full
  collision or anatomical certification; small existing contacts remain.

Rejected diagnostics retained under ignored `out/`:

- V13: translating shoulder sockets required new exact arm fits. Some
  desired positions were unreachable within the wrist screen; projecting
  onto reachable poses still produced a 20.9-degree eighth-frame arm jump.
- V14: exact matching to an unsmoothed elbow-plane direction amplified
  pole changes into an 8.54-degree joint step and .031 skin acceleration.
- V15: smoothing/refitting elbow positions instead altered preparation
  that was not covered by the cut-only wrist screen and introduced sleeve
  jumps. Preserve the reviewed poles; regularize axial rotation instead.
- V16/V17: continuity passed, but lowering the clavicle at the finish
  changed the torso hull and worsened Left sleeve contact to -.009159.
  Reducing Left upper-arm twist alone did not change that minimum. V18
  restores the original shoulder finish shape, which removes the regression.

Rebuild with `refine_hospitaller_overhead_shoulders.py`, normalize with
NORMALIZE_PREFIX=hospitaller-overhead-body-led-v18, then run
`audit_hospitaller_shoulder_motion.py` and
OVERHEAD_SKIN_PREFIX=hospitaller-overhead-body-led-v18
`audit_hospitaller_compact_skin.py`. The diagnostic
`inspect_hospitaller_upper_arms.py` defaults to V12 and writes weights,
evaluated-skin centers, hinge roll, shoulders and return samples to JSON;
set UPPER_ARM_PREFIX to inspect another scene. Render all four views
through 128 and package with `package_hospitaller_overhead_preview.ps1`,
passing `-Prefix hospitaller-overhead-body-led-v18`. Versioned GIFs go to Downloads.

## Continuous Compact Overhead Review (Previous)

Previous overhead candidate: `hospitaller-overhead-body-led-v12.blend`.
The user found V3's elbows still too flared. V12 starts from the preserved
V3 scene and changes only Arm/ForeArm/Hand rotations from 40 to 80. Body,
blade path, foot anchors, preparation through 40, and recovery from 80 onward
are preserved. Cloth remains hidden; nothing is installed in-game.

The arm fit now searches a connected sequence of exact two-bone solutions,
not independent per-frame pole minima. Candidate hands swivel around the
same hilt contacts, with the wrist proxy held to 35 degrees. Transitions
bound hand rotation, upper/lower direction changes, elbow speed and second
differences. The held finish uses identity transitions. The return narrows
back to the reviewed V3 arm pose before 80. Bake at eighth-frame density,
reconstructing exact contact and limb length between planned quarter samples.
Original upper-arm and forearm roll are retargeted by the minimal direction
change, rather than deriving roll from a near-straight elbow hinge.

Sleeve volume is part of candidate scoring. The Body uses linear armature
skinning; the predictor evaluates the same weighted ForeArm vertices used
by the independent surface audit. Its source prediction is checked against
Blender's evaluated vertices at each frame (maximum error <=.0001). Score
torso-hull clearance of that skin, not just shoulder/elbow/wrist centerlines.
The shoulder's unavoidable proximity previously masked a forearm crossing.

The current independent continuity audit passes: grip error .00006676,
socket separation zero, limb length drift <.000001, unchanged body/feet/blade.
Maximum wrist proxy 35.00011 degrees. Quarter-frame joint steps Right 7.827 /
Left 9.697 degrees; elbow second differences .02845/.03032. Mean chest-local
elbow offset over 48-56 falls Right .17992 -> .01598, Left .30050 -> .14986.
The final ready join remains <.00325 degrees per quarter frame. These are
rig continuity checks, not anatomical certification or motion approval.

Weighted-skin results: Right forearm/torso +.06525, Left torso minimum
-.007314 at 56 (46 inside samples versus V3 -.006353/45). That small finish
contact remains. Left helmet +.04840. The inherited raised right-forearm/
helmet contact remains worst at untouched frame 40 (-.14684, 206 sampled
crossings versus 198 in V3). Do not claim a fully collision-free result.

Rejected approaches and process changes:

- V4: stronger late guides and 18-degree grasp search did not consistently
  reduce flare. Narrowing a pole is not evidence of a narrower actual arm.
- V5/V6: wider independent grasp searches and greedy continuity penalties
  produced branch flips, grip interpolation error, or excessive elbow
  acceleration. Keep the audit bounds; do not relax them to accept a fit.
- V7/V9: the protected baseline candidate was also the mandatory endpoint,
  which forced the whole path back to baseline. Keep a separate ordinary
  rejoin candidate and a protected fallback chain. Reject effectively
  unchanged paths and require >=20% narrower mean offset on both arms.
- V8: the connected cut improved, but the independently refitted return
  crossed the torso. Rejoin the original recovery earlier and retarget its
  actual bone roll.
- V10/V11: joint-center and forearm-centerline clearance missed a sleeve
  intersection. V12 adds validated weighted-skin clearance to the fit.

Rebuild with `plan_hospitaller_compact_overhead.py`, normalize with
NORMALIZE_PREFIX=hospitaller-overhead-body-led-v12, then run
`audit_hospitaller_overhead_settle.py` and `audit_hospitaller_compact_skin.py`.
Render four views through 128 and package with
`package_hospitaller_overhead_preview.ps1 -Prefix hospitaller-overhead-body-led-v12`.
Versioned REVIEW GIFs go to Downloads. Keep the intermediate rejected scenes
as diagnostics, not current candidates. The legacy body builder now writes
to a separate V3 rebuild prefix by default and disables its rejected compact
guide mode; use it only to reconstruct the source when needed.

## Tucked Overhead and Single Ready Return

Previous overhead review candidate: `hospitaller-overhead-body-led-v3.blend`.
V2 remains preserved alongside it; the other attacks and game files are
untouched. Cloth remains hidden. V3 changes only the arms and final return,
not the accepted preparation, vertical blade arc, body drive or foot anchors.

Keep the launch's outward elbow clearance, then taper its guide from .30 to
.08 units as the descent advances. Lower the guide by an additional .12
units during that taper. The actual elbow remains on the fixed-length
two-bone circle within the 35-degree wrist screen; these are guide controls,
not forced elbow positions. In chest-local coordinates, mean outward elbow
offset during frames 48-56 drops Right .22334 -> .17992 (19.4%) and Left
.34943 -> .30050 (14.0%).

The end twitch was a separate inherited recovery at frames 90-116. Its
endpoints already had the same body and sword position, but it added a
.30-unit forward/.08-unit upward hilt arc and moved the elbows again.
Quarter-frame arm steps reached 1.18/1.07 degrees during that extra motion.
V3 recovers directly to the canonical ready arm/grasp calibration at 90 and
holds every bone and sword transform through 128. Do not add a second
correction after the body is already still.

`audit_hospitaller_overhead_settle.py` passes independent eighth-frame
evaluated-rig checks: unchanged blade path through the held finish, unchanged
body drive, foot anchors within .000037, both grasps within .000918, socket
separation zero, limb-length drift <.000001, wrist proxy <=35.00013 degrees.
Quarter-frame joint step maxima are 6.268/6.860 degrees; elbow acceleration
.01512/.02696. At the final ready join, steps are <.00325 degrees; the
90-128 hold matches the canonical pose within .000001 position/.00004 degrees.
The audit now covers the entire clip, including the formerly unexamined
90-116 tail. Do not interpret continuity screens as anatomical certification.

The reporting weighted-skin hull screen still finds the inherited raised
right-forearm/helmet contact (minimum -.14684 at preserved frame 40, 198
sampled crossings). Tucking places the left forearm closer to the torso at
the finish (minimum -.00635, 45 sampled crossings versus V2 -.00113/35).
This small surface contact remains a review limitation; neither a fully
collision-free nor an in-game-ready result is claimed.

Rebuild with the default `refine_hospitaller_overhead_body.py`, normalize
with `NORMALIZE_PREFIX=hospitaller-overhead-body-led-v3`, then run
`audit_hospitaller_overhead_settle.py`. For a V2 rebuild, explicitly set
OVERHEAD_BODY_PREFIX to its V2 name, OVERHEAD_ELBOW_TUCK=0 and
OVERHEAD_DIRECT_READY=0. Preserve the existing reviewed files when trying
new guide settings. Render all four views through 128 and package with
`package_hospitaller_overhead_preview.ps1 -Prefix hospitaller-overhead-body-led-v3`.
The two versioned REVIEW GIFs are copied to Downloads.

## Body-Led Vertical Overhead Review

Previous overhead review candidate: `hospitaller-overhead-body-led-v2.blend`.
The previous five-attack overview and its manifest remain unchanged pending
review of this replacement overhead. Other attacks are untouched.

The old overhead rotated the blade forward while the hands stayed too high,
producing directional wrist-bend proxies of 111.87/103.63 degrees during
descent. This revision keeps the reviewed preparation through frame 40,
uses one continuous 171.47-degree X-axis blade arc in the vertical cutting
plane, and lowers/retracts the hilt with the arms earlier. Added body pitch
18 degrees is distributed over hips and both spine segments; a small early
forward weight shift and head compensation accompany it. Both palms remain
attached to one rigid sword assembly. No meshes, materials or cloth settings
were changed. Cloth remains hidden in the preview.

The wrist screen stays at 35 degrees; infeasible hilt/body paths are rejected
instead of increasing that limit. The new finish is `(0,-.95,2)` in world
coordinates, held 56-64. Reconstruction blends into the previous ready
recovery at 90, preserving frames 90-128 exactly. Foot rotation is leveled
while retaining the original foot-tail placement anchors, not old ankle
coordinates: keeping the old ankle position with a new rotation caused
hovering/buried soles in the first draft.

Process corrections from rejected drafts:

- A world-space palm offset is a vector. Use the rig's 3x3 transform, not
  its translated 4x4 matrix. The latter added the overhead root's .32/-.14
  offset, detaching the visible hands despite apparently valid limb fits.
  The builder now asserts reconstructed palm-to-hilt contact per sample.
- Linear high-to-low world elbow guides crossed a weak pole direction and
  caused sudden shoulder roll. Rotate the guide down with the swing, open
  the elbows outward gradually during launch, and keep a continuous roll
  search. Do not extrapolate a low-elbow guide into an overhead reach.
- A nearly straight elbow gives an unstable hinge-based upper-arm roll.
  Parallel-transport that roll with an axial step limit, keeping the exact
  solved upper-arm direction. Freeze it during the held finish so the arm
  does not settle after the rest of the body stops.
- Use the actual source recovery endpoint's calibration when joining it,
  not a visually similar canonical ready pose with a different arm roll.
  Normalize all quaternion signs after the bake.

Independent eighth-frame audit PASSES preservation, grip, socket/length,
foot-anchor, held-pose, wrist and flow screens. Maximum wrist proxy 35.00013
degrees; grip interpolation error .000915, limb length drift .000002,
foot-anchor drift .000050, socket separation zero. Maximum quarter-frame
joint steps Right 6.169 degrees / Left 6.765; elbow acceleration .011774 /
.013796. Lateral blade-axis component <=.000145, tip stays above ground
(minimum .23404). Preparation and late recovery positional/weapon drift zero.
These are rig/continuity screens, not anatomical certification.

Weighted-skin hull screens still identify inherited right forearm/helmet
contact in the raised pose (worst -.14684 at preserved frame 40, 198 sampled
crossings across the screened interval). The left forearm is very close to
the torso at the finish: -.001132, 35 sampled crossings; the .15-unit forward
hilt adjustment reduced the earlier -.04518 / 203 samples. Other screened
forearm/helmet and right-forearm/torso bounds are positive. No all-collision
or in-game-ready claim is made.

Rebuild with `refine_hospitaller_overhead_body.py`, normalize with
`NORMALIZE_PREFIX=hospitaller-overhead-body-led-v2`, then run
`audit_hospitaller_overhead_body.py`. Optional environment overrides are
OVERHEAD_BODY_PREFIX, OVERHEAD_WRIST_CAP, OVERHEAD_BODY_PITCH, OVERHEAD_FINISH.
Run the reporting skin audit with SKIN_PREFIX and frames 40-90. Render with
LEFT_ATTACK_PREFIX set to the new prefix, RENDER_END=128, and PREVIEW_VIEWS
set to front,threequarter,side,rear-threequarter. Package with
`package_hospitaller_overhead_preview.ps1`; both 128-frame REVIEW GIFs go to
Downloads. The old preview scripts retain their 96-frame defaults.

## Common Combat-Ready Returns

The user accepted the latest thrust for now and requested a ready-stance
return after every attack. New non-installed, uncloaked loop previews cover
overhead, right/left diagonal cuts, and right/left raised-to-low thrusts.
All use `hospitaller-following-gaze-guard-trial.blend` frame 12 as their
common starting/finishing reference. These are attack-set previews, not a
claim that locomotion, death, cloth, sprite export or game integration is done.

`build_hospitaller_combat_recovery.py` writes separate
`hospitaller-{overhead,diagonal-right,diagonal-left,thrust-left,thrust-right}-combat-loop-v1.blend`
files under `out/hospitaller-trial/`. Original scenes remain unchanged.
The manifest records each source and the exact preserved attack interval.
Left diagonal keeps its existing recovery through frame 96. Other clips
reach the common pose at 116; all hold through 128, at 24 fps.

The right cut source was a cut-only excerpt, not a full ready-to-ready clip.
Restore its reviewed following-gaze preparation, applying the existing
step-overhead flat-foot constraint setup to the legs. The join at frame 34
matches the cut within .000002 positional units; the restored upper body
and sword match their preparation source within .000007 and .000111 degrees.
Do not use the step-overhead scene's frames 1-33 as an opener: those frames
hold its already-raised guard. A newly interpolated opener also failed
elbow continuity (.09170 acceleration) and was rejected.

Recoveries bake evaluated source transforms before removing old constraints.
One rigid weapon control carries all sword pieces; hands remain on the grip.
Two-bone analytical fits keep sockets/limb lengths intact. Foot returns are
staggered, with level ankle orientation and a small lift for moved feet.
Use end-pose-to-ready hinge/forearm calibration interpolation: using only
the ready calibration caused 59/117-degree upper-arm roll jumps at the
right-cut recovery boundary. Discrete roll candidate selection also caused
thrust jitter. Continuous bounded roll fitting with endpoint taper reduces
new recovery elbow acceleration to <=.006944; largest quarter-frame upper
arm step 3.186 degrees, hand step .855. Preserve radial grip distance during
contact interpolation; simple vector interpolation pulled hands into the
handle. Current contact error <=.000005, socket separation zero.

Independent quarter-frame audit PASSES preserved attack transforms,
restored preparation upper body/weapon, new-transition contact/continuity,
and common start/end/held-ready pose. Across all clips: preserved positional
drift <=.000062, rotation <=.001261 degrees; ready positional drift <=.000042,
rotation <=.003697 degrees, weapon endpoint drift <=.000005. Blender float32
noise is tolerated, not treated as an intentional pose difference.

Separate evaluated weighted-forearm convex-hull screening finds no new
thrust/overhead forearm-torso or helmet crossings. The right-cut recovery
inherits its reviewed finish's right forearm/torso overlap: minimum -.02489
at frame 74, 100 sampled crossings. The earlier right-thrust strike's brief
helmet clipping also remains. The overhead is an older prototype. These
checks do not certify anatomy, every body part, or cloth collision.

Also normalize quaternion signs for objects, not just bones. Two right-side
weapon clips contained equivalent q/-q key sign reversals that are invisible
at the keyed frames but can spin between them. The builder now preserves
object quaternion hemisphere continuity; the normalization utility repairs
existing bakes. The independent audit rejects any adjacent sign reversal
across all rig/object quaternion tracks. Normalization leaves keyed poses
and the rendered integer-frame previews unchanged.

Reproduce with `RECOVERY_BUILD=1`, then run the builder, independent
`audit_hospitaller_combat_recovery.py`, and reporting-only
`audit_hospitaller_recovery_skin.py` through Blender's background Python.
`RECOVERY_CLIP` optionally rebuilds one clip while retaining the manifest.
`render_hospitaller_combat_set.py` renders all 128 frames from three-quarter
and side views; `package_hospitaller_combat_set.ps1` exports the two labeled
five-attack overview GIFs to Downloads and verifies their frame counts.
Static six-stage contact sheets were inspected from both angles as well.

## Right Forearm Smoothing And Downward Elbow Finish

Latest user direction: remove recoil noodling, bring the right elbow closer
to the side during the thrust, and finish with the elbow pointing down.
Right-only v19 starts from shared-hold v18, preserving the body, sword and
left-arm trajectories. The fitter adds a downward/side elbow guide, a
forearm-quaternion continuity cost, and weapon-space recoil filtering.
Its finish improves from elbow height +.51571 above the shoulder to -.42409
below, but the per-sample fitter still jitters: right acceleration .09323,
late .07076. Adding continuity costs alone does not guarantee a smooth path.

`smooth_hospitaller_right_thrust.py` filters the grip orientation/contact in
weapon space and the elbow guide in hip space, then reconstructs exact rigid
arm lengths with the inherited 45-degree wrist cap. It does not filter world
bone transforms in a way that could stretch the arms or detach the grip.
Frames 34-38 retain the existing whole-body hold; the new finish is held
after frame 56. Source scenes remain unchanged.

Current review: `hospitaller-right-smooth-elbow-v20.blend`. Right flow now
PASSES with enforcement enabled: upper step 6.34 degrees, forearm step 7.28,
acceleration .02941, late .00386. Final elbow height -.41978, outward width
.39615. Left-arm drift <.000001 and blade-position drift zero versus v18.
Socket separation zero, hand contact errors <.000008, maximum hand step
6.42 degrees (previous v18 21.38). Held wind-up and lower weapon endpoint
are unchanged. Both forearm/torso skin screens have zero inside samples:
Left +.03415, Right +.07070. This is a continuity screen, not anatomical
certification; the older 35-degree wrist gate is not claimed to pass.

Known residual, outside the now-passing elbow/flow checks: Right helmet
skin-edge minimum -.07180 at 45.75 with 320 sampled surface crossings.
This remains comparable to v18's -.07251/352, not resolved. No all-collision,
cloth, recovery, or in-game QA claim is made. Export names retain REVIEW:
`Downloads/Hospitaller_Right_Elbow_Down_REVIEW_v20.gif` and
`Downloads/Hospitaller_Right_Elbow_Down_REVIEW_MultiAngle_v20.gif`.

Rebuild v19 from v18 with HOLD_RIGHT_ONLY=1, HOLD_RIGHT_TUCK=50000,
HOLD_FORE_FLOW_WEIGHT=20000, HOLD_RECOIL_SMOOTH=3, HOLD_ROLL_STEP=2.5,
HOLD_SKIN=1, HOLD_HEAD_CLEAR=1, HOLD_WRIST_CAP=45, HOLD_HARD_CLEAR=0,
HOLD_HAND_FLOW_WEIGHT=12000; extra body/hilt offsets are zero. Then run the
smoother with SMOOTH_SOURCE=v19's full prefix and RIGHT_SMOOTH_SIGMA=4.
`audit_hospitaller_right_thrust_elbow.py` enforces the down/close finish and
unchanged left/blade motion independently of the fitter's own score.

## Shared Wind-Up Hold And Forearm Clearance

The latest request concerns an elbow settling independently after the body
stops, and the left arm entering the chest during the right-shoulder thrust.
`refine_hospitaller_right_thrust_hold.py` builds a new scene from the old
right diagnostic v5. Both arms, hips and head share a frames 34-38 hold.
It plans the arm route across the whole sequence instead of selecting a
fresh elbow independently at each frame. Original scenes remain unchanged.
The lower sword endpoint stays identical. No game installation is involved.

Lessons from shared-hold v1-v10: a hard per-frame clearance filter can force
an abrupt switch between elbow routes. Finer sampling alone did not remove
the flip. Centerline clearance is insufficient: evaluated forearm vertices
can still enter the chest. A long hilt-lift arc can also make the opposite
arm unreachable. v11 clears the left forearm screen, but retains right chest
penetration and a late grip correction. v12's larger forward arc is
unreachable at frame 45; v13's gentler torso drive fails reach at frame 46.
Neither v12 nor v13 is saved. Their subsequent audit outputs are not valid
scene results (the generic audit also requires THRUST_PREFIX, not
LEFT_ATTACK_PREFIX); build failure must stop the workflow.

Shared-hold v14 coordinates an extra -30-degree prep turn with a +25-degree
drive during descent, a short .5 upward hilt arc, .4 forward arc and .2 late
forward arc. It passes the shared hold and exact lower endpoint screens.
Actual forearm/torso convex-plane minima are Left +.02491 and Right +.00331,
with zero inside vertex samples. Left elbow acceleration improves to .02377
(late .00316), below the .032/.008 screens. Right flow still fails at .06118
(late .04536). Importantly, the independent helmet audit REJECTS v14:
Right skin-edge -.28483 and 8425 sampled crossings. Left has zero crossings.
Thus v14 is not a finished attack, despite its chest clearance.

These later trials explicitly test a 45-degree wrist-axis cap, rather than
the former 35-degree cap. They do not pass the older wrist gate and must not
be presented as anatomically certified. Socket separation remains zero;
blade-relative contact errors are below .000008. No arm lengths or mesh
proportions are changed. Cloth remains hidden; recovery and in-game QA are
not covered. v15 adds helmet capsule penalties but trades the head problem
for Right chest penetration -.20052 and an elbow step .19814; reject it.
Continue using independent evaluated-skin and helmet checks, not only the
fitter's approximate clearance. Audit both arms even when feedback names one.

v16 lowers the lift to .2, but both forearms enter the torso hull (Left
-.06066, Right -.17253); reject it. v17's -.4 outward arc loses Left reach
at 46.75 and saves no scene. Subsequent tests shorten the outward arc so it
has faded by frame 49, rather than carrying it through the whole thrust.

Review export: `hospitaller-right-shared-hold-v18.blend`, with a -.25
outward arc over the same short window as the lift. Shared-hold drift is
zero to floating-point tolerance and the low sword endpoint error is zero.
Rebuild settings: HOLD_BODY_YAW=-30, HOLD_BODY_DRIVE=25, HOLD_BODY_FADE=10,
HOLD_HILT_LIFT=.5, HOLD_HILT_FORWARD=.4, HOLD_HILT_LATE_FORWARD=.2,
HOLD_HILT_SIDE=-.25, HOLD_ROLL_STEP=5, HOLD_SKIN=1, HOLD_HEAD_CLEAR=1,
HOLD_WRIST_CAP=45, HOLD_HARD_CLEAR=0, HOLD_HAND_FLOW_WEIGHT=8000.
Torso centerline minimum +.01447; actual forearm plane minima Left +.03415,
Right +.10219 with zero inside vertex samples. Left flow passes its screen:
upper step 5.66 degrees, acceleration .02712, late .00331. Left helmet skin
minimum +.11197, zero crossings. The original isolated elbow settling during
the raised hold is eliminated.

v18 is still a DIAGNOSTIC, not a finished attack. Right flow fails at .10158
(late .03739), and Right helmet skin-edge minimum -.07251 with 352 sampled
crossings near frames 44-46.75. The fitter flags unavailable combined-clear
candidates at 46.25 and 46.5; adding a head penalty cannot create anatomical
space where the selected weapon/body path lacks it. The 45-degree wrist
screening cap is still experimental. No older approved scene is replaced.
Export names explicitly say REVIEW:
`Downloads/Hospitaller_Right_Shoulder_Stab_REVIEW_v18.gif` and
`Downloads/Hospitaller_Right_Shoulder_Stab_REVIEW_MultiAngle_v18.gif`.

## Right-Shoulder Raised-To-Low Thrust Investigation

The user approved the left raised-to-low direction and requested the right
shoulder equivalent. Existing accepted scenes are not overwritten. These
trials are not installed, and cloak/mantle remain hidden for motion review.

Important source correction: the old right guard in
`hospitaller-shoulder-led-cut-v2` has wrist-axis bends of 79.45/71.12 degrees
before its cut. It must not be treated as a calibrated 35-degree preparation.
The new `inspect_hospitaller_guard_source.py` makes this distinction visible.
Refitting that guard keeps sockets and contacts, but does not by itself make
the high-to-low transition human or collision-free. Its old foot tilt was
25.8 degrees; the flat-foot refit removes that tilt.

Rejected direct transitions (`hospitaller-right-guard-low-thrust-v1` through
`v11`) either lose reach under the 35-degree cap or change elbow branches.
Completed v4 and v8 are rejected: torso proxy penetration -.207/-.286,
quarter-frame elbow steps .598/.609, and large arm rotation changes. Raising
the allowed corrective-roll speed can make a scene bake without fixing the
motion. Moving the hilt behind the shoulder or adding torso retreat did not
reliably solve this. Do not export these as finished attacks.

Opposite-side reconstruction uses the approved left v10 sword/body motion,
reflecting trajectories without mirroring the character mesh. Arm rotations
are reconstructed, and each hand retains its own axial/radial grip distance;
the right hand remains nearest the guard. The original ready pose blends
into this reference over frames 1-20. Feet use opposite source targets with
their own flat-foot orientation. The lower finish is the reflected endpoint
`(-.12,-1.28,2.96)`, with the same height and forward reach as the left stab.

Reconstruction failures: directly reflecting the other hand's full world
orientation fails Right reach at 48.25 (v2/v3); preserving the same hand's
sword-local orientation fails Left reach at 38.5 (v4). Reflected motion
deltas applied to each hand's own ready basis bake (v1/v5), but still fail
torso clearance: -.19981 at frame 41.75, Left. Increasing flow/guide weights
does not remove this geometric collision. v5 elbow step .13525 also exceeds
the .10 screen. Delaying the body turn and adding a .45 forward arc (v6)
fails Right reach at frame 45. These are diagnostics, not approved results.

The gentler descent v7 fails Right reach at 45.75. Keeping each hand's own
sword-local grip while preserving blade roll (v8/v9) instead loses Right
reach during the initial lift (17.5/18.25). A mixed grip and delayed prep
body turn (v10) fails at 19.25; adding an earlier right forearm turn (v11)
fails at 20.25. These failures occur before any scene is saved. They are
not usable animation versions. v12's wider corrective-roll search gets
through the lift but fails Right reach at 44.75, including the unrestricted
roll search. v13 combines that lift with a slower high-to-low descent, but
still fails Right reach at frame 45, including the unrestricted roll search.
Neither scene is saved. Successfully baking alone must not be mistaken
for a clean movement.

Independent v5 diagnostics: trajectory error .0000032, root error zero,
hand axial drift .0000016, held finish drift .0000015, right-hand grip
order retained. Wrist-axis maximum 35.0002, socket separation zero, flat
sole error .3605 degrees. Right helmet screen FAILS: minimum skin/edge
clearance -.04795 at 22.75 with 312 sampled surface crossings; Left screen
has zero crossings and positive skin/edge clearance .14466. Flow FAILS:
Right acceleration .11426 at 43.5 and late .06639 at 55.5; Left .05717
at 46.25 (late .00324 passes). Diagnostic exports must explicitly flag
chest/head intersections and rough arm motion. No anatomical, cloth,
recovery, in-game, or all-tests-passing claim is justified.

Exported v5 solely for visual diagnosis, not as the current approved attack:
`Downloads/Hospitaller_Right_Shoulder_Stab_DIAGNOSTIC_v5.gif` and
`Downloads/Hospitaller_Right_Shoulder_Stab_DIAGNOSTIC_MultiAngle_v5.gif`.
Both include frames 1-96 with a held low finish and no recovery. Character
proportions, sword size, source texture/mesh, and accepted left v10 are
unchanged. Remaining work is the right preparation/arm path, not merely
polish or a successful trajectory audit. Do not migrate/install this draft.

Added controls are opt-in and preserve the earlier recipes. The geometry
audit now records the worst torso frame and side. The independent mirrored
trajectory audit checks declared body timing/weapon arcs, held finish, and
grip order; it does not certify anatomy. A passing grip/trajectory test must
not conceal failed torso, helmet, or temporal-flow screens.

## Raised Guard Into Original Low Thrust

The user requested that the raised stab descend and follow through on the
original lower line, rather than stop at the higher, leftward v4 endpoint.
The new v10 preserves the left diagonal's full 1-38 preparation. Frames
38-56 descend into the old `hospitaller-thrust-v4` weapon and body finish:
hilt `(.12,-1.28,2.96)`, tip `(.12,-4.22146,3.06295)`, root `(0,-.28,-.16)`.
Both sword aim and blade-edge orientation match the old finish. Body turn
returns toward that lower thrust pose, rather than staying in the high guard.
The prior diagonal scenes, high stab, and low thrust scene remain untouched.

Reproduce with `tools/animate_hospitaller_thrust_trial.py`:

```text
THRUST_PREFIX=hospitaller-left-guard-low-thrust-v10
THRUST_GUARD_SOURCE=hospitaller-left-tucked-swing-v10
THRUST_GUARD_FRAME=38
THRUST_GUARD_TIP_DIP=0
THRUST_GUARD_SIDE_ARC=.4
THRUST_GUARD_FORWARD_ARC=0
THRUST_GUARD_HEIGHT_ARC=-.2
THRUST_GUARD_ROOT_LEAD=-.45
THRUST_GUARD_ROOT_FADE=.25,.65
THRUST_GUARD_LOWER_POWER=.4
THRUST_GUARD_BODY_POWER=1
THRUST_GUARD_FINISH_SHIFT=0,0,0
THRUST_GUARD_FINISH_BODY_SHARE=0
THRUST_GUARD_FINISH_ROOT_SHIFT=0,0,0
THRUST_GUARD_FINISH_GRIP_SHARE=1
THRUST_GUARD_FINISH_ROLL_SHARE=1
THRUST_GUARD_ELBOW_WEIGHT=3000
THRUST_GUARD_ROLL_WEIGHT=.2
THRUST_GUARD_ROLL_STEP=4
THRUST_GUARD_RETURN=0
```

The hands' blade-local orientation and radial contacts transition together
toward the old low grip. Actual axial and radial handle coordinates remain
fixed; this is not independent sword movement. The stronger elbow guide and
roll penalty prevent the fitter from settling into the high sideways elbow
branch. A soft 18-143-degree elbow penalty applies only when a finish-grip
transition is requested, leaving the previous guard recipe unchanged.
The torso stays back briefly during the early descent, then advances into
the old finish. Its extra retreat fades over drive weights .25-.65. Foot
advances/lifts follow the preceding raised-stab trial; the sword size,
source meshes, textures, and hidden cloak/mantle are unchanged.

Process lessons from this iteration:

- Straight high-to-low interpolation still made the left contact unreachable.
  A short curved descent is necessary with the calibrated wrist cap.
- A fixed raised grip and fixed raised torso cannot simply be carried into
  the old lower finish. For this request, the old edge orientation is an
  intentional target; transition hand-local orientation with the weapon.
- Reach screening alone missed large elbow branch changes in v3/v7. The
  temporal fit and independent flow audit remain necessary.
- A temporary -15-degree tip rotation improved reach but lifted the point
  midway. The retained version has no extra tip rotation.
- Increasing backward torso travel for the entire drive made the left
  contact unreachable late in v9. Fade the early retreat before full extension.
- An aggressive elbow guide reduces the sideways elbow but does not prove
  flow or chest clearance. Measure both after fitting.

Quarter-frame verification for v10: source position error .0000053,
weapon endpoint error .0000021, blade rotation error zero, body rotation
error zero, root error zero. Held weapon drift is below .0000014. Handle
errors are below .00001, socket separation zero, wrist-axis bend 35.0003,
elbow bend 65.9-143.0, maximum elbow step .0806, hand step 7.21 degrees,
sole-angle error .361 degrees. Both independent helmet skin/edge/hull
screens pass with zero surface crossings; minimum edge clearance is .0402
Right and .00660 Left.

Remaining review limits: torso-centerline clearance is positive .00140,
but below the .01 safety buffer. Strict global flow gates still fail:
Right acceleration .03882 at 43.75 and Left .03219 at 44.75 versus .032.
Both late-drive acceleration gates pass (.00127/.00221 versus .008), and
local hinge changes remain zero. This is not an all-tests-passing or final
attack. Frames 57-96 hold the lower finish; recovery is not included and
the GIF jumps back to ready when it loops. No cloth or in-game QA is claimed.

Render five 96-frame views and export
`Hospitaller_Raised_To_Low_Stab_v10.gif` and
`Hospitaller_Raised_To_Low_Stab_MultiAngle_v10.gif` to Downloads. Keep the
earlier exported high stab for comparison. No game launch or installation.

## Raised-Guard Thrust Direction Test

The user reconsidered the low-guard thrust and suggested deriving stabs from
the raised diagonal preparations. The first exported alternative uses the
left v10 preparation, preserving its complete 1-38 motion. The right guard
is not ready: the old following-gaze preparation has actual wrist-axis bends
79.5/71.1 degrees at 34 and cannot be treated as a calibrated 35-degree source.
The accepted diagonal cuts and previous low thrust remain unchanged.

`tools/animate_hospitaller_thrust_trial.py` has an optional guard-source mode.
It captures source world poses before rebuilding, tracks handle contact
axial/radial coordinates separately from fist orientation, preserves the
guard's blade-edge roll, and changes only aim for the point-led drive.
Correction roll is bounded to 4 degrees per quarter frame. The 35-degree cap
has only a 0.0002-degree numerical tolerance, matching the earlier source
tolerance. The cloth stays hidden and the original sword size is unchanged.

Reproduce the retained left v4 with:

```text
THRUST_PREFIX=hospitaller-left-guard-thrust-v4
THRUST_GUARD_SOURCE=hospitaller-left-tucked-swing-v10
THRUST_GUARD_FRAME=38
THRUST_GUARD_TIP_DIP=0
THRUST_GUARD_LOWER_POWER=1
THRUST_GUARD_BODY_POWER=1
THRUST_GUARD_FINISH_SHIFT=.88,.38,.54
THRUST_GUARD_FINISH_BODY_SHARE=1
THRUST_GUARD_FINISH_ROOT_SHIFT=0,-.40,-.10
THRUST_GUARD_RETURN=0
```

Other optional arc parameters remain zero. The hilt finishes at
`(1.0,-.90,3.50)` rather than the old `(.12,-1.28,2.96)`: higher and farther
to the actor's left, not an exact match to the requested low finish. The
root advances from `.30` to `-.68` in Y and ends at Z `-.26`. Both feet step
forward from the preparation, with short lift envelopes; the native target
finish receives another .65 forward for Right and .30 for Left. Frames 57-96
hold the finish for direction review. There is no recovery in this export;
the GIF restarts at the ready pose. Guard-return mode remains experimental,
not an approved reusable attack loop.

Rejected approaches and process lessons:

- A straight high-to-low hilt interpolation passed too close to a shoulder.
  Globally reachable poses do not imply a continuous, body-clear path.
- Interpolating the old low thrust's blade roll into the raised guard rotated
  the edge unnecessarily and forced large compensating grip changes. Do not
  transfer an entire weapon quaternion when only its aim is needed.
- Fist orientation is not interchangeable with handle contact orientation.
  Preserve the source hand orientation and model its actual radial contact;
  otherwise a seemingly rigid grip can acquire axial drift.
- Old foot-target rotations can differ from the evaluated foot pose when the
  source IK did not use rotation. Capture the evaluated orientation before
  enabling rotation, and check leg reach when increasing forward root travel.
- Returning directly to ready caused torso clipping. A reverse-path attempt
  also showed a discontinuity when the fitter kept settling during the held
  finish. Hold a captured pose instead of repeatedly optimizing that hold.
- Vertex-based helmet guidance is only an estimate. Require the independent
  evaluated vertex/edge/hull screen; v1/v2 had substantial forearm/helmet
  intersections despite acceptable wrist angles. V3/v4 reduced, but did not
  eliminate, this issue. Ramping the clearance guide avoids a first-frame
  correction when the copied preparation already has a small clearance.

`tools/scan_hospitaller_guard_thrust_path.py` is an optional geometric search,
not collision or temporal approval. `tools/audit_hospitaller_guard_thrust.py`
verifies copied preparation, declared modified finish, and held weapon pose.
Reference matching passes; source position error is below .000006. The held
weapon has drift below .000003. Contact errors are below .00001, sockets zero,
wrist-axis bend 35.0002, elbow bend 68.3-123.3, torso-centerline clearance
.0167, elbow quarter-step .0603, hand quarter-angle 5.67, and sole error .372
degrees. The usual ready-closure audit is intentionally not satisfied by a
forward-only held finish. Do not claim that all geometric tests pass.

Right arm flow passes (global acceleration .00971); Left still fails its
strict global acceleration gate (.03774 at 49.5 versus .032). Both local
hinge changes remain zero and both late-drive acceleration checks pass.
Right helmet skin/edge/hull screening passes with zero crossings.
The independent left helmet screen still fails: skin/edge penetration
approximately .0274 units, with surface crossings. This is an unfinished
direction test, not a certified pose, completed attack, or game-installed
animation. Review its multi-angle motion before pursuing a second guard or
lowering the finish further. Older diagnostic v1-v3 scenes remain available.
Export `Hospitaller_Raised_Guard_Stab_v4.gif` and
`Hospitaller_Raised_Guard_Stab_MultiAngle_v4.gif` to Downloads.

## Farther Thrust Recoil (Version 4)

The user accepted the v10 diagonal cut; keep that scene unchanged. Only the
thrust receives further recoil. V4 uses the v3 recipe below except
`THRUST_BACK_STEP=1.15`, `THRUST_LOAD_RETREAT=.65`, and
`THRUST_PREFIX=hospitaller-thrust-v4`. The backward root shift increases
from .38 to .65 and the left-foot retreat from .90 to 1.15. The sword moves
back with the body; its chamber relative to the body, turn, crouch, ready,
timing, and final forward extension remain unchanged. Loaded-to-extended
root travel is now .93 rather than .66 units.

Rejected: step 1.20, root retreat .65, lean -12, and local chamber
`.55,-.10,2.95`. Pulling the hands farther inward in addition to moving the
body back caused torso-centerline clearance -0.0279 and an elbow step .0966.
Preserved as `hospitaller-thrust-overdraw-rejected.blend`. Restore the v3
chamber and lean instead of forcing the grip through the torso.

The retained `hospitaller-thrust-recoil-trial.blend` was copied to v4 after
quarter-frame geometry, both arm-flow, and both helmet screens passed.
Contact errors remain below .000004, socket separation zero, maximum wrist
axis bend 35.0 degrees, torso-centerline clearance .0959, maximum elbow step
.0477, and maximum hand turn 5.19 degrees. Ready closure is unchanged;
maximum sole-angle error .361 degrees. No helmet surface crossings. Right
arm global elbow acceleration .0148 and left .00205 pass the existing flow
limits. These are preview screens, not anatomical or in-game certification.

Before/after chamber views were reviewed from side, threequarter, and rear.
The cloak and mantle remain hidden. Export five 96-frame view sequences and
`Hospitaller_Thrust_v4.gif` / `Hospitaller_Thrust_MultiAngle_v4.gif` to Downloads.
Older versions remain available for comparison.

## Downward Elbow Guide (Version 10)

The user's visual review caught upward elbows despite passing socket, grip,
and calibrated-hinge tests. A constant hinge axis does not guarantee a
convincing elbow direction. Add explicit posture measurement and multi-angle
review rather than treating the rig-continuity tests as a pose approval.

The retained scene is `hospitaller-left-tucked-swing-v10.blend`. The pommel
grip driver now accepts `ELBOW_TUCK=1`, `ELBOW_SIDE`, and `ELBOW_SOURCE`.
It preserves the source hand/grip relationship, fits a lower and narrower
elbow goal during 46-74, and opens the guide only during 66-74. Quarter-frame
contact roll is limited to 2 degrees with a smooth return envelope. The
existing body, weapon trajectory, ready/preparation poses, feet, and hidden
cloth are unchanged. Left hand contact remains at the lower grip.

Reproduce in two passes from v9: first Left into an intermediate scene, then
Right from that intermediate into v10. Use `ELBOW_FLOW=12000` and
`ELBOW_GUIDE=750` on both passes. The retained intermediate is
`hospitaller-left-tucked-flow-left-trial.blend`; the combined balance trial
is `hospitaller-left-tucked-flow-trial.blend`, copied to the review v10 scene.
The stronger guide (1500, flow 4000) and unconstrained-roll attempts remain
rejected trials: the former sharpened acceleration, the latter introduced
a 17-degree hand turn. A 0.0002-degree wrist-limit numerical tolerance avoids
rejecting the pre-existing source grasp due to floating-point roundoff; the
screening threshold is unchanged.

`tools/audit_hospitaller_elbow_posture.py` records posture alongside continuity.
During frames 58-65, mean left elbow height relative to its shoulder changes
from +0.314 to -0.244 units; the right changes from +0.120 to -0.002. The
right elbow's mean outward offset opens late from -0.053 during the cut to
0.373 during 68-74. The left remains closer to the body during follow-through;
the guide's desired width is not a claim that both elbows achieve the same
actual width. These are scene-specific comparison measurements, not anatomy
limits or a certification of the silhouette.

Grip, sockets, wrist-axis cap, ready closure, torso-centerline and both helmet
skin/edge screens pass. No helmet crossings are detected. Hand turns remain
below 8.94 degrees per quarter frame. Strict flow screens still fail: right
cut acceleration 0.0388 at 62.25 and left 0.0188 at 61.25 versus 0.008.
Both hinge-axis changes remain zero. This is a posture review iteration,
not a finished or fully smoothed attack. Do not claim all motion tests pass.

## Longer Thrust Windup (Version 3)

The user requested a deeper crouch, farther backward step, and more shoulder
and hip turn. The v3 thrust keeps the ready pose, fixed grasp, and forward
extension, but uses these reproducible environment settings on the thrust
driver: `THRUST_BACK_STEP=.90`, `THRUST_LOAD_RETREAT=.38`,
`THRUST_CROUCH=.30`, `THRUST_HIP_SHARE=.85`, `THRUST_BODY_TURN=60`,
`THRUST_LOAD_LEAN=-8`, `THRUST_PREP=.55,-.35,2.95`, and
`THRUST_PREFIX=hospitaller-thrust-v3`. These replace the v2 retreat of .48,
root loading retreat .20, crouch .08, chest correction 40 degrees and hip
correction 20 degrees. V3's hip correction is 51 degrees, with chest 60.
They are world-space corrections relative to the ready pose, not anatomical
joint-angle claims. During the drive, the root advances .66 units from its
loaded position and the right foot steps forward .62.

Quarter-frame thrust geometry and both arm flow/helmet screens pass. Maximum
wrist-axis bend is 35.0 degrees, elbow bend 65.9-123.0, contact error below
0.000004, torso-centerline clearance 0.0821, hand turn 4.75 degrees, exact
ready closure and sole-angle error zero. The cloak and mantle remain hidden.
This remains a user-review trial, not a game-installed animation.

Both versions retain five 96-frame view sequences. Downloads previews are
`Hospitaller_Left_Diagonal_Attack_MultiAngle_v10.gif` and
`Hospitaller_Thrust_MultiAngle_v3.gif` with their single-angle counterparts.
Older versions remain available for comparison.

## Closed Lower Left Grip (Version 9)

The user superseded the earlier open-palm blade-support request: during the
left-diagonal preparation, the left hand should hold the lower handle toward
the pommel. `tools/refine_hospitaller_left_pommel_grip.py` starts from v8,
leaving its body, right arm, sword trajectory, feet, and hidden cloth intact.
The left hand uses its approved ready-pose axial/radial handle contact and
closed finger pose, with grip roll about the sword axis. The upper arm uses
a ready-calibrated hinge plane rather than a shortest-arc roll.

Quarter-frame geometry screening passes: left axial/radial contact errors
below 0.000005, closed-finger error zero, socket separation zero, wrist-axis
bend at most 35.0001 degrees, left torso centerline clearance 0.0479, and exact
ready-pose closure. Both arm skin/edge/helmet screens pass with zero crossings;
minimum left skin-edge clearance is 0.0066 (right 0.0356).

The first low-continuity fitting trial produced a 0.84-unit elbow branch snap
and torso penetration near frame 44.5. Stronger velocity/acceleration and
collision costs fixed the lift, but keeping those costs through recovery
left an elbow snap at frame 92. Easing the continuity costs out during
74-88 lets the exact ready-pose goal take over. The final left-arm flow screen
passes: upper-arm quarter-frame rotation 9.74 degrees, hinge-axis change zero,
lift acceleration 0.0179, and cut acceleration 0.00794. The original right
arm's late-cut acceleration warning remains; do not claim the entire
animation is finished or anatomically certified.

Set `LEFT_ATTACK_PREFIX=hospitaller-left-pommel-grip-v9` for render and audit.
The geometry audit switches from open-palm assertions to independent lower
handle contact and closed-finger assertions for this scene. Helmet and flow
audits accept `HELMET_SIDE=Left` and `ARM_FLOW_SIDE=Left`; defaults preserve
the existing right-arm audits. Package with `-Prefix
hospitaller-left-pommel-grip-v9`. Both Downloads GIFs have the usual v9 names.

## Rebuilt Thrust Trial (Version 2)

The old `hospitaller-140pct-thrust.blend` was an unfinished first pass, not an
accepted combat cycle. It used the right leg for the backward setup step and
predated the calibrated hinge/contact screens. It remains preserved.

`tools/animate_hospitaller_thrust_trial.py` rebuilds the action from the same
approved 140-percent ready sword pose as the diagonals. The left foot steps
back 0.48 units during 10-34, while the hips and shoulders turn into the
left-side chamber (40-degree chest correction, smaller hip and head shares).
At 38-56 the right foot advances 0.62 units, the root drives forward 0.48
units relative to the loaded pose, and the chest unwinds into the thrust.
The blade points nearly horizontally forward; recovery occupies 66-92.
Both hands keep their ready-calibrated axial/radial handle contacts with
closed fingers, independent grip rolls, and calibrated elbow hinge planes.
The foot targets preserve the approved sole orientations. Cloth stays hidden.

The first high, tightly drawn chamber (0.38,-0.30,3.15 before root offset)
could not maintain the left wrist-axis cap at frame 31.25. Searching the
whole contact-roll range did not fix the actual geometric conflict. Lowering
and bringing the chamber slightly forward to (0.45,-0.50,2.95) resolved it;
the tested extension is (0.12,-1.00,3.12). Do not loosen joint bounds to make
an unreachable hand path pass.

The saved scene is `out/hospitaller-trial/hospitaller-thrust-v2.blend`.
`tools/audit_hospitaller_thrust.py` with `THRUST_ENFORCE=1` passes quarter-frame
screens: socket separation zero, handle errors below 0.000004, maximum wrist
axis bend 35.0 degrees, elbow bend 64.7-121.0 degrees, torso centerline
clearance 0.0950, elbow step 0.0304, hand rotation step 3.04 degrees, exact
ready closure, and sole orientation error zero. Both arm flow and helmet
screens also pass (zero helmet surface crossings). These are geometric
screens, not anatomical, whole-body skin, cloth, or in-game certification.
The motion and silhouette still require user approval.

Render with `LEFT_ATTACK_PREFIX=hospitaller-thrust-v2` using the saved-scene
renderer. Package with `-Prefix hospitaller-thrust-v2 -Name Hospitaller_Thrust`
so the Downloads files cannot overwrite an earlier diagonal preview.

## Smaller Right Elbow Profile (Version 8)

The user accepted the improved helmet clearance but requested a smaller right
elbow profile. `tools/refine_hospitaller_right_elbow_clearance.py` opens the
unchanged v7 scene, captures every quarter-frame pose before editing, and
rotates the upper arm and forearm together about the shoulder-to-wrist axis.
The hand world orientation and sword stay fixed. The correction is at most
6 degrees, with up to 0.0322 units of inward elbow movement.

The smooth correction enters at frames 28-40 and leaves at 40-44, then returns
at 47-50 and leaves at 54-60. Frames 45-46.5 already use the available wrist
axis bend, so they stay unchanged. A continuous plateau with per-frame wrist
clamping was rejected: it added a twitch near 45 and a pole-direction reversal
near 63. The accepted correction is zero before that late-cut reversal.

Rebuild with the new driver, then set `LEFT_ATTACK_PREFIX` to
`hospitaller-left-palm-attack-v8` for the geometry, helmet, flow, and render
scripts. Package with `tools/package_hospitaller_left_attack.ps1 -Prefix
hospitaller-left-palm-attack-v8`. All 96 frames remain in each of five views;
only frames 29-59 require rerendering, since the rest are unchanged v7 poses.

Geometry checks pass: socket separation zero, grip error below 0.000012,
maximum wrist bend 35.0001 degrees, torso centerline clearance 0.0263, and
exact ready closure. The helmet skin-edge clearance is 0.0356 with zero
surface crossings. Hinge-axis change remains zero. The pre-existing late-cut
acceleration warning at 62.25 remains 0.0302; this is not a finished animation
or cloth/in-game collision certification. The cloak and mantle remain hidden.

## Helmet Clearance Revision (Version 7)

The user's next review caught the right arm passing through the helmet during
the raised transition. Version 6's grip and chest tests did not include helmet
surface clearance. Version 7 preserves version 6 and the accepted right attack.
No mesh, helmet size, texture, cloth, or game installation has been altered.

The retained body/arm bake is
`out/hospitaller-trial/hospitaller-left-lean-flow-clearance-trial.blend`.
It takes the shared hilt forward during the lift, brings it inward slightly,
unwinds the torso/shoulders earlier (50-degree extra chest turn, smaller hip
share), and adds a 16-degree loading lean. The earlier preparation routes the
hands around the helmet. The left palm's transition back to the handle fits
its grip roll instead of accepting an excessive wrist bend. The right upper
arm retains its calibrated elbow hinge plane. Source ready/held-guard poses
and exact hand-to-handle axial/radial contact remain intact.

The final driver is `tools/adjust_hospitaller_raised_head_clearance.py`, not
the experimental mesh fitter. It opens that retained bake and adds a
24-degree neck adjustment and 14-degree head adjustment during the lift,
with smooth entry at frames 38-46 and release at frames 50-64. This gives
the raised upper sleeve clearance without changing the retained weapon or
arm trajectory. These are world-space correction controls, not claims about
human joint range. Use the following tested sequence under Blender:

1. Run `tools/adjust_hospitaller_raised_head_clearance.py` with default settings.
2. Run `tools/audit_hospitaller_left_attack.py` and
   `tools/audit_hospitaller_helmet_clearance.py` (`HELMET_ENFORCE=1`).
3. Render `tools/render_hospitaller_left_attack_preview.py` and package
   `tools/package_hospitaller_left_attack.ps1`.

The helmet audit evaluates 157 dominant right-arm/forearm/hand skin vertices,
297 connecting edges, and 140 skin polygons against an evaluated convex
helmet hull every quarter frame. It checks edge clearance and ray crossings
in both directions, not just vertex positions or hand targets. Version 7
has zero detected surface crossings, minimum sampled skin-edge clearance
0.0266, skin-vertex clearance 0.0366, and capsule clearance 0.0311 units.
The old version 6 is rejected by the new screen. This remains a convex-hull
screen of the selected skin region, not cloth or in-game collision QA.

The usual geometry audit passes: socket separation zero, right grip error
below 0.000012, maximum wrist-axis bend 35.0001 degrees, maximum quarter-frame
elbow travel 0.0640, maximum hand turn 5.98 degrees, and exact ready-pose
closure. Right/left torso centerline clearances are 0.0360 and 0.0754.
However, the stricter motion-flow audit still flags late-cut acceleration
at frame 62.25 (0.0302 versus the 0.008 cut threshold). Do not report all
motion checks passing or call this animation finished. The hinge-axis twist
remains zero; the late-cut timing/pole smoothing needs another review.

Rejected approaches and process lessons:

- Translating the hilt alone exceeded useful reach and compression moved it
  back toward the helmet. Turning the chest into the step earlier was needed
  to avoid pulling the left upper arm through the torso.
- Moving the hilt too low fixed the right side but forced a left wrist bend
  over 41 degrees. That trial was rejected.
- Dense capsule proxies overestimated some upper-sleeve thickness, but a
  vertex-only skin test also missed a real intersection inside mesh edges.
  Actual edges and reverse hull/skin ray checks must accompany vertex checks.
- Aggressive constant-velocity penalties created drift and a large recovery
  snap. A shared-hilt blur also introduced a pole branch switch and chest
  penetration. Neither failed result is used for version 7.
- The old nearest-face-normal sign test could misclassify exterior points
  tangent to a hull edge. Hull half-spaces now determine containment; the
  existing version 6 geometry audit still passes this corrected calculation.

`tools/animate_hospitaller_left_palm_attack.py` is retained as an experimental
body/arm fitter, with a non-versioned experimental output default so it cannot
overwrite the delivered v7 preview accidentally. Its `LEFT_ATTACK_REUSE_BAKE`
option allows fast fitting experiments on saved body poses. The mesh-aware
and high-momentum experiments are not approved replacements for the retained
body bake. The final saved v7 scene and its driver are the review reference.

Downloads copies are `Hospitaller_Left_Diagonal_Attack_v7.gif` and
`Hospitaller_Left_Diagonal_Attack_MultiAngle_v7.gif`; all five 96-frame view
sequences are retained beside the Blender scene. The cloak and mantle stay
hidden until body animation review is complete.

## Right Elbow Flow Revision (Version 6)

Version 5 passed grip, socket, wrist-axis, and chest-centerline screens, but
the user correctly identified visible right-arm twisting and wiggle. Small
elbow travel does not establish stable skin deformation. The quarter-frame
diagnosis found a 23.32-degree upper-arm rotation at frame 55.5 and a
22.86-degree change of the elbow bend plane in upper-arm-local coordinates.
The upper-arm orientation used a shortest-arc direction alignment from a
moving shoulder reference. That alignment becomes poorly determined near
opposite directions and can spin the upper-arm roll without an elbow jump.
This is baked solver motion, not ragdoll or cloth physics.

The right upper arm now has a full orientation reconstructed from its
shoulder-elbow-wrist bend plane, calibrated to the approved ready pose.
This fixes its hinge axis rather than independently aiming the upper arm.
The coarse angle bins in elbow fitting are refined continuously. Merely
changing the hinge alignment removed the twist but left smaller contact-roll
oscillations, so that alone was not the complete correction.

A second pass smooths the right contact roll in weapon coordinates and its
elbow guide in chest coordinates, with a 1.5-frame Gaussian width during the
swing. The wrist is reconstructed from the handle contact, preserving the
axial offset and radial distance, and the arm is resolved on its exact reach
circle under the existing wrist and chest screens. Do not blur world-space
bone transforms: that would detach the grasp or change bone lengths.
The weapon/body/foot motion and left-palm sequence are unchanged; version 5
and the accepted right attack remain available for comparison.

`tools/audit_hospitaller_arm_flow.py` records quarter-frame joint rotations,
elbow acceleration, and local hinge-plane change. With `ARM_FLOW_ENFORCE=1`,
version 5 is rejected and version 6 passes. The measured right upper-arm
maximum quarter-frame rotation is now 10.39 degrees; local hinge-plane
change during the swing is below the report's angular resolution. Maximum
right-elbow second difference during the downward cut falls from 0.01469
to 0.00481 world units per quarter-frame squared. These are continuity
regression thresholds, not researched human anatomical limits.

The existing geometry audit also passes: socket separation is zero, maximum
wrist-axis angle remains 35.0001 degrees, right handle-contact errors stay
below 0.000013 units, and right/left torso centerline clearances are 0.0360
and 0.0217. Exact ready-pose closure, open-palm support, flat soles, chest
turn, and left-hand draw-back remain intact. Mesh-surface collision, full
anatomical validation, restored cloth physics, and game export are not certified.

Builder, saved-scene renderer, geometry audit, and GIF packager default to v6.
The 96-frame loop is rendered from all five views. Downloads copies are
`Hospitaller_Left_Diagonal_Attack_v6.gif` and
`Hospitaller_Left_Diagonal_Attack_MultiAngle_v6.gif`.

## Chest Clearance Revision (Version 5)

Version 5 responds to the visible right-arm/chest intersection and insufficient
left-hand draw-back in version 4. The older scene and its Downloads GIFs are
preserved. The previous grip/socket audit passed version 4 but did not detect
torso penetration; passing that audit was not evidence of collision clearance.

The preparation now adds 32 degrees of chest turn with a smaller accompanying
hip turn and partial head following. A forward right-clavicle motion lets the
upper arm cross in front of the chest. The shared weapon is drawn back by 0.22
world units during preparation, rather than moving the left hand off its contact.
The measured left-wrist draw-back at frame 38 is 0.2174 relative to version 4.
The added loading turn blends out into the existing opposite-direction cut.

The right-hand orientation uses the earlier static left-guard calibration.
Its interpolation happens in weapon-relative coordinates, with an angular
interpolation around the handle for its contact point. Interpolating between
changing world-space quaternion endpoints caused a shortest-path branch flip;
normalizing a linear blend of nearly opposite radial grip vectors also caused
an abrupt turn. Neither approach is retained. Contact-roll fitting has a
four-degree-per-quarter-frame rate bound. An excessively tight two-degree bound
could not reach the necessary grip orientation in time and forced the elbow
through a bad pole transition, so it was rejected.

The left fingers open early, but the palm approaches its blade contact over a
separate, longer interval. Immediate full support while the blade was still
upright forced the left forearm inward. The open palm can swivel within the
blade plane without losing its calibrated contact. Elbow goals use the chest
orientation, not the line between asymmetric clavicles.

`tools/hospitaller_torso_proxy.py` builds a convex screening hull from 67
torso-weighted vertices of the evaluated Body mesh. The arm solver and contact
roll fitter now use the same wrist-feasible elbow solution and penalize paths
through this hull. Turning the body alone left a bad grip orientation and did
not solve the intersection. Scoring an unconstrained elbow in the grip fitter
while using a constrained elbow in the final solver was also ineffective.

The updated quarter-frame audit passes version 5: socket separation is zero,
maximum wrist-axis bend is 35.0001 degrees, maximum elbow travel is 0.0982,
and maximum hand turn is 5.66 degrees per quarter frame. Minimum centerline
clearances from the torso hull are 0.0365 for the right arm and 0.0212 for the
left arm over the complete loop. Version 4's right-arm centerline penetrated
the same proxy by 0.2593 in preparation. Regression checks now require positive
torso clearance, measurable left-hand draw-back, and the added chest turn,
as well as the previous grip, open-palm, foot, edge, and ready-pose checks.
This convex centerline screening is not a full arm-surface collision test or
an anatomical joint-limit certification. Front, side, opposite-side, and rear
renders remain necessary for visual review.

The version 5 Downloads copies are `Hospitaller_Left_Diagonal_Attack_v5.gif` and
`Hospitaller_Left_Diagonal_Attack_MultiAngle_v5.gif`. No game files, source
textures, accepted right attack, or cloth simulation have been changed.

## Continuous Left Palm-Supported Attack (Version 4)

`tools/animate_hospitaller_left_palm_attack.py` builds a separate 96-frame,
24-fps trial from the approved default ready pose. It opens the left fingers,
supports the blade near its base with the palm, and keeps the left elbow wide
for the forward-pointing preparation. The forward step accompanies the overhead
windmill; the hips, chest, shoulders, and partially following head move into the
opposite diagonal cut. Recovery returns exactly to the original ready pose.
The previous accepted right attack and static left preparation are unchanged.
The cloak and mantle remain hidden for arm-path inspection.

The left hand returns to the lower handle during the windmill. This is an
explicit proposed regrip, not a claim that a closed fist can support the blade
in the preparation. The blade's broad face and open palm have a calibrated
contact offset. The right hand can swivel around the handle to accommodate the
opposite-side preparation without independently moving the sword or changing
its axial/radial grip contact. The closed left grip rolls 45 degrees when it
returns to the handle; both original grips are restored during recovery.

Process refinements from the failed full-motion trials:

- A reflected weapon trajectory does not automatically make the original
  hand orientations physically compatible with the opposite shoulder.
- An unreachable hilt waypoint must translate the entire weapon rather than
  stretch the arm, displace the shoulder socket, or let the hands detach.
- Repeated soft reach compression moved the hilt too far. Apply it once,
  then use only a hard reach safeguard for the other hand.
- An indefinitely unwrapped elbow angle can clamp to the wrong side of the
  wrist-feasible arc and snap on recovery. Use actual contact and pole geometry.
- A wrist cap alone can force a fast elbow turn. Fit the contact roll as well,
  bias the pole toward its preceding position, and screen quarter-frame motion.
- Calibrate the open palm from finger roots. The old closed-fist target is
  not an appropriate palm contact reference.

`tools/audit_hospitaller_left_attack.py` samples every quarter frame. Version 4
passes with zero socket separation, right grip/handle errors below 0.000005
world units, maximum forearm-to-hand axis angle 35.0001 degrees, maximum
quarter-frame elbow travel 0.0727, maximum quarter-frame hand turn 8.94 degrees,
flat foot rotations, exact ready-pose closure, fully open preparation fingers,
and 0.53 units of outward left-elbow offset in the held preparation. The selected
cutting edge stays within 9.25 degrees of the transverse tip motion in the cut.
The 35-degree axis cap is a rig screening heuristic, not a measured anatomical
range or a substitute for separate wrist flexion, deviation, and forearm-roll
constraints. This is still a visual animation prototype, not a mesh-collision
certification, cloth test, gameplay timing approval, or installed game export.

Run the builder with `PREVIEW_VIEW=none` to save without rendering.
`tools/render_hospitaller_left_attack_preview.py` renders the saved scene
independently. It supports `PREVIEW_VIEW` and comma-separated `RENDER_FRAMES`
for targeted checks. The five views are front, three-quarter, side, opposite
three-quarter, and rear three-quarter. Do not judge shoulder clearance from
only the front view.
`tools/package_hospitaller_left_attack.ps1` checks the 96-frame count for each
view, builds the individual and four-angle GIFs, and places the three-quarter
and four-angle copies in Downloads as `Hospitaller_Left_Diagonal_Attack_v4.gif`
and `Hospitaller_Left_Diagonal_Attack_MultiAngle_v4.gif`.

Run `tools/inspect_3d_sources.py` in Blender to inspect candidate rigs. Run
`tools/make_hospitaller_trial_texture.py` with the local `.venv` Python first,
then `tools/render_hospitaller_trial.py` in Blender to regenerate the preview.
Run `tools/render_hospitaller_motion_trial.py` in Blender after that to render
the short root-sway and arm-pose collision check and its editable motion scene.
The original texture files in `out/source/` are never modified. The editable
scene is `out/hospitaller-trial/hospitaller-swordsman-trial.blend`.
The centered chest cross is projected in the trial material rather than
stamped onto the rotated tunic UV island, with a front-depth mask so moving
hands do not pick up the projection. Its projection is 5% larger than
the preceding 0.63-unit trial, with the same center. `hospitaller-chest.png` hides the
separate held sword and shield only to inspect the emblem; the equipped
`hospitaller-front.png` retains both props.
The separate `hospitaller-cape-trial.blend` keeps the no-cape version intact.
Its upper mantle pins four neckline rows, blends pin weight over the next
three, and simulates the remaining shoulder and lower rows. It has bending and
air damping but no wind, so it can flex without dropping off the arms. A white cross
sits on the wearer's left shoulder, with its UV proportions corrected for the
curved surface. Its projection is shifted farther outside and its width and
height are about 67% larger than the initial mantle trial. A separate
broad cape hangs behind the arms and flares
around the sides, leaving a front opening. Its upper section is pinned and its lower
section uses cloth physics so the width does not collapse in the standing pose.
The cape's upper back is tucked under the mantle and reaches the body contour
just below the mantle hem, avoiding a visible poke-through or gap.
Both cloth pieces share the tabard's color, roughness, metallic, and normal
maps through a clean black-cloth portion of the original texture atlas, with
reduced specular response so the new surfaces remain coal black under the trial
lights. The simulation is saved at frame 55.

The scabbard's flat lower end is tapered and beveled in the derived scene;
the original purchased mesh is unchanged. A hidden, rounded collision proxy
follows the scabbard, which is attached to the rig's hips. The cape uses a thin
rendered hem, looser bending, and enough length to drape over the sheath tip.
Its initial shape starts outside the collider, since an intersecting cloth
sheet can snag or pass through it. `hospitaller-cape-sway-preview.gif` has
105 frames of gentle side-to-side root motion, with the root stopped after
frame 57; the matching editable file is `hospitaller-cape-motion-trial.blend`.
The motion preview also exercises modest opposing upper-arm rotations. The
mantle's front hem was moved outward for arm clearance; the cape's upper
opening was moved behind the arm path. Both body and sheath collision friction
were reduced, and the breeze is now steady and very light. Cape self-collision
was disabled after it caused bunching around the sheath in the motion test.
The arms appear clear in this limited pose test, and the cape changes only
slightly over the final ten stationary frames. A broader arm-action test is
still needed before walk or attack action bakes or game sprite rendering.
Earlier motion trials exposed the sheath tip, so that clearance also needs
checking across full actions. A keyed wind fade caused a
Blender dependency-graph warning, and stronger damping worsened the bunching;
neither experiment was retained.
The original red cross and its antialiased outline are removed only in the
generated tunic texture with an expanded inpaint mask; the purchased atlas
remains unchanged.

## Norman sword candidate

`tools/render_hospitaller_sword_trial.py` loads the cape trial and fits the
latest downloaded `2-handed-norman-sword.zip` to the character's right hand.
The purchased mesh and textures are extracted under ignored `out/source/`.
At 3.6x its source scale, the grip and tip align with the old sword's hold and
reach. The four mesh parts are parented to the right-hand bone; the original
sword remains in the editable scene but is hidden. The supplied base color,
roughness, metallic, and normal maps are connected, with metallic response
reduced for the trial lighting. The fitted scene is
`out/hospitaller-trial/hospitaller-norman-sword-trial.blend`; full, side, and
detail renders sit beside it. This is the longsword proportion and attachment
trial. `tools/render_hospitaller_twohand_trial.py` makes a separate static
two-hand stance in `hospitaller-norman-twohand-trial.blend`, with both hands on
the grip and the shield hidden. Its front, side, three-quarter, and grip-detail
renders sit alongside the scene. The wrists are rolled independently and the
hand targets are spaced 0.40 world units apart along the hilt. The sword's
world pose is held fixed while the right wrist rotates, since it is parented
to that hand. `tools/render_hospitaller_longscale_trial.py` now defaults to
1.7x the fitted sword, saved in `hospitaller-norman-170pct-trial.blend` with
front, side, and grip close-up renders. The earlier 1.5x, 2x, and 2.4x
comparison scenes remain beside it. The 1.7x grip still needs evaluation in
motion. These scenes are static pose trials, not an action
animation or in-game replacement yet.

### Grip alignment reference

The original sword fits the right fist, and the original shield fits the left.
Keep those hand poses as attachment references for future weapons. The original
sword's blade axis in right-hand bone coordinates is approximately
`(0.9875, 0.1412, 0.0697)`; its hold point is
`(0.0764, 0.2582, 0.0716)`. `tools/inspect_hospitaller_grips.py` measures
these against the saved model. `tools/align_hospitaller_grip_trial.py` uses
them to align the 1.7x Norman sword to the right fist, sets the left-hand IK
target on the lower grip, corrects left wrist roll, and sets blade-face roll
independently. The aligned scene and front/side/close-up renders are saved as
`hospitaller-norman-170pct-grip-aligned.*` under `out/hospitaller-trial/`.
The aligned static pose has roughly 1.2 degrees of right palm-plane error and
zero left palm-plane error. It still needs motion and collision review.
`tools/rotate_hospitaller_guard_trial.py` makes separate rolls around the
aligned sword's grip axis. The current 60-degree positive turn points the
upper crossguard arm farther toward the torso; its scene is
`hospitaller-norman-170pct-guard-plus60.blend`. The 45-degree, 30-degree, and
negative-turn comparisons remain saved without replacing the aligned base
scene.

For this rig, locate a new weapon's actual grip center and axis in its mesh,
map the proven hold point and axis through the hand bone, then solve weapon
position, direction, and blade roll separately. Fit the second hand to the
resulting hilt and verify both hands from front, side, and oblique views; a
front render alone can conceal a hand-to-hilt offset. A hidden Blender object's
`matrix_world` may be unevaluated, so use the saved transform or a visible
evaluated mesh when measuring reference geometry.

### Sword-down idle endpoint

`tools/inspect_hospitaller_actions.py` confirms the downloaded Templar files
provide `Templar-Pose` and `Templar-A-Pose` as static rig poses, with no Blender
actions or NLA clips. `tools/scale_hospitaller_ready_trial.py` derives a 140%
sword from the 170% ready scene, scaling the four weapon parts about the proven
right-hand hold point and moving the left-hand target with the hilt.
`tools/render_hospitaller_pommel_idle_trial.py` builds the current ceremonial
rest pose from that 140% ready stance:
the sword is vertical directly in front of him, his right hand cups the pommel,
and his open left hand rests over the right. Both elbows bend while the hands
sit at upper-chest height. The tip meets the floor at approximately `z=0.006`.
The static scene is
`out/hospitaller-trial/hospitaller-140pct-vertical-idle-trial.blend`, with
front, side, and close-up hand renders. The earlier forward-leaning and
170% sword-down experiments remain saved for comparison.

`tools/animate_hospitaller_ready_to_idle.py` keys both hand targets, wrist and
finger rotations, and a right-hand-bone-parented sword pivot from the approved
ready stance at frame 55 to this rest pose at frame 95. It holds the final pose
through frame 105. Both hand targets reach outward at frame 75 so the hilt
clears the torso during the turn. The editable animation is
`out/hospitaller-trial/hospitaller-ready-to-140pct-vertical-idle.blend`; the
matching GIF is `hospitaller-ready-to-140pct-vertical-idle.gif`. Set
`FULL_PREVIEW=1` when running the script in Blender to render every other frame.
Experimental cloth mass, damping, friction, and held-mesh substitutions were
reverted after causing crumpling. This short trial uses the original cape and
mantle settings from the ready scene. Longer idle cloth behavior, hand contact,
cape/scabbard clearance, and full action coverage still need separate review
before game sprites are made.

### Reversible cloth treatment and first attack motions

`tools/test_hospitaller_cloth_smoothing.py` compares removable smoothing
modifiers after the cape and mantle cloth simulation. The balanced trial uses
factor `0.7`, four iterations, and a vertex group that leaves the pinned
neckline alone. Its editable scene is
`out/hospitaller-trial/hospitaller-cloth-smooth-balanced.blend`; the moving
comparison is `hospitaller-ready-to-rest-balanced-cloth.gif`. The modifier
reduces transverse crumples while retaining some lengthwise folds. It does not
correct the underlying cloth/collision setup, and the stronger test flattened
the drape too much. Cloth remains an open polish item.

`tools/animate_hospitaller_attacks.py` builds four separate 140% sword scenes:
`hospitaller-140pct-overhead-strike.blend`, `hospitaller-140pct-thrust.blend`,
`hospitaller-140pct-diagonal-from-right.blend`, and
`hospitaller-140pct-diagonal-from-left.blend`, all in `out/hospitaller-trial/`.
Each has a matching GIF preview. They start and finish in the approved battle
stance. Foot IK targets hold the planted foot while the root and spine move;
the other foot lifts into a backward setup step, then the leading foot steps
forward into the strike and lifts again for recovery. The cape and mantle
retain the balanced post-cloth modifier; set `CLOTH_SMOOTH=0` to regenerate
without it. A shared weapon pivot parents the two hand IK targets and sword
parts, preventing grip drift between keys.

The overhead windup is held at frames 34-40 with both hands above the helmet
and the blade pointing back over it. Frames 44 and 49 guide the point forward
before the body drops into the frame-56 cut, bringing the pommel toward the
left hip. The thrust draws the right arm back at frames 34-40, then steps and
extends at frame 54. Both diagonals point the blade toward the opponent from
beside the head at frames 34-40, cross forward at 48, and complete opposing
downward cuts at 54. `tools/render_hospitaller_attack_side_preview.py` also
renders side-view GIFs for the overhead and thrust, where the steps and blade
paths are easier to judge. The previous upper-body-only scenes and GIFs were
preserved with `-upperbody-v1` suffixes. These remain animation trials, not
final combat cycles or game sprite sheets. Finger contact, leg polish,
cape/body collision under larger motions, and impact timing still need review.

### Joint limits and grip audit

The attack scenes above are not approved combat animation. In particular, a
weapon pivot can make the sword and IK targets move together while the wrists
do not follow the hilt. A newer isolated trial in
`tools/animate_hospitaller_hand_driven_trial.py` leaves the sword attached to
the right hand and parents the left grip target to the sword. It avoids a
free-moving sword, but the original motion path still demands contorted joints.

Use joint ranges as pose-audit guardrails, not raw Blender Euler limits. The
[CDC normal-ROM study](https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html)
reports adult male (20-44) means of 168.8 degrees shoulder flexion, 144.6
elbow flexion, 76.9 forearm pronation, and 85.0 supination. A [healthy-wrist
study](https://pubmed.ncbi.nlm.nih.gov/24322647/) measured about 74 degrees
flexion, 71 extension, 20 radial deviation, and 34 ulnar deviation. These are
population measurements, not a prescription for this character or proof that
a particular compound sword pose is natural. Forearm roll belongs mainly to
forearm pronation/supination, not unconstrained wrist twist.

`tools/inspect_hospitaller_joint_axes.py` reports rig-local rotations and
world-space elbow bend for a selected Blender scene (`JOINT_SCENE` may override
its default). In this Mixamo-derived rig, forearm local Z is the dominant
elbow-bend axis, mirrored between arms; local Y runs roughly along the
forearm. These directions must be remapped for any different rig, including
the Varangian. The original hand-driven overhead reaches roughly 1.5 degrees
right-elbow bend at its apex and over 120 degrees of local right-hand Z at
midcut. The original hand-driven diagonal has roughly 1.4 degrees left-elbow
bend and 119 degrees local right-hand Z at the held preparation.

`tools/limit_hospitaller_joints_trial.py` keeps three rejected tests in
separate editable `.blend` files. Full IK bounds prevented the overhead right
grip from reaching its target by up to 1.50 m. A hinge-only limit kept the
elbow at or above about 14 degrees with at most 8 cm pre-cut grip error, but
the blade stayed upright instead of cutting. A softer wrist cap still missed
the target by 35 cm during the cut. None is a production correction: the hand
and weapon path must be re-authored inside a reachable joint envelope.

The current diagonal-*preparation only* scene is
`out/hospitaller-trial/hospitaller-hand-driven-diagonal-from-right-prep-trial.blend`.
Moving the hilt closer to the body and pitching the point upward brought both
elbows to about 73-79 degrees at frame 34 and both hands onto their grip
targets. A whole-clip audit found minimum elbow bend of 72.6/71.3 degrees
and maximum wrist *swing* of 79.2/80.9 degrees (right/left), with no
measurable grip-target separation at the reported precision. Raw local wrist
Z Euler magnitudes exceed 110 degrees, but those are not anatomical bend
angles under compound rotation. The wrist swing still sits near the measured
flexion/extension extremes. A soft wrist-limit test retained roughly the
same swing, doubled peak forearm twist to about 90/82 degrees, and missed a
grip target by 27.5 cm in transition, so it is also rejected.
`tools/scan_hospitaller_prep_blade_roll.py` tested rotations about the blade
axis using swing/twist measurements; no sampled roll improved both wrists
together. A follow-up geometry search in
`tools/scan_hospitaller_prep_geometry.py` found a flatter, farther-forward
guard. `tools/refine_hospitaller_diagonal_prep.py` saves both raised and
flatter variants as separate scenes. The current candidate is
`out/hospitaller-trial/hospitaller-diagonal-right-flatter-prep-trial.blend`:
the complete clip keeps right/left elbow bend above 61/71 degrees, wrist
swing below 69/67 degrees, forearm twist below 27/30 degrees, and both hands
on their grip targets at the reported precision. The blade still points a
little upward from the helmet, so its exact guard silhouette needs visual
approval. It is a preparation animation only, not a completed diagonal cut.
The overhead, thrust, and opposite diagonal still require separate retargeting
and the same whole-clip audit. Do not propagate this pose or these exact IK
bounds to the Varangian without first measuring its bone axes and rest pose.

The later reference image calls for a high hilt, the left elbow behind the
shoulder, upward-facing left knuckles, a torso turn and step, and a blade that
turns with the hands. The lower guard above did not match that silhouette.
`tools/build_hospitaller_high_guard.py`,
`tools/build_hospitaller_flat_high_guard.py`, and
`tools/build_hospitaller_continuous_high_guard.py` preserve separate trials
while adding IK elbow guides and raising the grip beside the helmet. The first
pole setup caused a forearm-twist flip during the lift. A fixed left-pole
orientation removed the flip, then
`tools/stage_hospitaller_high_guard_motion.py` staged elbow travel before
blade rotation. Its editable scene is
`out/hospitaller-trial/hospitaller-diagonal-right-staged-high-guard-trial.blend`;
its 21-frame side preview is the matching `.gif`. The sword remains parented
to the right-hand bone, and the left-hand IK target remains attached to the
hilt, so the blade cannot move independently of the grip.

The staged trial's whole-clip audit found right/left minimum elbow bend of
71.4/68.9 degrees, maximum wrist swing of 74.5/73.3 degrees, maximum forearm
twist of 56.4/75.1 degrees, and grip-target error below the displayed 1 mm
precision. The right foot makes the setup step and the hips/torso share a
small turn. The left elbow is behind its shoulder in the held pose. The
upward-facing knuckles are partly occluded by the other hand and helmet in
the rendered camera views, so that visual detail still needs review. This is
a preparation and recovery trial, not a completed cut or game-ready action.

For shoulder and arm inspection, `tools/preview_hospitaller_uncloaked.py`
creates a separate `hospitaller-diagonal-right-staged-uncloaked-preview.blend`
and front, three-quarter, side, and rear three-quarter frame sequences. It hides only
`Hospitaller back cape` and `Hospitaller shoulder mantle`; the dressed staged
scene and garment meshes remain untouched. This isolates the arm paths before
any further rig adjustment. The cloth must be restored and evaluated after the
body animation is approved.

The follow-up `tools/revise_hospitaller_cross_body_guard.py` keeps the cape
and mantle hidden in a separate `hospitaller-cross-body-rolled-grip-trial.blend`.
It turns Hips, Spine1, and Spine2 together, moves the left elbow guide so
the arm crosses in front of the chest, and ends with the blade pointing
forward and down. Both grip-target errors remain below the audit's displayed
1 mm precision; whole-clip minimum elbow bends are 67.7 degrees right and
67.4 degrees left. A stable right-elbow guide reduces maximum wrist swing
to 77.4 degrees right and 74.2 degrees left, but the right elbow still jumps
from a low to a high IK branch between frames 26 and 28. The forearm twist
changes from -62.1 to +58.4 degrees at those samples. An earlier-turn timing
trial moved the same branch change to frames 22-24, so it is not a fix. The
rolled-grip clip is for visual diagnosis only, not an approved animation;
the right arm needs a different transition/control solution before cloth or
game sprite rendering resumes.

`tools/revise_hospitaller_head_clearance.py` makes a separate uncloaked
`out/hospitaller-trial/hospitaller-head-forward-spaced-grip-trial.blend`.
It moves the two-handed grip slightly left, forward, and down to clear the
helmet, pitches the blade to nearly level, and counter-rotates the neck and
head so the helmet retains its ready-pose world orientation while the torso
turns. At the held guard, the sword tip is at Z 3.924 versus helmet-center
Z 3.98; the head-orientation residual is 0 degrees at all sampled frames.
The hand-bone-to-helmet-bounds clearance is 0.228 Blender units at frame 34
and at least 0.191 at the sampled transition frames. This is a coarse bone
clearance measure, not a glove-mesh collision test. Front, three-quarter,
and side close-up GIFs use the same name with their view suffixes. Whole-clip
grip-target error remains below the audit's displayed 1 mm precision, but
the existing right-elbow IK branch jump still occurs between frames 26 and
28, with forearm twist changing from -60.8 to +70.6 degrees. An earlier
farther-forward candidate straightened the right elbow and introduced grip
error, so it was rejected. This scene remains a visual trial, not an approved
attack animation or a game replacement.

`tools/revise_hospitaller_raised_guard.py` builds on that scene without
overwriting it. The new
`out/hospitaller-trial/hospitaller-raised-shoulder-guard-trial.blend` lifts
the grip by 0.12 Blender units, adds 5 degrees of upper-spine/shoulder turn,
and lowers the blade's forward pitch from +0.12 to +0.04, leaving the held
tip at Z 3.815. The head remains at its ready-pose world orientation and
both grip errors are below the audit's displayed 1 mm precision. The closest
sampled hand-bone-to-helmet-bounds clearance is 0.162 units at frame 28;
the held clearance is 0.217. Front, three-quarter, and side 21-frame GIFs
accompany the Blender scene. The right-elbow branch jump between frames
26 and 28 persists, so this is still an uncloaked pose/motion trial.

`tools/animate_hospitaller_connected_diagonal.py` continues those exact
guard keys into a single uncloaked strike in
`out/hospitaller-trial/hospitaller-connected-diagonal-strike-trial.blend`.
Frames 40-48 roll the formerly upward edge toward the cutting path while
the grip loads slightly outward; frames 48-56 move the blade down and across,
turn the torso back in the opposite direction, and bring the right foot from
its rear target at Y 0.96 to a planted forward target at Y -0.75. Frames
56-66 hold the follow-through. The front, three-quarter, and side close-up
GIFs show frames 12-66, including the original move into guard without a
reset. A first attempt with more edge roll and a lower finish straightened
the right elbow and lost the right grip; the final path was selected from
reachable two-hand poses instead. Across the full sampled clip, both hand
and foot IK target errors are below the displayed 1 mm precision, and the
head retains its ready-pose world orientation. The held-to-finish cut keeps
right elbow bend at or above 44 degrees; sampled hand-bone-to-helmet-bounds
clearance after frame 40 bottoms out at 0.091 units. These are bone/target
checks, not glove or cloth collision proofs. The older right-elbow IK branch
jump at frames 26-28 still needs fixing before the outfit is restored or
sprites are produced. This is an animation trial, not installed game content.

Four-angle review of that strike showed the guard preparation was wrong:
the hips and shoulders did not turn far enough for the cut, and the right
elbow crossed inward through the torso. The strike also read too much like
a thrust, so the connected-strike trial above is superseded and should not
be used as the base of later attack animation. The replacement preparation
is `out/hospitaller-trial/hospitaller-outside-elbow-guard-trial.blend`, built
by `tools/revise_hospitaller_outside_elbow_guard.py`. The hips turn about
24 degrees and the shoulder line about 61 degrees from ready; the right
hand moves outward and the right-elbow IK guide follows a staged path.
Across frames 20-40 the right elbow remains at least 0.276 units outside
the shoulder line, with maximum adjacent-frame travel 0.269 units. The
right forearm's maximum measured twist is 13.9 degrees; both hand and foot
target errors remain below the audit's displayed 1 mm precision, and the
head keeps its ready-pose world orientation. Sampled hand-bone-to-helmet
bounds clearance is at least 0.09 units around the closest lift frames;
this is not a glove-mesh collision proof. Front, three-quarter, side, and
rear-three-quarter 21-frame GIFs show only the preparation and held guard.
The cloak and mantle remain hidden. The next cut must be redesigned from
this corrected guard with a broader blade/arm arc and torso follow-through.

The follow-up preparation is
`out/hospitaller-trial/hospitaller-following-gaze-guard-trial.blend`, generated
by `tools/revise_hospitaller_guard_gaze_and_pitch.py`. The held blade now has
a slight downward pitch (world Z axis component -0.03), and the head follows
about a quarter of the shoulder turn: 15.34 degrees versus 61.35 degrees.
The grip shifts slightly outward to retain helmet clearance. Four-angle
21-frame close-up GIFs use the same prefix and `-close.gif` suffix. Sampled
hand and foot target errors remain below the audit's displayed 1 mm
precision; the right elbow stays outside the shoulder line by at least
0.302 units. This remains preparation-only, with cloak and mantle hidden;
the earlier strike is still superseded.

The now-superseded continuous cut trial was
`out/hospitaller-trial/hospitaller-connected-overhead-cut-v6.blend`.
It preserves the approved preparation through frame 34 and proceeds directly
into the cut, with no reset or guard hold. The hilt rises briefly, then pulls
down to the wearer's lower left as the sword tip crosses and descends from
Z 3.715 to Z 0.857. The right foot steps forward and plants by frame 54;
the arms finish their follow-through at frame 58. The hips reverse from
about -24 to +9 degrees and the shoulders from about -61 to +11 degrees.
The head follows a quarter of the shoulder yaw. Front, three-quarter, side,
and rear-three-quarter 27-frame GIFs use the `v6-<view>-close.gif` suffix.
Regenerate with `tools/animate_hospitaller_connected_cut_v2.py` in Blender
and environment values `CUT_PREFIX=hospitaller-connected-overhead-cut-v6`,
`CUT_ROLL_BIAS=50`, and `CUT_HIP_SHARE=0.45`; unset `PREVIEW_VIEW` to render
all angles. This is still a trial, not a finished attack action or game asset.
The cloak and mantle are hidden. Sampled hand and foot target errors remain
below the displayed 1 mm precision. The right and left elbow bend minima
are 54 and 54.9 degrees; the maximum measured wrist swing is 69.4 and 81
degrees respectively. The right wrist's local Euler Z reading reaches
125.9 degrees, so the rig still needs close anatomical and mesh-clipping
review rather than treating those summary metrics as proof of a final pose.
Four-angle review showed that this version still lowered a forward-pointing
blade and read as a stab. Its shoulder and elbow line was not convincing.

The now-superseded arcing replacement is
`out/hospitaller-trial/hospitaller-arcing-diagonal-open-shoulder-trial.blend`,
made by `tools/animate_hospitaller_arcing_diagonal.py`. It retains the same
approved guard and body/foot step, but turns the sword as one rigid object:
the tip first rises back from Z 3.71 to Z 6.35 with the pommel down, then
sweeps down and across to Z 0.86. The hilt stays clear of the helmet before
reaching forward through the descending arc, then the hands draw toward the
wearer's lower left. The right elbow remains outward throughout. Front,
three-quarter, side, and rear-three-quarter 27-frame GIFs share the scene's
prefix and end in `-<view>-close.gif`. The cloak and mantle remain hidden.
With `CUT_LOAD_FRAME=40`, the path audit reports maximum elbow travel 0.265
units per frame, minimum right-elbow outward offset 0.177 units, maximum
right-elbow bend 121.6 degrees, minimum sampled hand-bone clearance to the
helmet bounds 0.06 units, and no tip reversal after the load. The earlier
helmet-clear trial fails the newer elbow-fold check at 150.8 degrees. Both
hand and foot targets remain within the displayed 1 mm audit precision.
These checks still do not certify the shoulder skin deformation, wrist
anatomy, blade edge alignment, or cloth collision; inspect them in motion
before any game sprite bake.

The now-superseded windmill trial is
`out/hospitaller-trial/hospitaller-windmill-diagonal-regrip-v7.blend`.
Build it in order with `tools/animate_hospitaller_windmill_diagonal.py`
(`WINDMILL_PREFIX=hospitaller-windmill-diagonal-lowered-hilt-v3`),
`tools/refine_hospitaller_windmill_hands.py`, and
`tools/refine_hospitaller_windmill_right_grip.py`
(`WINDMILL_PREFIX=hospitaller-windmill-diagonal-regrip-v7`). The approved
frame-34 guard remains untouched. From frames 40-46 the point rises and
circles up/back; it stays above the hilt while the shoulders begin to
unwind. Frames 46-56 join the torso reversal, right-foot step, outward
elbow path, and descending diagonal into one action. The blade's local X
is its edge-to-edge width (2.807 units versus 0.368 thickness in local Z).
`tools/audit_hospitaller_blade_edge.py` measures its edge against the
tip's transverse velocity: the error is 0-0.6 degrees on frames 48-56.
The prior arcing trial was about 66-85 degrees off through the same phase,
which explains why it looked like a poke despite a descending tip.

The first windmill build aligned the edge but locked the left elbow and
twisted its wrist beyond 170 degrees. Raising the hilt longer made that
worse; simply moving the root forward did not cure it. The v7 follow-up
steers the right-elbow pole outside, rotates each palm's grip target around
the handle, and compensates the rigid sword parts so the blade remains on
its measured arc. `CUT_LOAD_FRAME=46` with
`tools/audit_hospitaller_cut_path.py` now reports a maximum adjacent-frame
elbow movement of 0.42 units, minimum right-elbow outward offset 0.181,
maximum right-elbow bend 139.5 degrees, minimum sampled hand-bone clearance
to helmet bounds 0.082 units, maximum wrist swing 95.6 degrees, and no tip
rise after frame 46. The hand/foot target audit reports errors below its
displayed 1 mm precision. Four-angle 27-frame close-up GIFs and a contact
sheet use the v7 prefix. This remains an uncloaked visual trial, not a
finished game animation: finger/handle contact, shoulder skin deformation,
cloth behavior, and attack readability at sprite size still need review.

The subsequent review rejected that windmill: the step began too late,
the blade twirled, and the ankle pitched the toes up during the stride.
The absolute-dot edge audit also accepted either cutting edge, although
the original upward-facing edge was specifically meant to face forward.
The independent palm rotations and sword compensation in v7 do not retain
the approved fixed grip and should not be carried into the next strike.

The current preparation-only scene is
`out/hospitaller-trial/hospitaller-step-overhead-v4.blend`, built directly
from the approved frame-34 pointed guard with
`tools/build_hospitaller_step_overhead.py`. It starts the right step at
frame 35, plants at frame 46, and reaches the overhead position at frame
50, holding through frame 60. The hands rise above the helmet as the tip
passes nearly vertical and then carries back overhead. The original
upward-facing edge is tracked by sign and faces forward at the endpoint.
Both hand targets and all four sword parts have a shared rigid parent;
their relative grip transforms remain constant throughout. A continuous
quaternion curve passes through the upright waypoint without an angular
stop. Shoulder unwinding is limited to eight degrees after the step lands;
the descending strike remains to be built after this preparation is reviewed.

The foot IK targets now include the world orientation of the level ready
feet, and their IK constraints use target rotation. Toe position alone
had allowed the ankle to rotate as the shin moved. The right-elbow guide
stays on the same outward side: a guide path toward positive Y caused
a 0.522-unit branch jump at frame 45 and was rejected. The revised guide
reduces maximum adjacent-frame elbow travel to 0.149 units. The independent
`tools/audit_hospitaller_step_overhead.py` checks signed edge direction,
fixed grip transforms, early stepping, overhead reach, sole orientation,
hand target error, wrist swing, elbow continuity, and helmet bounds clearance.
For v4 it reports zero displayed rigid-transform and sole-orientation error,
hand errors below 0.1 mm, maximum wrist swing 81 degrees, minimum right-elbow
outward offset 0.302 units, and minimum sampled hand-bone clearance 0.103
units. Four-angle GIFs and a contact sheet use the v4 prefix. The cloak and
mantle remain hidden for this joint and grip review.

The next fixed-grip cut trial is
`out/hospitaller-trial/hospitaller-fixed-grip-diagonal-v3.blend`, built with
`tools/animate_hospitaller_fixed_grip_diagonal.py`. The user accepted the
stepped overhead preparation, with a possible late-looking blade correction
still noted. Frames 34-50 retain that preparation; frames 50-66 continue into
the downward diagonal, followed by an eight-frame endpoint hold. The shared
sword/grip parent rotates through an arc from behind the head, over the top,
and down across the front to the lower-left finish. The hips and both spine
segments share a 70-degree reversal, a small forward lean and weight shift;
the head follows only part of the shoulder turn. The already-landed right
foot stays planted and both soles keep their calibrated orientations. No
independent palm roll or sword compensation is used.

The v1 continuation failed screening: the right elbow switched branch near
frame 57 (0.967-unit jump), folded inward, and the hands reached the helmet
bounds. A straight late elbow-guide path was the cause of the branch switch.
The v2 guide goes down/outside before coming around for the finish, removing
the jump, but its hilt still crossed too near the helmet. The v3 hilt stays
slightly farther outside during the middle of the arc, then crosses inward
only as it descends. Do not restore the failed straight guide or push the
hilt through the head-level centerline.

For v3, `OVERHEAD_AUDIT_END=74` with
`tools/audit_hospitaller_step_overhead.py` reports maximum hand target error
0.00009 units, zero displayed relative sword/grip transform and sole-rotation
errors, maximum wrist swing 81 degrees, maximum adjacent-frame elbow travel
0.389 units at frame 61, minimum right-elbow outward offset 0.272 units, and
minimum sampled hand-bone clearance to helmet bounds 0.100 units.
With `FIXED_CUT_SCENE` selecting v3,
`tools/audit_hospitaller_fixed_grip_cut.py` checks the signed edge against
transverse tip velocity, not an absolute dot product: its maximum error is
23.9 degrees, with the same edge leading throughout the cut (minimum signed
dot 0.915). The tip peaks at frame 55, then descends without rising again,
ending 0.998 units above the ground. The frame-50 evaluated landmark join
differs from the accepted preparation by at most 0.000005 units.

Four-angle 21-frame GIFs and the selected-frame contact sheet use the v3
prefix. Front, three-quarter, side, and rear-three-quarter frames were checked
at the top, middle, and finish; the cloak and mantle remain hidden. These
screening checks do not establish anatomical correctness or finger contact.
The fast elbow movement around frame 61 and the preparation's late-looking
blade correction still merit review in motion before restoring cloth or
making sprites. This is not installed in-game.

The preceding, more centered/crouching continuation is
`out/hospitaller-trial/hospitaller-centered-crouching-cut-v3.blend`. Build its
body/sword path with `tools/animate_hospitaller_fixed_grip_diagonal.py`
(`HIP_FINISH=0`, `LOW_ELBOWS=0`, with explicit source/output prefixes), then fit the forearms with
`tools/fit_hospitaller_cut_forearms.py`. Use `CENTERED_CUT=0` and
`FIXED_CUT_PREFIX=hospitaller-fixed-grip-diagonal-v3` to reproduce the previous
wider trial. Neither build modifies the approved overhead preparation.

The centered path reduces the blade's extra lateral yaw from 42 to 17.5
degrees while retaining the 70-degree coordinated torso/hip reversal. The
hilt finishes at (0.10, -0.87, 2.15), nearer the centerline, and the root
descends by 0.42 rather than 0.10 units with a 14-degree shared forward lean.
Both feet remain planted and level. The end knee bends are 95.3 degrees on
the right and 92.9 on the left, versus 71.3/66.9 in the previous cut.

The forearm fitter keeps the rigid sword/palm transforms unchanged and
searches outward elbow-guide directions for reduced wrist swing, restrained
elbow spread, and continuity. Cut-only integer-frame wrist maxima in the
previous wider trial were 64.9 degrees right and 75.0 left. The new cut,
screened at eighth-frame intervals, has maxima 25.6 right and 50.4 left
(the left maximum is the unchanged frame-50 preparation). Mean swings are
13.2 and 35.8 degrees. Maximum left-elbow outward spread from its arm socket
drops from 0.557 to 0.249 units. These rig-relative measurements are screening
proxies, not medical joint limits or proof of finger contact.

The first integer-only forearm fit (centered v2) passed integer-frame checks
but switched the left IK branch at frame 60.5, making a hidden 0.997-unit
elbow snap. Checking only rendered keyframes was inadequate. The corrected
v3 fits quarter-frame guides and is independently checked at eighth-frame
intervals: maximum elbow travel per eighth frame is 0.038 units right and
0.031 left, with both elbows remaining outward. Run
`tools/audit_hospitaller_fixed_grip_cut.py` with `CUT_WRIST_LIMIT=55` and
`CUT_PROFILE_SUBSTEPS=8`, selecting centered v3 with `FIXED_CUT_SCENE`.
The signed cutting edge stays within 11.1 degrees of transverse tip travel,
the tip ends 0.748 units above the ground, and the accepted frame-50 join
retains its 0.000005-unit maximum landmark error. Four-angle previews use
the centered-v3 prefix. The cloak and mantle remain hidden; no game install
or sprite export has been made.

The preceding downward-elbow follow-through is
`out/hospitaller-trial/hospitaller-abdomen-elbow-cut-v2.blend`. The user
rejected centered v3's high, horizontally held upper arms even though its
wrist and continuity screens passed. The fitter had no meaningful vertical
elbow target; reducing wrist swing alone did not produce a convincing pose.

That body/sword profile writes `hospitaller-abdomen-elbow-cut-v1`
and lowers the hilt sooner (Bezier control heights 4.25 and 1.90 rather than
4.50 and 2.45). The default forearm fitter writes abdomen v2, smoothly
lowering both elbow targets from the accepted overhead heights toward
`Spine1.head.z + 0.12` over frames 54-60. This couples the descending palms
to the arm fold while retaining the original rigid grip, sword arc, body
turn, crouch, level feet, and frame-50 preparation. Earlier scenes remain
untouched. Set `HIP_FINISH=0`, explicit scene/output prefixes, and
`LOW_ELBOWS=0` to reproduce the previous height-free profiles.

At eighth-frame samples across frames 60-66, maximum elbow height above the
abdomen landmark is 0.134 units right and 0.170 left. Both elbows remain
below their arm sockets by at least 0.330/0.215 units. Whole-cut wrist swing
maxima are 49.1/50.4 degrees, and maximum eighth-frame elbow travel is
0.039/0.031 units. Select this scene with `FIXED_CUT_SCENE` in
`tools/audit_hospitaller_fixed_grip_cut.py`; use `CHECK_LOW_ELBOWS=1`, `CUT_WRIST_LIMIT=55`, and
`CUT_PROFILE_SUBSTEPS=8` to check the new height criterion alongside edge,
grip-join, wrist, and continuity checks. Its signed edge error is at most
14.2 degrees and the tip remains above ground. Lateral spread increased
somewhat while lowering the elbows; inspect front and side views rather
than treating numeric screening as anatomical approval. Four-angle GIFs
use the abdomen-v2 prefix. The cloak and mantle are still hidden, and
nothing is installed in-game.

### Lower-left finish with straighter wrists

The current trial is `out/hospitaller-trial/hospitaller-left-hip-cut-v14.blend`.
The user rejected the abdomen trial's remaining wrist bend and requested
lower arms, bringing the hilt close to the left hip. Its rig-relative wrist
screen understated the visible bend: the right hand and forearm directions
were about 59 degrees apart at the finish despite passing that earlier test.
The audit now reports the actual hand/forearm bone direction angle as well
as the rest-relative rotation proxy. Neither measure establishes finger
contact or anatomical limits on its own.

`tools/animate_hospitaller_fixed_grip_diagonal.py` now builds the v13 path
from the untouched approved step-overhead v4. The hilt ends at
(0.50, -0.40, 1.75), lower and toward the left hip instead of
(0.10, -0.87, 2.15). The original torso/hip reversal, crouch, planted feet,
and fixed sword/palm transforms remain. A coupled blade roll and pitch,
smooth forward clearance during the early cut, and a small mid-cut path
adjustment make the wrists reachable without folding them to compensate
for lowered elbows. The signed edge still leads the cut. The shallower
end blade angle (-0.25 vertical component) is intentional with the lower
hilt; it is still descending and stays above the ground.

Lowering the pole targets alone did not solve this. Early left-hip v2/v4
fits still bent the left wrist severely or switched IK branches between
keys. `tools/bake_hospitaller_wrist_socket_cut.py` therefore builds v14 with
fixed wrist sockets derived from the approved hand-to-sword transforms.
It solves each two-bone arm on its exact reach circle, keeps shoulder
sockets and bone lengths fixed, and bakes quarter-frame rotations. The
original evaluated preparation is also baked before disabling the old
hand IK, preserving the accepted frame-50 pose. Quaternion signs are kept
in one hemisphere and interpolation is linear to avoid between-key
rotational flips. Elbow direction changes are bounded to avoid a snap
when the ideal wrist direction passes near the shoulder/wrist axis.

Other failures found during this revision: vectors must use the world
matrix's 3x3 portion, not its translated 4x4 point transform; otherwise
the arm-length calculation drifts and breaks palm contact. The blade's
local +Y points opposite the measured tip axis, so applying an extra roll
using the wrong sign worsened both wrists. A first otherwise-straight cut
also crossed the helmet bounds early; the final forward-clearance segment
corrects that. All earlier named trial scenes remain available.

At eighth-frame samples over the active downward cut (54-66), direct
hand/forearm angles peak at 16.2 degrees right and 15.2 left and finish
at 4.2/0.8 degrees. The accepted incoming frame-50 guard still has the
previous left-wrist bend; these figures must not be described as covering
the entire preparation. Maximum elbow travel per eighth frame is
0.043/0.049 units. After frame 60 both elbows are at abdomen height or
below the arm sockets, with maximum abdomen offsets 0.199/0.190 units.
The accepted frame-50 landmark difference is at most 0.000005 units.
Signed edge/travel error peaks at 13.7 degrees; the tip peaks at frame 55,
then continuously descends, finishing 1.015 units above ground.

Across preparation and cut (34-74) at eighth-frame intervals, maximum grip
error is 0.00265 units, relative sword/palm transform drift is zero, sole
orientation drift is zero, and the minimum sampled hand-bone clearance to
helmet bounds is 0.034 units. Clearance is a bone/bounds screen, not a
full glove-mesh collision test. The unchanged preparation still has a
rest-relative wrist proxy peak of 81 degrees.

Rebuild with `PREVIEW_VIEW=none` using the default body/sword builder, then
the default wrist-socket baker; omit that environment variable to render
all four views. Audit v14 with `CUT_PROFILE_SUBSTEPS=8`,
`CHECK_LOW_ELBOWS=1`, `CUT_ALIGNMENT_LIMIT=25`, and `CUT_END_AXIS_Z=-0.2`
in `tools/audit_hospitaller_fixed_grip_cut.py`. Set
`OVERHEAD_SCENE` to v14, `OVERHEAD_AUDIT_END=74`, and
`OVERHEAD_SUBSTEPS=8` in `tools/audit_hospitaller_step_overhead.py` to check
grips, rigid child transforms, feet, and helmet clearance through the
whole preview. Both audits pass with these settings. Preview GIFs use
the v14 prefix. The cloak/mantle remain hidden, and nothing is installed
in-game.

### Continuous cut and shorter follow-through

The user accepted the lower-left idea but rejected wrist/blade flicking,
the right upper arm sinking into the chest during the low finish, and
intermittent left-elbow outward noodling. The current scene is
`out/hospitaller-trial/hospitaller-fluid-cut-v5.blend`; the left-hip v14
and every earlier named scene remain unchanged.

Build `hospitaller-fluid-cut-v1` with the body/sword builder using
`FLUID_CUT=1` and `FIXED_CUT_PREFIX=hospitaller-fluid-cut-v1`. This profile
uses one cubic hilt path, a single 165-degree cut, and one gradual,
monotonic blade roll. It removes the separate lateral, vertical, axial-roll,
and early-clearance correction bumps used in v14. The finish rises from
Z 1.75 to 2.05 and moves forward from Y -0.40 to -0.75, while the root
drop decreases from 0.42 to 0.32. The hands still finish toward the left
hip, but the right arm is carried farther in front of the torso. The tip
finishes 1.423 units above the ground instead of 1.015. Body turn,
stepping, sword/palm registration, and the forward-facing cutting edge
remain coordinated.

Bake v5 with `FLUID_CUT=1`, `SOCKET_SCENE` selecting fluid v1, and
`SOCKET_PREFIX=hospitaller-fluid-cut-v5`. The previous normalized linear
blend between elbow-plane directions accelerated sharply near opposing
directions. The fluid profile interpolates their signed angle on the
reach circle instead, unwrapping it continuously; it does not repeatedly
clip the elbow turn to a hard per-sample speed. The arm transition begins
at frame 48 and runs through frame 56, crossing the preparation/cut join
instead of making a separate four-frame correction after it. This
deliberately adjusts the arms slightly at the accepted frame-50 weapon
pose; the sword, targets, feet, and torso at that milestone remain fixed.

Another source of the wrist flick was forearm roll: the previous bake
re-rolled the forearm to the hand over the first four cut frames. The
fluid bake carries the calibrated forearm-to-grip roll from frame 48,
changing its direction as the elbow follows the cut rather than adding
that early axial correction. Both palms remain rigidly attached to the
sword. The uncloaked preview now renders all 41 integer frames (34-74),
not every other frame, to avoid skipping a fast part of the motion.

`tools/audit_hospitaller_motion_flow.py` compares quaternion angular
velocity/acceleration and elbow travel at eighth-frame intervals. Across
frames 50-66, right-wrist peak angular speed decreases from 30.21 to
4.97 degrees/frame and left-wrist peak speed from 30.63 to 11.56.
Left-elbow peak acceleration decreases from 2.239 to 0.365 units/frame
squared; blade mean angular acceleration decreases from 2.974 to 1.992
degrees/frame squared. These are motion-quality comparisons, not human
joint limits or a proof that the animation looks natural.

The sampled right upper-arm distance to the torso's spine/neck axis
after frame 60 increases from 0.395 to 0.489 units. This axis-distance
screen and multi-angle renders help locate the chest intrusion but are
not a mesh collision test. The shorter follow-through should still be
reviewed visually, especially with the cloak restored later.

At eighth-frame samples of the active cut, direct hand/forearm angles
peak at 9.8 degrees right and 24.1 left. Grip error across frames 34-74
stays below 0.00094 units, rigid sword/target drift is zero, soles stay
level, and sampled hand/helmet-bounds clearance is at least 0.057 units.
The specific cutting edge stays within 9.2 degrees of transverse tip
travel. Full-frame-equivalent elbow travel peaks at 0.362 units without
the earlier branch snaps. The unchanged early preparation still has a
rest-relative wrist screening peak of 81 degrees.

Audit with `FIXED_CUT_SCENE` selecting fluid v5,
`CUT_ALLOW_ARM_REPOSE=1`, `CUT_PROFILE_SUBSTEPS=8`,
`CUT_ALIGNMENT_LIMIT=25`, and `CUT_END_AXIS_Z=-0.2`. The arm-repose flag
reports the changed arm matrices separately while continuing to enforce
the original weapon/body/control milestone. The old low-elbow-height
test from the deeper finish is not applicable to this shorter stroke.
Use the whole-motion grip/foot/helmet audit with `OVERHEAD_SCENE` set
to fluid v5, `OVERHEAD_AUDIT_END=74`, and `OVERHEAD_SUBSTEPS=8`.
Both audits pass with these settings. Four-angle GIFs use the fluid-v5
prefix. The cloak/mantle remain hidden; no game assets have been replaced.

### Downward elbow angles

The user approved the smooth motion of fluid v5 and requested less
sideways elbow flare, with the bend of each arm angled downward more.
That trial is `hospitaller-tucked-elbow-cut-v5.blend`. It uses the
unchanged fluid-v1 weapon/body scene, so sword travel, both grips, timing,
torso motion, feet, and the shorter forward finish are unchanged.
Fluid v5 remains available as the approved smooth baseline.

Run the wrist-socket baker with `FLUID_CUT=1`, `ELBOW_DOWN_BLEND=0.40`,
`SOCKET_SCENE` selecting fluid v1, and
`SOCKET_PREFIX=hospitaller-tucked-elbow-cut-v5`. A gradual downward/inward
direction bias rotates the elbow on its reach circle over frames 52-66.
A soft limit prevents the bias from forcing a new hand/forearm bend over
25 degrees. At the finish, the right elbow is 0.135 units lower and the
left 0.080 units lower than the smooth baseline, tilting the upper arms
down roughly another 15 and 7.5 degrees respectively. The change is
about bend direction, not guaranteed reduction in every lateral-distance
metric. The fixed palms and shoulder sockets remain registered.

The first limiter used different scaling on either side of its threshold
and introduced a visible-rate jump. Tucked v1 failed the motion-flow
comparison; lower elbows alone were not sufficient. The revised limiter
uses one continuous scaling rule. A stronger, faster tuck in v2/v4 still
increased left-elbow speed unnecessarily. The final 0.40 bias over the
whole remaining stroke keeps full-frame-equivalent elbow travel under
0.40 units (maximum 0.398). It is a modest correction so the approved
smooth movement is retained.

At eighth-frame samples, active hand/forearm angles peak at 16.2 degrees
right and 24.7 left. The right upper-arm/torso-axis distance screen remains
clearer than before the shortened stroke (0.515 units minimum after frame
60). Grip error is at most 0.00101 units, sword/target drift is zero, soles
stay level, and hand/helmet-bounds clearance remains 0.057 units. The
signed edge and blade motion measurements are unchanged. Both geometric
audits pass using the fluid-profile settings, selecting tucked v5 instead.
Motion-flow measurements show a small increase in left-arm acceleration
relative to the approved baseline; inspect the full-frame front and rear
sequences rather than calling the motion unchanged in every detail.

Four-angle, 41-frame GIFs use the tucked-elbow-v5 prefix. Cloth is still
hidden and no game files are modified. Previous trial scenes are retained.

### Left elbow through the cut

The user still saw the left elbow poking upward in tucked v5. The active
trial at that stage was `hospitaller-left-elbow-down-v3.blend`. The right arm, weapon,
grips, body, feet, and cut timing remain unchanged. Only the left elbow's
reach-circle direction changes, blended from the accepted preparation
over frames 48-56. It anticipates one signed bend-plane branch instead
of selecting a new world-down direction as the hands pass overhead.

Rebuild with `FLUID_CUT=1`, `ELBOW_DOWN_BLEND=0.40`,
`LEFT_ELBOW_DOWN_BLEND=0`, `LEFT_ELBOW_POLE_DEGREES=-50`,
`LEFT_WRIST_BEND_LIMIT=30`, `SOCKET_SCENE` selecting fluid v1, and
`SOCKET_PREFIX=hospitaller-left-elbow-down-v3`. The signed pole offset is
smoothly saturated against an analytically calculated wrist-compatible
arc. Thirty degrees is a geometric screening limit, not a claimed
anatomical measurement; it replaces this experiment's earlier 25-degree
screen. Measured active hand/forearm alignment peaks at 29.7 degrees and
ends at 23.6 left; the right remains at 16.2 maximum.

A stronger earlier world-down bias in left-elbow v1 created a bend-plane
switch and left elbow speed of 0.495 units/frame; reject that approach.
The consistent branch with the 25-degree screen in v2 still concentrated
movement around the smallest allowable arc at frame 60 (0.437 units/frame).
V3's 30-degree screen avoids that bottleneck: left elbow speed is 0.369,
mean acceleration 0.080, and mean relative-wrist angular acceleration
3.177 degrees/frame squared. Tucked v5 measured 0.398, 0.100, and 4.588
respectively. These screens support continuity, not complete mesh-collision
or anatomical validation.

The new `audit_hospitaller_elbow_plane.py` reports reachable elbow heights.
With `ELBOW_SCENE` selecting v3, `ELBOW_WRIST_LIMIT=30`, and
`ELBOW_BASELINE` selecting tucked v5, its eighth-frame comparison verifies
that the left elbow continually descends over frames 54-60 and stays at
least 0.0925 units lower than v5. It is 0.230 units lower at frame 58.
The overhead preparation still necessarily raises the arm; this change
does not promise that the elbow stays below the shoulder at all times.

Both existing geometric audits pass: use `CUT_ALIGNMENT_LIMIT=30` for
the fixed-cut audit and keep the other fluid-profile settings. Grip error
is at most 0.00092 units, rigid target drift is zero, soles remain level,
and hand/helmet-bounds clearance is 0.057 units. Signed cutting-edge travel
is unchanged. Four-angle GIFs use the left-elbow-down-v3 prefix. Cloth
remains hidden and all preceding trial scenes are preserved.

### Shoulder-first turn

The user identified delayed shoulder turning as a contributor to the
bowed arms and requested moving the shoulders first, then bringing the
left elbow inward and lowering the right. The active scene is
`hospitaller-shoulder-led-cut-v2.blend`. The source builder adds an earlier
upper-torso turn, shared 3/7 by Spine1 and 4/7 by Spine2. The extra yaw is
`20 * sin(pi * phase)` degrees: zero at the accepted overhead and finish,
strongest midway through the stroke, without reversing the overall turn.
The hips, root translation, planted feet, and rigid weapon/grip animation
remain exactly unchanged. Head/gaze compensation is recomputed for the
new chest orientation. Do not rotate the arm sockets independently of
the chest or change the elbow solver first to disguise delayed body motion.

Build the source with `FLUID_CUT=1`, `CHEST_TURN_LEAD_DEGREES=20`,
`FIXED_CUT_PREFIX=hospitaller-shoulder-led-cut-source-v1`, and
`PREVIEW_VIEW=none`. Then run the wrist-socket baker selecting that source
with `SOCKET_SCENE`, using `SOCKET_PREFIX=hospitaller-shoulder-led-cut-v2`,
`FLUID_CUT=1`, `ELBOW_DOWN_BLEND=0.80`, `RIGHT_ELBOW_DOWN_START=50`,
`RIGHT_ELBOW_DOWN_END=62`, `LEFT_ELBOW_DOWN_BLEND=0`,
`LEFT_ELBOW_POLE_DEGREES=-50`, and `LEFT_WRIST_BEND_LIMIT=30`.
Omit `PREVIEW_VIEW` to render all four views. The earlier right-arm bias
is applied only after establishing the changed body motion.

The isolated shoulder-only v1 is preserved. It pulls the left elbow
inward but raises the right elbow by 0.080 units at frame 58, so it is
not the delivered full correction. V2 advances and strengthens the
right downward bias. Compared with left-elbow v3, at frame 58 the
shoulder line turns another 19.65 degrees, the left elbow's outward
distance reduces by 0.192 units, and the right elbow lowers by 0.168.
Right outward distance increases as the elbow lowers; this is not a
claim that both arms are closer laterally in every measurement.

`audit_hospitaller_shoulder_turn.py` compares eighth-frame landmarks
against left-elbow v3. With `SHOULDER_CHECK_ELBOWS=1`, it verifies that
through frames 54-60 the left stays at least 0.0758 units farther inward
and the right at least 0.0564 lower, while weapon, hips, and foot matrices
have zero difference. Both existing geometric audits pass with the
previous fluid-profile settings and `CUT_ALIGNMENT_LIMIT=30`. Active
hand/forearm peaks are 24.8 degrees right and 27.6 left. Maximum grip
error is 0.00097 units, rigid target drift zero, soles remain level, and
hand/helmet-bounds clearance is 0.052 units. These are geometric screens,
not complete mesh-collision or anatomical validation.

Motion-flow peaks are 0.252 units/frame right elbow and 0.276 left;
left mean acceleration reduces to 0.066 and relative-wrist mean angular
acceleration to 2.253 degrees/frame squared. Right relative-wrist mean
angular acceleration increases to 3.114; inspect all views rather than
claiming the kinetics are unchanged. Four-angle, 41-frame GIFs use the
shoulder-led-cut-v2 prefix. The cloak/mantle stay hidden, previous scenes
remain intact, and no game files are installed or launched.

### Left-shoulder preparation

The user accepted the right-diagonal cut for now and requested the
opposite diagonal, starting with its forward-pointing preparation pose.
`build_hospitaller_left_guard.py` loads the accepted pointed right guard
from `hospitaller-following-gaze-guard-trial.blend`, mirrors the body turn
and foot stance relative to the ready pose, and reconstructs the arms.
It does not mirror the character mesh, use negative object scale, swap
the hands' roles, or overwrite the accepted right-cut scene. The right
hand remains nearer the crossguard; the left stays nearer the pommel.

The new scene is static: frame 1 only, with both grip targets and sword
parts parented to `Left preparation sword and fixed grips`. The builder
transfers corresponding joint orientations between the two sides, then
calibrates each palm around the handle separately. Both wrist sockets
are reconstructed from their fixed grip points and solved on exact
two-bone reach circles; no bone translation or stretching is used.
Forearm roll follows the recalibrated grip. The body uses the opposite
hip/chest loading and partial head following from the accepted guard;
both planted feet retain their calibrated flat sole orientation.

Default reproduction is simply the builder under Blender with no
environment overrides. Active settings are
`LEFT_GUARD_PREFIX=hospitaller-left-shoulder-guard-v3`,
`LEFT_GUARD_CENTER=0.817,0.25,3.9`, `LEFT_GUARD_ROLL=90`,
`LEFT_GUARD_GRIP_FRAME=34`, `LEFT_GUARD_MIRROR_HAND_POSE=1`,
`LEFT_GUARD_RIGHT_GRIP_ROLL=-30`, `LEFT_GUARD_LEFT_GRIP_ROLL=75`,
and `LEFT_GUARD_WRIST_LIMIT=30`. The center moves the hilt back beside
the anatomical left shoulder, rather than leaving it across the front
of the head. The world blade axis is `(0, -1, -0.03)`, nearly level and
forward, with the tracked edge pointing upward. These are pose controls,
not an animated attack trajectory or timings.

Do not copy the right preparation's rigid hand orientations unchanged
to the opposite shoulder: that trial needed a 116-degree left hand/forearm
bend. Reusing the neutral ready grip alone also failed. Transferring
the joint pose but leaving the hilt too far forward caused the left arm
to cross the torso, visible in the rear view of left-guard v2 even when
the front looked plausible. V3 corrects both the hilt placement and the
individual grip rolls. Invalid wide-wrist combinations now fail the
builder before rendering unless a diagnostic scan explicitly sets
`LEFT_GUARD_ALLOW_WIDE_WRISTS=1`; those are never approval candidates.

`audit_hospitaller_left_guard.py` passes for v3: grip error below 0.000001
units, joint-connection error zero, sole-angle deviation zero, hand and
forearm/helmet-bounds clearance 0.176 units, and arm/torso-axis distance
at least 0.410 units. The hilt is 0.385 units to the anatomical left of
the shoulder midpoint; the left elbow is 0.162 units outward of its
socket. The right elbow intentionally crosses in front of the chest,
so its negative lateral offset alone is not a collision test. Both
direct hand/forearm angles are just below the 30-degree geometric screen.
These are bone and bounds screens, not full skin-mesh collision proof.

Five full-angle PNGs and a four-view contact sheet use the
left-shoulder-guard-v3 prefix. The cloak and mantle remain hidden for
inspection. Overhead and thrust trial scenes remain under `out/`; this
task leaves them and the accepted right-diagonal animation untouched.
The left guard is ready for pose review, not yet an animated left cut,
sprite export, or installed game replacement.

### Animation trial process

- Keep the purchased meshes and the last approved `.blend` untouched. Make
  each substantive pose change in a separately named, non-installed trial.
- Drive the sword and both grip targets together. Animate the hilt and blade
  axis as one rigid object; never move the blade independently of the hands.
- Preserve the approved hand-to-hilt transforms and track the specific
  cutting edge by sign. An absolute dot product or modulo-180 roll can
  validate the opposite edge and conceal an unwanted reversal. Target
  errors alone do not reveal palms rolling independently around the handle.
- Give planted-foot IK targets a calibrated sole orientation as well as a
  toe position. Check the boots through the stride and at the landing.
- Stage the guard and cut on one timeline with the hips, shoulders, head,
  planted foot, elbow guides, and hilt coordinated. Check that the tip's path
  rises into an edge-up load and then descends across the body, not a forward
  poke.
- Render front, three-quarter, side, and rear-three-quarter sequences. Inspect
  the transition and endpoint at full resolution as well as in a moving GIF;
  a single camera concealed the earlier inward-folding elbow and weak turn.
- Audit grip and foot target errors, elbow bend and frame-to-frame travel,
  wrist/forearm rotation, helmet clearance, tip height, and ground clearance.
  Include subframe evaluations: an integer-only pole fit concealed a branch
  switch between keys. Keep palm contact fixed and fit the forearm/elbow path
  to reduce wrist bend rather than rolling the palms around the handle.
  Screen elbow height relative to the torso as well as lateral spread:
  small wrist errors can coexist with implausibly raised upper arms.
  Measure the visible hand-to-forearm direction, not just a rest-relative
  swing proxy; the abdomen trial passed the latter while still looking bent.
  If fixed palms cannot follow lowered elbows, adjust the coupled hilt/blade
  path instead of forcing the wrist or allowing shoulder sockets to move.
  Compare angular velocity and elbow acceleration as well as endpoints:
  independently smooth correction layers can still combine into visible
  flicks, and a normalized vector blend can accelerate near opposing poses.
  Preserve calibrated forearm roll rather than adding an unneeded early
  re-roll toward the grip. Render every frame when judging a fast strike.
  The left-elbow pole originally switched IK branches between frames 52-53;
  moving its late guide prevented a full arm-length snap.
- Only after the uncloaked action holds up should the mantle/cape physics be
  restored, collision and settling retested, and directional game sprites
  considered. The earlier cloth tests showed bunching and snagging before
  the underlying body motion was settled.

The abandoned connected-strike trial kept the hilt high and pushed it mainly
forward, making the cut read as a thrust. Over-rolling the sword without
checking the entire elbow path improved a static wrist sample but caused an
IK branch flip at the finish. Neither approach is a reliable shortcut.
Run `tools/audit_hospitaller_cut_path.py` with `CUT_SCENE` pointing at the
trial `.blend`, and use `tools/audit_hospitaller_connected_diagonal.py` and
`tools/inspect_hospitaller_joint_axes.py` for grip/foot and joint detail.
The path check flags an elbow step over 0.5 units, a post-loading tip rise
over 0.03 units, a tip below Z 0.2, or wrist swing over 100 degrees. The
screened v6 trial has a maximum elbow step of 0.235 units, no measured tip
rise, and a minimum tip height of 0.857. The rejected v3 trial correctly
fails with a 1.133-unit left-elbow jump at frame 53. These are screening
checks, not a substitute for visual review or anatomical validation.
For the arcing cut, set `CUT_LOAD_FRAME=40`; the audit also checks that the
tip rises during loading, keeps the elbow outward, and screens helmet
clearance and excessive right-elbow folding. Supply only numbered frame
PNGs when building GIFs: a wildcard also matched contact-sheet PNGs and
inserted an unrelated frame into the first preview export.

Blender's [IK documentation](https://docs.blender.org/manual/en/5.2/animation/constraints/tracking/ik_solver.html)
describes pole targets and target rotation. Its [Limit Rotation
documentation](https://docs.blender.org/manual/en/5.2/animation/constraints/transform/limit_rotation.html)
warns that ordinary rotation-limit constraints do not affect IK-driven bones;
use the bone's IK limit properties when a calibrated limit is appropriate.

## What the sources provide

- The purchased Templar has a 65-bone armature; the derived trial scene has 78
  bones. It has separate sword/shield/scabbard meshes and no animation actions.
  Its base shield is a teardrop/kite shape.
- `Horse_basemesh.fbx` is static. The older `horse.glb` is a closely matching
  38-bone horse with a 44-frame walk action. It is the best animation starting
  point; matching the exact mesh and texture provenance still needs checking.
- `Medieval+shields.fbx` includes a blank heater shield and a round shield.
  Neither is yet fitted or painted on the character.

## Before game replacement

SHCDE draws these units as directional 2D animation sprites, not live FBX
meshes. The local Photoshop handoff enumerates 1,184 native Swordsman sprites
and 2,080 Knight sprites. A replacement needs authored movement, attack, idle,
hit, and death action coverage, rider/horse registration, correct sprite
pivots and shadows, and game-level testing. The present FBX does not contain
those actions, so no game files have been changed or installed.

The proposed Knight weapon variation is a stable per-unit 50/50 choice of
sword or lance with pennant; Swordsmen always use swords. It should not switch
on every animation frame. Horse coat variation and shield variation also need
stable per-unit selection and a review of the purchased asset's mod-distribution
license before any release.
