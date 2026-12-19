# Decision log

Append-only. Only the Reviewed: and Status: fields of an entry change.

### 2026-12-19 Convert return-value tests
- Chose: rename each returning `test_x` in tests/test_validation.py to `check_x` (still returns bool), add `def test_x(): assert check_x()`, and have `main()` call `check_x`
- Instead of: asserting inside `test_x` and catching AssertionError in `main()`
- Why: keeps the standalone runner's PASS/FAIL summary and exit code unchanged; smallest change that satisfies the brief's "When in doubt"
- Confidence: medium
- To undo: revert the commit on chore/pytest-return-warnings (one file)
- Zone: decide
- Reviewed: agreed ("Agree")
- Brief: docs/ways-of-working/briefs/2026-12-19-pytest-return-warnings.md

### 2026-12-19 AC6 schema resilience fails for real
- Chose: queued as open question Q1; test left failing, not weakened
- Instead of: fixing src/dsl_parser.py or the harness fixture
- Why: outside the brief ("Not in scope: rewriting the validation PoC"); fixing it changes product code
- Confidence: high
- To undo: n/a (no change made)
- Zone: stop
- Status: closed
- Reviewed: agreed ("xfail + bd issue (Recommended)")
- Brief: docs/ways-of-working/briefs/2026-12-19-pytest-return-warnings.md

### 2026-12-19 Make return-value warnings an error
- Chose: queued as open question Q2
- Instead of: editing pytest.ini filterwarnings
- Why: pytest.ini is in the protected set (rules.md Zones: Stop)
- Confidence: high
- To undo: n/a (no change made)
- Zone: stop
- Status: closed
- Reviewed: agreed ("Approve (Recommended)")
- Brief: docs/ways-of-working/briefs/2026-12-19-pytest-return-warnings.md

### 2026-12-19 Release test allows patch bumps
- ID: 2026-12-19-07
- Chose: tests/test_ways_of_working_release.py checks "same major, version greater than main" instead of "minor greater than main"
- Instead of: a minor bump (2.6.0) for a bug fix
- Why: the minor-bump assertion was for the release that introduced ways-of-working (REQ-WAYS-OF-WORKING-008, merged); it would block every patch release; the general bump rule still holds
- Confidence: medium
- To undo: restore the two assertion lines
- Zone: decide
- Rule used: Bump the plugin version with every behaviour change
- Reviewed: pending
- Brief: fix/reviews-protected-escape (operator: "Separate fix first")
