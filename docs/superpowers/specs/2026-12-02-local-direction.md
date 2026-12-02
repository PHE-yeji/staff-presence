# Local direction retry for photographed staff paper

Goal: recover staff presence when a photographed page has several local rule directions and the page-wide Hough median misses a clear five-line group. Scope remains five-line paper, including blank paper.

Diagnosis: the second supplied handwritten photo returns present at 12/24 rotations. Trace distinguishes missing line proposals from grid ambiguity. Top and bottom five-line groups have different slopes; local direction estimates recover a clear group without relaxing grid thresholds. Expanded rotation padding also changes useful scan widths.

Design: retain the complete existing search and every successful result. Only after exhaustion, estimate bounded residual directions from six page-content tiles of the four prepared orientations at native working scale. Sample each retry once from the source with an expanded affine transform. Scan content-aligned horizontal windows, retaining the entire vertical extent, source sixth-rule checks and shared grid context. Record the additional direction correction in diagnostics. No training, dependencies, or private image files added.

Validation: generic mixed-direction staff/ruling fixtures first fail on the baseline; negative six-rule and bordered-grid variants remain conservative. Compare both actual photos at 24 rotations with frozen baseline, full unit suite and existing public/generated controls. Record performance and remaining failures. Commit/push with draft PR tracking; do not merge.
