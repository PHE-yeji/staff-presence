# Center horizontal line-mask support

Continue from `901568e` on the existing experimental branch. Fix GitHub #5:
an even horizontal opening shifts x20..300 to x21..301 and excludes a thin
outer grid border from classification. A two-border grid must remain uncertain;
a borderless blank staff remains present. Preserve source coordinate conventions,
the threshold12→8 controller, original labels and private data.

- [x] Reproduce with failing black/faint, inverted/rotated grid tests and exact
  mask/output coordinate checks. Baseline:12 failed,1 passed.
- [x] Make the horizontal opening kernel odd and centered. Expanded full suite:134 passed.
- [x] Compare frozen baseline on original298/public65/public70/Jianpu80/guitar35
  and synthetic120; inspect classification regressions and changed geometry.
- [x] Independently review; build/install package and verify thin-grid, staff,
  faint fallback and error behavior outside the repository.
- [ ] Record aggregate results, commit, push, update PR #4 / issue #5 and verify
  exact-head CI. Keep broader optimization goal active while misses remain.

This intentionally changes primary geometry. Do not reuse the preceding
iteration's claim that all baseline-present complete outputs are identical.
Fixing a shifted anchor alone cannot resolve every visual grid ambiguity.
