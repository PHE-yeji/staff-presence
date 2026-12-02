# Staff presence in student homework photos

The user clarified on2026-12-01 that the main use is rejecting arbitrary uploads
when homework must be on staff paper. Detect staff geometry whether blank or
covered by handwriting; do not require correct notes, a clef or readable text.
Presence alone cannot establish that the student completed the assignment.

Support any in-plane rotation across360degrees. Treat perspective distortion,
page curl, blur and occlusion as separate measured conditions; do not promise
all camera poses from a rotation-only test. Preserve present/absent/uncertain/error
and report non-confident inputs for review rather than silently accepting them.

Approaches: broadening Hough skew alone risks unrelated directions and clipped
rotation; a new trained model requires labelled student photos unavailable in
the current inputs. Extend the existing geometry pipeline with expanded-canvas
45/135degree views after the complete current0/90degree C12→C8 search fails.
The default residual±25degree correction overlaps the45degree orientation grid,
covering in-plane directions. Nearest-neighbor coarse rotation lost thin lines
at exactly45degrees in the new failing fixtures; use linear interpolation and
explicitly retest disconnected text/rules for fabricated support. Keep existing
nearest-neighbor magnification. Invert the complete affine transform for source coordinates, retain
bounded grid context across views, and keep earlier present results unchanged.
Do not assume custom smaller max_skew_degrees settings retain360degree coverage.

Independent review reproduced corner-grid clipping, rule fragments counted as
heads and a faint sixth rule erased by double interpolation. The coarse diagonal
view now estimates angle only. Compose its affine with residual correction,
expand from the working source corners, and sample working pixels once for all
final evidence. Check adjacent rules in the unwarped source with nearest samples
at each fixed normal offset and70% length coverage; never merge support across
offsets. Require off-rule body width and connected independent side stems for
diagonal head evidence that could override grid ambiguity. A bounded endpoint
margin retains rails when common horizontal coverage shrinks. Preserve the
original0/90path. Regression tests retain both rounds of reviewer reproductions.

Visual inspection additionally found a gray3-rail nearest-rotated grid accepted
when final-raster vertical morphology fragmented thin rails. Supplement diagonal
crossings with source-nearest full-column contrast at fixed quarter-pixel normal
offsets. Each offset must independently support70% coverage; never merge per-row
hits. Keep bounded endpoint evidence for later views. This is conservative:
bordered music and nearby independent rails can still require human review.

Faint local candidates can omit other rails on the same five rules. Search the
continuous source support extent (at least3/5rules, only3-sample gap closing),
then supplement crossing evidence there. Persist expanded source context only
after bounded rails are confirmed, keeping returned geometry unchanged. Never
bridge a wide blank gap to an aligned independent staff; verify at1/2/3scales.

Acceptance: previously failing diagonal homework cases; dense angular sweep,
known rendered-score/photo transformations and hand-drawn synthetic marks;
ordinary ruled paper, tables, text, numbered notation and photo controls; source
coordinate and cache/order checks; fixed existing groups; speed/memory impact.
Generated handwriting-like fixtures are not actual student homework. Keep private
inputs local and continue GitHub commits/PRs/issues as authorized.
