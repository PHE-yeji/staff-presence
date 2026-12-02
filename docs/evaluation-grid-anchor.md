# Horizontal opening anchor — 2026-11-29

The even horizontal opening in `_line_mask` shifted extracted rules one pixel
right. For a white 320×180 input with thin rules at x20..300, y40/48/56/64/72,
and vertical borders at x20 and x300, the left border fell outside the candidate
band. Both black and gray-245 grids returned present with bbox [21,40,302,72].

The opening kernel is now rounded up to an odd length, matching the existing
centered grayscale opening. The same grids return uncertain with bbox
[20,40,301,72]; borderless blank staves remain present. This fixes the reproduced
GitHub #5 case on the experimental branch. The 3-pixel close remains unchanged;
it can still extend support near an image edge. This change is not a universal
endpoint or grid-ambiguity guarantee.

The current detector source SHA-256 is
`fe8f6b52b0832fb8f1f4ed906481bb98e950ec60b3735891d42d9b3a34962636`.
The frozen comparison baseline is commit
`901568eb05ceec91746945692d8b58e472a53113`.
Threshold12→8 ordering, raw-symbol preprocessing, labels, configuration and
dependencies are unchanged. Geometry intentionally changes where the original
kernel was even, so the previous iteration's complete-output-preservation claim
does not apply to this change.

## Reproduction and checks

The initial tests failed12/passed1 against the baseline for the expected anchor,
classification and coordinate reasons. Tests now cover exact mask support at
widths320/462/484, black/faint grids and borderless staves, inversion, quarter-turn
source coordinates and preprocessing diagnostics. All134 tests pass.
Independent review reproduced the root cause and checked the unchanged fallback
controller. Wheel/sdist build and an installed-wheel smoke run outside the
repository pass13/13, including black/faint outer-border grids, recovered faint
score inputs, tax forms and missing-file error handling. The installed detector
hash matches the evaluated source.

An additional72-case synthetic matrix uses widths320/484, line spacings4/8/16,
ink0/245, either two outer borders or no borders, and original/inverted/90°
variants. Rules run from x20 to width−20 inclusive and start at y40. Labels are
uncertain with borders and present without them. Baseline passes36/72; current
passes72/72 with no previous-pass regression. These are generated fixtures,
not independent real-world samples.

## Fixed whole-input comparison

| Development group | Baseline | Current | Complete outputs equal, excluding time |
| --- | ---: | ---: | ---: |
| Original views | 277/298 | 277/298 | 193/298 |
| Public controls | 65/65 | 65/65 | 65/65 |
| Additional public images | 70/70 | 70/70 | 67/70 |
| Rendered Jianpu controls | 80/80 | 80/80 | 80/80 |
| Mixed five-line/TAB guitar pages | 35/35 | 35/35 | 17/35 |

All statuses match the frozen baseline and there are no previous-pass
regressions. Some candidate/region data changes as expected. All five paired
runs verified a stable detector hash. Fixed synthetic cases also pass120/120.
Full aggregate counts and timing medians are in
[benchmark-grid-anchor.json](benchmark-grid-anchor.json). Timing was measured
under concurrent development runs; no speedup is established. These remain
viewed development sources and transformations, not a blind accuracy estimate.
The 320-pixel positive group remains16/37 and all other six positive transforms,
including640 pixels, remain37/37.

## Limits and next checks

Small-angle skewed thin grids remain problematic in both versions. Quarter-turn
tests do not prove arbitrary-angle robustness. The minimum opening length also
increases by one for even widths; the preceding grayscale opening already uses
odd lengths and accepted candidates require longer lines, but whole-input
regressions must still be checked.

Two changed guitar page overlays were viewed locally. Their boxes remain on
the visible five-line staves, while TAB rows remain outside those boxes. This
is a spot-check of two pages, not complete localization acceptance. Existing
low-resolution misses, dense-dot/letter grid ambiguity, line positions that can
partly follow slurs and broader camera controls still require work. No notes,
rhythm, clefs or lyrics are transcribed. Private inputs/overlays stay local.
