# Homework Rotation Implementation Plan

> **For agentic workers:** Use executing-plans for this implementation.

**Goal:** Detect staff paper in homework photos at arbitrary in-plane rotation.
**Architecture:** Complete existing search first, then diagonal expanded views.
**Tech stack:** Existing NumPy/OpenCV/Pillow, no new weights or service.
**Spec:** `docs/superpowers/specs/2026-12-01-homework-rotation.md`.

## Constraints and review focus

Preserve four statuses, blank staff positives, source coordinates and private
inputs. Do not conflate rotation with all perspective poses or presence with
completed homework. Keep original positive decisions. Measure negative retry
cost and grid ambiguity; defaults must cover gaps between old direction ranges.

- [x] Add diagonal homework and affine-coordinate tests and verify failures.
- [x] Add0/90 then45/135 complete C12→C8 stages; preserve grid context and ties.
- [x] Test dense angular sweep, handwriting-like marks, photo distortions and
  non-score negatives. Add reusable homework evaluation with fixed fixture seed.
- [x] Run old real/public sets, unit suite, build/install smoke and independent
  review. Inspect image overlays and any new detections/regressions.
- [x] Prepare aggregate report and GitHub delivery records.

Delivery uses the authorized existing branch and draft PR#4. Push the checked
commit, update PR#4 and issues#7/#8, then attach terminal exact-head CI evidence
to the PR conversation so the verification does not require another docs commit.

Review-driven checks also cover corner placement, erased faint sixth rules,
shared stem aliases, three separate pen strokes, staggered short marks, faint
rails and coordinate transforms. Keep exploratory intermediate v10/v11/v12
results local; final reports require unchanged final detector hashes. Existing
source/student-photo limitations are not waived by generated-view results.
