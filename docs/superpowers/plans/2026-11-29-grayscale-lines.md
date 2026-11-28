# Grayscale staff-line recovery implementation plan

> **For agentic workers:** Execute in this session under the user's existing authorization to continue testing, improving and pushing changes.

**Goal:** Recover faint continuous staves and stop treating joined letter baselines as lines.

**Architecture:** Retain the geometric matcher and original coordinate mapping. Extract grayscale horizontal runs before thresholding, preserve gaps during magnification, and keep the existing vertical grid and notehead evidence separate.

**Tech Stack:** Existing NumPy, Pillow, OpenCV and pytest; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-29-grayscale-lines-design.md`

## Constraints and review focus

- Keep private images and output reports local, commit reusable tests and aggregate results.
- Preserve labels and distinguish absent, uncertain and processing errors.
- Check blank staff paper, disconnected glyph strokes, faint lines near dark notes, complete vertical grids, and source-coordinate bounds.
- Run original-size and transformed scores; passing resized views alone does not establish general accuracy.

## Task 1: Grayscale line extraction and validation

- [x] Add `tests/test_gray_lines.py`: four disconnected-baseline cases must be absent; two faint staves near dark notes must be present with bounded coordinates.
- [x] Run the new tests against `8d51649`; confirm six behavioral assertion failures.
- [x] Modify `_scan_view` and add `_scan_gray` in `src/staff_presence/detector.py`. Keep the public API and matcher thresholds; change small-image magnification to nearest-neighbor.
- [x] Add failing boundary-grid and faint-grid regressions from independent review. Center the added opening and validate full-band grayscale columns; retain the existing downsampled-note assertion unchanged.
- [x] Reproduce nearest-neighbor quantization regressions with a short five/six-line pair; scale absolute tolerances in original-pixel units.
- [x] Run the complete pytest suite (85 passed); rerun the original synthetic evaluator for final code.

## Task 2: Expanded public evaluation and GitHub record

- [x] Extend `scripts/evaluate_public_views.py` to accept the hash-pinned image manifest produced by the public-source downloader, including PDF-rendered pages. Regression tests cover all three labels, actual downsampling dimensions and changed-image rejection.
- [x] Compare against a frozen `8d51649` detector on the fixed 298 views, extra 70 public views and hash-verified rerendered controls at five transforms. Detector hash stable in all runs.
- [x] Inspect all six newly detected source regions and every baseline-pass regression; record results and limitations in `docs/evaluation-gray-experimental.md` and aggregate JSON.
- [x] Obtain an independent code review and fix both reproduced grid defects; expanded public image regressions remain unresolved.
- [ ] Commit and push the experimental branch separately. Open a draft PR based on the prior robustness branch, preserve PR #1 at its verified head, and update issues #2/#3. Confirm checks for the new remote head.

## Integration decision

The original 298-view group improves to 271/298 without baseline-pass regressions, but the public noise image gains false positives. The rerendered 65-view control group improves in aggregate while also gaining two baseline-pass failures. The experiment therefore stays unmerged and must not replace the previous reviewed candidate. Remaining defects and timing overhead are explicit acceptance work, not waived by passing unit tests.
