# Add a CSV export to the bd issue report

## Goal
Add a `--csv` flag to the issue report script that writes the same rows as CSV.

## Why
The operator pastes issue lists into a spreadsheet each week.

## Done when
- [ ] `--csv` writes a header row and one row per issue; tests cover it.

## Not in scope
- Changing the report's existing text output.
- Any other export format.

## When in doubt
- Simple over flexible; the standard library over new packages.

## Assumptions
- Output goes to stdout.

Budget: 1 hour or 20 steps, whichever comes first
Approved: 2026-12-19 by operator, sha256=0000000000000000000000000000000000000000000000000000000000000000, answer="Approve brief"

## Open questions

## Handover
