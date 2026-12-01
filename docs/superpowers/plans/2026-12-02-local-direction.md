# Local direction retry implementation plan

> Execute inline using systematic debugging and test-driven development.

**Goal:** recover clear staff groups on pages with different local line directions.
**Architecture:** append a source-sampled local direction retry after all current views fail; preserve source grid/sixth-rule context.
**Tech stack:** existing Python, NumPy, OpenCV and Pillow.
**Spec:** docs/superpowers/specs/2026-12-02-local-direction.md

- [x] Add generic mixed-direction positive and ruling/grid negative regressions; verify baseline failures.
- [x] Add bounded local direction estimates and one-pass source affine retries; keep coordinate mapping and max residual configuration valid.
- [ ] Verify actual two-photo rotation results and existing suites with immutable source hashes; inspect overlays and performance.
- [ ] Independent review, fix findings, build/install verification, publish aggregate findings and push code/PR evidence.
