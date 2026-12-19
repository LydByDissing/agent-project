# Stop tests from hiding failures behind return values

## Goal
Make the 9 tests that return a value instead of asserting (PytestReturnNotNoneWarning) fail when their check fails, and remove the warnings.

## Why
`tests/test_validation.py` returns `all_pass` from 7 tests; pytest ignores the value, so a failing acceptance check passes silently. The warnings are noise in every run.

## Done when
- [ ] `python3 -m pytest tests/ -q` shows no PytestReturnNotNoneWarning, and the counts are quoted.
- [ ] Each converted test fails when its check fails (sabotage in a worktree).
- [ ] `python3 tests/test_validation.py` and `python3 tests/test_bd_pipeline.py` still run as scripts with the same exit codes.

## Not in scope
- Rewriting the validation PoC or its token report.
- Changing pytest configuration (protected set).

## When in doubt
- The smallest change that keeps the standalone runners working.
- A logged assumption over a question if it is easy to undo.

## Assumptions
- Work on branch `chore/pytest-return-warnings` off `feat/ways-of-working`.
- `test_end_to_end` returns True and is not counted; it is converted the same way.

Budget: 1 hour or 20 steps, whichever comes first
Approved: 2026-12-19 by operator, sha256=f13df0135c031074b3545013f12eafda7b688b936d798ec6857a2f123f9b9494, answer="Approve brief"

## Open questions

## Handover
