# Retain bounded grid evidence across retry views — 2026-11-29

The previous detector could count deskewed bare-rule fragments as symbols. If
those fragments were excluded, a later enlarged or cropped view could discard
the grid borders and still confirm the image. The change addresses both parts:

- Small bodies must have enough vertical pixel-center span, or additional
  evidence from an attached side stem. Attachment is checked against the
  particular body and stem labels in a local pixel neighborhood; proximity or
  global connection through a staff line is insufficient. Larger bodies do not
  require stems. The maximum body height and other shape checks are unchanged.
- An uncertain region can supply persistent context only when at least two
  complete vertical rules end at the staff's top and bottom boundaries. Long
  musical stems extending outside the staff do not qualify. A centered odd
  vertical opening avoids a one-row endpoint bias.
- A later symbol-poor fragment inherits that uncertainty only if all five
  source-coordinate lines align with, and lie within, the known grid footprint.
  The comparison uses the reference staff's rotated coordinate frame, with half
  a line spacing for quantization. Independent staves and regions with three
  or more accepted symbol bodies can still confirm the image.

The threshold12→8 search order and strict rank ties remain. Context is per-call,
contains region geometry rather than pixels, and is checked before ranking in
both passes. It protects against previously observed bounded grids; early
present results still stop the search, so this is not order-independent global
evidence reconciliation. The result can use the region reason
`five_lines_with_grid_context` when a fragment inherits ambiguity.

Source SHA-256:
`727fdb963bc71ddcbeb70d6f0d621b85a7fba169b818caf2992faeed99876c44`.
Frozen baseline: `c931c1c8374b751a9653a31a61231ee38c6175e1`.
The raw hash identifies the evaluated Windows worktree bytes. The machine report
also includes a CRLF→LF normalized hash checked against the staged Git source,
so checkout line-ending conversion can be distinguished from code changes.

## Verification

The 172-test suite covers the original tilted-grid failures, inversion, real
symbol fixtures with outer barlines, borderless staff, independent source
regions, 0/7/90-degree geometry association, bounded versus extended rules,
symmetric endpoint tolerance, attached versus locally detached thin stems,
and context isolation between calls. It also
preserves the existing downsampled printed-staff and fallback/error checks.

Independent review found a thin-head regression on a 1000-pixel canvas and
asymmetric endpoint measurement in an earlier candidate. Both became failing
tests before fixes. Three filled7×3 ellipses with20-pixel stems now remain
present on that canvas for both a short and a full-width staff. Broad passing
development sets alone would not have caught this failure. Earlier prototypes
remain local and are not promoted.

The reusable generated-view benchmark runs:

```powershell
python scripts/evaluate_grid_views.py --out outputs/grid-views
python scripts/evaluate_grid_views.py --baseline-module outputs/baseline.py --out outputs/grid-paired
```

It uses two raster scales, eight angles (±2/4/7/11°), inversion, and three
fixture types: bare grids, grids with musical symbols, and borderless staves.
Current passes96/96 versus baseline80/96. All16 differences recover uncertainty
for blank tilted grids; no previous-pass regression occurs. These are generated
variants, not96 independent real images. Expected labels never enter inference.

Wheel/sdist build and a separately installed wheel outside the repository pass
19/19 smoke cases, including the four original tilted-grid angles, both thin
head counterexamples, old recovered score samples, tax forms, faint grids and a
missing-file error. The installed source hash matches the evaluated source.
Four synthetic before/after overlays were viewed locally: grid ambiguity is
restored and the two thin-note examples remain present. This visual check does
not establish exact line localization.

## Fixed whole-input comparison

| Development group | Baseline | Current | Complete outputs equal, excluding time |
| --- | ---: | ---: | ---: |
| Original views | 277/298 | 277/298 | 98/298 |
| Public controls | 65/65 | 65/65 | 65/65 |
| Additional public images | 70/70 | 70/70 | 65/70 |
| Rendered Jianpu controls | 80/80 | 80/80 | 80/80 |
| Mixed five-line/TAB guitar pages | 35/35 | 35/35 | 12/35 |

All five groups preserve every classification and previous passing case. Complete
outputs can differ because symbol evidence and selection can change; status
equality does not establish geometry equality. Every paired run checked the
final detector hash before and after execution. Fixed synthetic cases also
pass120/120. These remain viewed sources and transformed development views,
not a blind or independent real-image accuracy estimate. Machine-readable
counts are in [benchmark-grid-context.json](benchmark-grid-context.json).

Original320-pixel positives remain16/37; the other six positive transforms,
including640 pixels, remain37/37. Twenty-one320-pixel views still return absent.
No speedup is established: concurrent-run current/baseline medians were
531.88/507.54 ms (original),899.43/894.95 (public65),967.92/918.62 (public70),
160.19/159.50 (Jianpu80), and558.97/613.31 (guitar35). Retaining uncertainty can
require later retry stages that a false present previously skipped. Faint grid
context checks can also repeat a prepared view's thresholding per region;
caching that work remains a possible performance improvement.

## Limits

Bounded rails are geometric evidence, not proof of a table: real barlines can
share that shape. Symbol evidence is heuristic, not calibrated confidence or
complete transcription. Dense-dot/letter grids, missed low-resolution scores,
curved/occluded lines and broader real-camera cases still require work. The
detector does not transcribe notes, rhythm, clefs or lyrics. Private images,
overlays and per-source results remain in ignored local outputs. Keep the PR
draft and unmerged while remaining detection limitations are addressed.

A separate, unpromoted threshold6 cascade probe on the preceding candidate
produced no newly present cases in its limited37-positive/26-form subset. One
miss changed absent→uncertain. It is not included as an improvement here and
does not establish safety of a lower threshold on other images.
