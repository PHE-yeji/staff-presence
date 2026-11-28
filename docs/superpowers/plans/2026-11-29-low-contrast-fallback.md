# Low-contrast fallback after the complete primary pass

Continue the authorized staff-presence improvement from `f9b4308`. Preserve the complete primary pass, labels, private images and GitHub history. Directly replacing threshold12 with8 previously recovered six low-resolution positives but lost two existing passes.

## Implementation decision

Run the unchanged scale/orientation sequence first. A primary present result returns without a lower-threshold search. Only when the full primary sequence has no present result, retry grayscale line extraction at8 using cached deskewed grayscale, raw binary, transforms and source-coordinate scales. Raw symbol and skew preprocessing remain at12. Stronger primary ambiguity wins ties. The lower threshold also applies to supplemental grayscale grid detection so faint grids do not become certain positives. Add `grayscale_threshold_offset:8` only when a retry result is selected, preserving primary diagnostics.

Extract the existing window loop into `_view_candidates` with default threshold12; `_scan_view` retains its existing return contract. Cache images only within one call and do not store pixels in returned results. No new dependencies or user configuration required.

## Acceptance

- [x] Add four faint staff polarity/orientation cases and a faint grid case; all five fail on the baseline. Keep faint four/six-line rulings absent.
- [x] Implement the fallback and pass the complete suite; retain all existing blank-staff, gray-grid, weak-sixth, boundary, sparse-dropout and invalid-input behavior.
- [x] Compare against frozen `f9b4308` on original298/public65/public70/Jianpu80/guitar35 plus synthetic120. Verify source hashes, all baseline present semantic outputs, new detections and every negative regression.
- [x] Inspect recovered overlays, independently review order/cache/grid behavior, build/install the wheel and measure additional cost.
- [ ] Push the reviewed result, update draft PR #4 and issues, and verify CI for the new remote head. Keep the whole goal active while known misses or ambiguities remain.

Caching avoids recomputing deskew and raw binarization for retries. It does not establish a speedup: negative images may require more searches and memory usage must remain bounded by prepared views for one input.

Validated result: original277/298; public65/65, extra70/70, Jianpu80/80,
guitar35/35, synthetic120/120; 115 unit tests. A flat-range guard skips work that
cannot pass the existing strict contrast check. Complete primary-present outputs
are preserved. Source-crop overlays show localization errors despite recovered
presence decisions. Twenty-one low-resolution misses, thin outer-grid-border
issue #5 and dot-grid ambiguity remain. Threshold6 is not adopted. See
`docs/evaluation-low-contrast-fallback.md` for evidence and cost.
