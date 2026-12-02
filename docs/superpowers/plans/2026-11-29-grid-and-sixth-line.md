# Grid evidence and faint adjacent ruling

Continue the authorized image staff-presence work on the existing draft branch. The previous head `bef48f2` still reports three tax-form views as present, with separate uncertain controls and 27 low-resolution positive misses. Keep labels, original images and all earlier evaluations intact.

## Findings and implementation

One false-positive region contains a grid. Filled letter bodies survive the elliptical head opening and incorrectly override its grid ambiguity. A prototype requiring long side-attached stems passed 99 unit tests but changed two known 320-pixel positive views from present to uncertain: their quantized heads/stems do not remain separately resolved by the morphology. The prototype and its desired-but-unfulfilled grid-dot tests are retained locally and are not included in the candidate. This unresolved semantic evidence problem remains in Issue #3; the fixed positive corpus keeps its labels and both examples.

All three affected regions also have supported adjacent horizontal evidence outside the selected five rows. Binary line extraction misses it. Extend the existing sixth-line exclusion with the same grayscale support used for the five lines: reject if a nearby expected line above or below has greater than 70% coverage. Search within the existing source-pixel tolerance, capped below half a spacing so it cannot reach a selected staff line. At image boundaries use only available gap/background samples. Share the horizontal morphology across five-line and adjacent-line queries; retain short ledger fragments.

## Checks

- [x] Reproduce filled cell dots overriding a grid at spacings 8 and 18; observe both public-API tests fail before the fix.
- [x] Prototype upward/downward and detached-stem checks. Reproduce two real positive regressions and defer this unaccepted prototype; do not claim its desired grid-dot contract is implemented.
- [x] Reproduce a full-width faint sixth line above/below a five-line group; observe both fail before the fix. Preserve two short-ledger positive cases.
- [x] Independent review reproduced four additional border/quantization failures. Add those public-API cases before correcting one-sided background and tolerant adjacent-row sampling. All 98 candidate unit tests pass.
- [x] Inspect all affected public views and compare against frozen `bef48f2` on the full original298/public65/public70/Jianpu80 groups and synthetic120 cases. All five paired groups including guitar35 have no baseline-pass regressions. Original298 remains271, public65 improves59→65, public70/Jianpu80/guitar35 remain70/80/35; synthetic120 passes.
- [x] Pre-view all seven external mixed-notation guitar fixtures, pin present labels and commit hashes before inference. These are three synthetic exercise families with clean/degraded render variants, not camera photographs; evaluate 35 views without claiming independence.
- [x] Review with an independent reviewer; all eight public-API cases and162 boundary/scale/ledger/offset combinations pass.174 bundled/separate grayscale scores agree. Keep uncertain separate from absent and do not count present→uncertain as an absent-label success.
- [x] Build and independently install the wheel; both boundary cases and all three previously false-positive320 views are absent, and a mixed inverted page remains present.
- [ ] Commit/push and update draft PR #4 and issues. Verify CI for the exact new head.

This remains a geometric detector. Stem attachment is evidence rather than a music transcription or proof of semantic identity. Actual photos, low-resolution misses and processing cost remain part of the full active objective.
