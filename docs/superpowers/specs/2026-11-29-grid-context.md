# Preserve enclosing grid evidence across retry views

The authorized task is to improve five-line presence detection without changing
labels or weakening present/absent/uncertain/error semantics. Continue from
`c931c1c` on the experimental branch, retaining private inputs locally.

Issue #6 has two interacting causes. Deskew creates small rule fragments counted
as noteheads because a three-row component spans only two pixel-center units.
After excluding them, a later enlarged/local view can crop away previously
detected outer borders and incorrectly promote the same blank grid to present.

Approaches considered: requiring stems regressed real low-resolution music in
a previous experiment; increasing border tolerance cannot recover borders
outside a cropped segment and adds unrelated crossing changes; retaining source
geometry of known grid ambiguity addresses the lost-context decision directly.
The agent selects the latter within the user's continuing development scope.

An initial context prototype also propagated false grid crossings from long
musical stems in a low-resolution regression fixture. Context is therefore
restricted to at least two complete vertical rules whose endpoints lie at the
top and bottom boundaries (tolerance max1 pixel or0.25spacing), measured in an
expanded vertical band so stems continuing beyond the staff are excluded.

Use the actual minimum vertical pixel span for symbol evidence. Preserve the
existing maximum height and other symbol checks. Independent review found
legitimate thin stemmed heads that fail the minimum span on a large canvas.
Allow such thin bodies when a connected side stem supplies additional evidence;
do not require stems for larger bodies or every note. Use a centered odd
vertical opening to keep bounded endpoint tolerance symmetric. Revert the unpromoted border
dilation/padding experiment. Keep a per-call list of regions with actual grid
crossing ambiguity supported by such bounded rules. A later present region with fewer than three head-like
components remains uncertain if its five source-coordinate lines align with,
and are contained along, such a grid. Compare in the reference staff's rotated
coordinate frame, tolerating at most half a line spacing for quantization.
This must not suppress independent staves elsewhere or reliable symbol evidence.
No source pixels, labels or filenames enter this association.

Thin-body stem rescue requires local pixel attachment (8-neighbor contact
between the particular opened body and eligible stem labels), rather than
merely nearby bounding boxes or global connection through a staff line.

Validate tilt ±2/±7 with inversion, music with outer barlines, borderless blank
staff, separated and partially overlapping source regions, orientations and
geometry boundaries. Rerun all fixed whole-input groups and report regressions.
Keep the PR draft if any required gate fails. This does not resolve dense-dot
ambiguity or establish universal accuracy/localization.
