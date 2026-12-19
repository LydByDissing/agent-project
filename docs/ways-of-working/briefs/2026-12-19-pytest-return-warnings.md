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
- Q1 (Stop: outside the brief, `src/`): AC6 schema resilience really fails. `security-check status preserved` is FAIL (`tests/test_validation.py:272`, parser `src/dsl_parser.py` or `SIMULATED_RESPONSES["t2"]` in `src/harness.py`). It was hidden by the return value. Options: (a) fix the parser or the fixture in a new brief, (b) mark the test `xfail(strict=True)` with a bd issue, (c) leave it red. Recommendation: (b) now plus a bd issue, then (a).
- Q2 (Stop: protected set, `pytest.ini`): make `PytestReturnNotNoneWarning` an error (`filterwarnings = error::pytest.PytestReturnNotNoneWarning`) so the pattern cannot return. Options: approve the pytest config edit / skip. Recommendation: approve.

## Handover
### 2026-12-19 block 1

Log integrity: ok (decisions.md only grew; no dependency, lockfile or settings changes).

**1. Done**
- No PytestReturnNotNoneWarning: done. `python3 -m pytest tests/ -q` → 1050 passed, 1 failed, 0 warnings (was 9 warnings). The failure is Q1.
- Converted tests can fail: done. Sabotage in a worktree (`check_round_trip_fidelity` returns False) → `test_round_trip_fidelity` fails.
- Runners keep exit codes: done. `tests/test_validation.py` exits 1 before and after (AC6 already failed); `tests/test_bd_pipeline.py` exits 0.

**2. Open questions**
- Q1 AC6 schema resilience really fails (`security-check status preserved`). (a) fix parser/fixture in a new brief, (b) `xfail(strict=True)` + bd issue now, (c) leave red. Recommend (b) then (a).
- Q2 make the warning an error in `pytest.ini` (protected set). Recommend approve.

**3. Decisions made for you** (least certain first)
- medium: test conversion = `check_*` helper + asserting `test_*` wrapper, instead of asserting in place and catching in `main()`. Undo: revert 4fba37a.

**4. Not done**
- AC6 is red on this branch until Q1 is answered.
- Process note: a `git stash` during a bd test run collided with `.beads/interactions.jsonl`; recovered, nothing lost. Avoid stash while bd writes its log.

Operator decisions (2026-12-19): decision "Convert return-value tests" — "Agree". Q1 — "xfail + bd issue (Recommended)": test_schema_resilience is xfail(strict=True), bug llm-dsl-khe3h. Q2 — "Approve (Recommended)": pytest.ini makes PytestReturnNotNoneWarning an error.
