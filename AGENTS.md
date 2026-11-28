# Repository workflow

The user requested on 2026-11-29 that subsequent changes to this project be
tracked on GitHub: https://github.com/PHE-yeji/staff-presence.

- Keep development on `codex/` branches and use descriptive Git commits.
- Run the checks appropriate to each change before pushing.
- Push completed changes to their remote branch; use pull requests for changes
  to `main` so the review, CI results, and rationale remain traceable.
- Preserve existing history and unrelated work. Do not force-push or reset
  branches without explicit authorization.
- Keep private score images, generated overlays, local datasets, virtual
  environments, and credentials out of Git. Commit reusable code, tests,
  evaluation methods, and aggregate findings.
- Describe actual verification and known detection limitations. Processing
  errors must not be reported as an absence of five-line staves.

