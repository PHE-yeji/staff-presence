# Grid Context Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Prevent symbol-free cropped retries from overriding known grid ambiguity.
**Architecture:** Minimum symbol pixel-span check plus per-call source-region association.
**Tech Stack:** Existing Python, NumPy, OpenCV and Pillow; no added dependencies.
**Spec:** `docs/superpowers/specs/2026-11-29-grid-context.md`.

## Constraints and review focus

Keep labels and four statuses. Private inputs stay local. Preserve unrelated
music, borderless staff and connected-note evidence. Compare source coordinates
across orientation/scale, never global uncertainty or filename hints. Keep
threshold12→8 ordering and strict rank ties. Do not promote failed prototypes.

## Task: evidence resolution

- [x] Reproduce tilt regressions and local-symbol height issue before changes.
- [x] Add source-region association and mixed-input tests; verify expected failures.
- [x] Revert border-dilation prototype; implement association before ranking in
  both primary and fallback loops in `src/staff_presence/detector.py`.

Independent review required two additional corrections before promotion:
optional side-stem evidence for thin bodies on wide canvases, and an odd
bounded-rule opening for symmetric endpoint tolerance. Follow-up review also
required local pixel attachment for thin-body stem rescue. Full suite172/172
passes; rerun generated and whole-input checks for the final source hash.
Use final `*-v3` whole-input reports only; earlier candidates were not promoted.
- [x] Run full tests plus paired original298/public65/public70/Jianpu80/guitar35
  and synthetic120 against frozen `c931c1c`, checking source hashes.
- [x] Inspect changed detections, obtain independent review and build/install checks.
- [ ] Record evidence, commit, push, update PR #4/#6 and verify exact-head CI.

Tests live in `tests/test_skew_grid_heads.py` and `tests/test_grid_context.py`.
Aggregate reports belong in `docs/`; per-source files remain in ignored outputs.
