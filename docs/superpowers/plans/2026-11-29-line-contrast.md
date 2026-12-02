# Grayscale contrast follow-up

Continue the user's authorized detector improvement and GitHub tracking on the existing experimental branch. The previous draft recovers six low-resolution positives but introduces OpenCV color-noise false positives. Preserve every source label and keep private inputs local.

## Decision

Check proposed horizontal ridges in grayscale rather than rely exclusively on the closed binary mask. Within each scan window, bridge sparse original-pixel dropouts with a horizontal closing of `2*magnification+1`, then remove short symbols with a horizontal opening of six staff spaces (at least 20 pixels, centered odd kernel). For every proposed line, compare its ridge with the average ink halfway above and below. At least the configured `min_line_support` fraction of columns must have contrast greater than 8 grayscale levels. Apply this before deciding whether narrower windows are needed, so a rejected wide proposal cannot prevent a better local retry.

This preserves faint ridges and rejects flat filled bands; it does not assume equal line darkness or remove notes. A preliminary probe showed a stronger rule requiring contrast against both gaps individually rejects known quantized positives, so that rule is not adopted. No new classifier weights or dependency are added.

## Verification

- [x] Add failing tests for five faint ridges and four ridges plus a flat band; implement the private grayscale support helper and candidate filter.
- [x] Run the complete suite: 87 tests pass before full-image evaluation.
- [x] Independent review reproduced a sparse-dropout regression. Add both noted/unnoted public-API cases, observe their failures, then add gap closing in the evidence verifier. Add an 800-pixel-wide filled-band integration case that fails if proposal filtering is removed. The corrected complete suite passes 90 tests.
- [x] Independent re-review verified both fixes with in-memory mutations and checked 1×/2×/3× scale and nonzero window offsets. No additional blocking code defect was found; actual image limitations remain separate.
- [x] Freeze `2a53db6` as baseline. Keep detector source frozen during paired original298, rerendered-public65 and additional-public70 evaluation.
- [x] Select 16 external rendered Jianpu examples using eight evenly spaced sorted entries per family at a fixed source commit; view all before assigning absent labels. Keep raw images local, commit URLs/hashes and provenance only.
- [x] Finish all four full-image evaluations and the fixed120 synthetic checks; report every regression, uncertainty and remaining positive miss. Original298 stays271, public65 stays59, extra70 improves67→70, external Jianpu80 stays80. No baseline-pass regressions;27 low-resolution positive misses and3 present tax-form false positives remain.
- [x] Independently review the code, build/install the wheel and inspect actual results. Keep the old reports and unadopted probes.
- [ ] Commit/push and update draft PR #4 and issues #2/#3; verify CI for the new remote head.

## Benchmark environment

This round explicitly limits OpenCV to one thread inside evaluation processes; the same setting applies to current and baseline. Earlier concurrent measurements used another threading setting. Compare detection semantics and paired timing within this round, not raw timings between rounds. Runtime library defaults remain unchanged.

Keep the PR draft while the original table/text false positives and low-resolution misses remain. Passing unit tests is not a claim of whole-image accuracy or complete staff localization.
