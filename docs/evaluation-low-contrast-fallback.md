# Low-contrast fallback evaluation — 2026-11-29

The complete threshold-12 scale/orientation pass runs first. Only if it finds no
present result does grayscale extraction retry at threshold 8, using prepared
images cached within the call. Raw symbol/skew preprocessing stays at 12.
Supplemental grayscale grid checks use the selected retry threshold too.
Strict rank improvement preserves primary uncertainty on ties.

When selected, retry evidence adds `grayscale_threshold_offset: 8`. Its absence
means primary evidence was selected; it does not establish that no retry ran.
No dependency, label, or public configuration changes are required.

## Fixed development comparisons

Frozen baseline: `f9b43080a7cbca2d47e515d0da665a8d955dabde`.
Detector SHA-256: `5ba63ee744833c61ec4d57de24eab29e6e955158faa4ecc7742cb00a2357ba19`.
All paired runs verified unchanged source hashes. Aggregate machine-readable
results are in [benchmark-low-contrast-fallback.json](benchmark-low-contrast-fallback.json).

| Group | Baseline | Current | Complete outputs equal, excluding time |
| --- | ---: | ---: | ---: |
| Original views | 271/298 | 277/298 | 292/298 |
| Public controls | 65/65 | 65/65 | 65/65 |
| Additional public images | 70/70 | 70/70 | 70/70 |
| Rendered Jianpu controls | 80/80 | 80/80 | 80/80 |
| Mixed five-line/TAB guitar pages | 35/35 | 35/35 | 35/35 |

No baseline-pass regressions occurred. Every baseline-present output remains
identical, excluding elapsed time. The original group's only six changed
outputs are recovered positives. Its 320-pixel group improves from 10/37 to
16/37; the other six positive transforms, including 640 pixels, each pass 37/37.
The original negative views have zero present false positives. Separately,
120/120 fixed synthetic cases pass.

The recovered six views come from five pages of the Chishui score and one page
of Yingshanhong. First-present region overlays were viewed on the small inputs
and mapped onto original source crops. They cover score areas, but several
reported lines are visibly offset or partly follow a slur. These are recovered
image-level presence decisions, not evidence of accurate five-line localization
or complete staff coverage. Private images, overlays and per-source paths remain
in ignored local outputs.

The groups reuse viewed development sources and transformations. They are not
independent pages, blind validation, or a general accuracy estimate. Jianpu
controls are rendered; guitar controls are mixed-notation positives, not pure
TAB negatives or camera photographs.

## Verification and cost

The 115-test suite covers fallback ordering, strict tie selection, faint staff
polarity/orientation, grid ambiguity, four/six-line rejection, error handling,
source coordinates and full-output comparisons. Deliberate order/tie mutations
are caught by the tests. Independent review checked the cached data, controller
and flat guard. Wheel/sdist build and an independent installed-wheel smoke run
outside the repository pass; 10/10 smoke statuses match expectations, and the
installed detector hash matches the evaluated source.

A normalized grayscale range of at most 8 cannot satisfy the existing strict
line contrast greater than 8. Such inputs now skip scans after normal validation
and normalization. Tests include white, black, gradient backgrounds, input
errors and a genuine 9-level faint staff. This does not relabel faint staves.
For an 899×899 uniform-white image, three rotating-order, single-thread runs
gave median times of 1073.68 ms for the baseline and 4.06 ms for the guard, with
identical semantic output. This is a targeted flat-input improvement.

Non-flat negatives can be slower because they run the fallback. Concurrent-run
median current/baseline times were 727.49/673.40 ms (original), 1841.79/1429.80
(public65), 1717.22/1104.25 (public70), 230.00/175.72 (Jianpu80), and
716.19/809.68 (guitar35). These measurements establish no overall speedup.
An 899×899 non-flat probe cached 45,259,256 pixel bytes across six prepared
views; a 2600×2600 probe cached 27,040,000 bytes across two. Weak references
showed no cached pixels surviving return. These are logical pixel-buffer bytes,
not measured total process peak memory.

## Remaining work

Twenty-one positive views still return absent at a 320-pixel long side.
Thin two-border grids can still return present because an even horizontal
morphology kernel shifts support away from a border (GitHub issue #5).
Dense dots or letter shapes can also override grid ambiguity. These remain open;
the passing fixed control sets do not resolve them.

A threshold-6 probe recovered two further views in a limited subset, but was
not adopted or included in these results. Address the grid anchor first, then
evaluate any further fallback against all current passes and negatives.
Keep PR #4 draft and unmerged. This detector performs no note, rhythm, clef or
lyric transcription.
