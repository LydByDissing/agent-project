# Autonomous /sdd (3.0.0)

## Goal
Make `/sdd` run from one thorough interview to a finished PR. Agents settle the questions that come up in between, inside the project's approved rules, and every answer is documented on the docs site.

## Why
Today `/sdd` stops at docs, plan, arch-review and two security gates, plus smaller confirmations. Most of those could be settled from the intent, the rules and the docs. Your time should go into the intent at the start and the few decisions only you can make.

## Done when
- [ ] `/sdd` has one planned approval, the intent brief, and at most one closing decision round before the PR. Doc-contract tests show no other operator question in sdd, docs, plan, conductor, arch-review or security-review.
- [ ] A read-only resolver agent answers later questions. Each answer is in the design log and `decisions.md`, marked as the agent's and never as yours.
- [ ] The main agent reads docs, briefs and result blocks only. Scouts, workers, verifiers and reviewers do all reading and writing of code.
- [ ] Requirements, C4 docs and ADRs are still written and built for every feature, and an independent reviewer checks them against the brief.
- [ ] Only you can accept a risk, dismiss a finding, accept a protected-path change or allow a Stop item. A negative test shows the post gate still rejects an agent's decision.
- [ ] The full test suite is run and its counts are quoted. Version is 3.0.0.
- [ ] A dry run on a small sample feature reaches the closing round without an unplanned question.

## Not in scope
- Merging, tagging or publishing the plugin.
- Using decision-model scores to answer questions.
- New dependencies. Changes to the Learn App or the decider.
- Keeping the old gated `/sdd` as an option.

## When in doubt
Prefer the reversible choice, log it and go on. Prefer the brief over the rules' silence, and the simpler design over the more general one. Never trade away the security record.

## Assumptions
- The interview takes as many rounds as it needs, and ends with foreseeable Stop items (dependencies, auth, data).
- A low-confidence answer that is easy to undo is still taken, and listed first in the handover.
- After 3 failed review rounds or 3 resets, the item is parked with what depends on it. The run does not ask mid-way.
- The "main agent reads no code" rule rests on instructions and tests of the skill text, not on a technical block.
- This change is built from this brief, not by running the old `/sdd`. Base: 6f93825.
- Approval covers the draft spec and ADR-008, and edits to `skills/**`, `agents/**`, `.claude-plugin/plugin.json` and `scripts/security_gate_lib.py` that they describe. You accept those paths one by one at the post security review.

Budget: 8 hours or 120 steps, whichever comes first
Approved: 2026-12-26 by operator, sha256=00d9df661b40bb797643be050b6da6a61a886d2852819595dc01454027787c26, answer="approve the brief and spec, start building"

## Open questions
- Q1: the live dry run, the bd epic and the security review need the Linux setup (bd here is 0.49.6 and cannot load the issues; `python3` and `fcntl` are missing). Options: (a) run them there before merging, (b) merge first. Recommend (a).

## Handover
### Handover 2026-12-26
Log integrity: ok (decisions.md only grew).

1. Done
   - One approval and one closing round: contract tests with mutation controls in `tests/test_autonomous_sdd.py`.
   - Resolver, phase reviewer, verifier; answers labelled as the agent's: same tests.
   - Main agent reads docs only: stated in sdd, conductor, arch-review and security-review. Rests on instructions.
   - Risk stays with the operator: negative gate tests for deferral at post, a changed status, a threat added as resolved, and `:supersedes:`.
   - Version 3.0.0. Docs build passes.
   - Full suite on Windows at 3cb7850: 1022 passed, 58 failed, 6 test files not importable, 1 skipped, 1 xfailed. 57 of the 58 also fail on untouched main on this machine. The other was a regression, fixed in 67529ba; the security, autonomy and ways-of-working skill tests were rerun after it.
2. Open questions
   - Q1 above.
3. Decisions made for you (least certain first)
   - decisions.md 2026-12-26-01 (medium): the closing round always asks you to accept the security record.
   - 2026-12-26-04 (medium): resolver and phase reviewer run on opus.
   - 02, 03, 05 (high).
4. Not done
   - Live dry run. An independent agent walked a sample feature through the text twice instead. It found 15 problems, then 7; all were addressed, but the last 7 fixes were not walked again.
   - Security design and post reviews, bd epic, and marking the requirements implemented.

Operator decision (2026-12-26): Q1 — "do not have access here. we can always go back to previous commit": merge without the Linux checks first. The live dry run, bd epic and security review remain open follow-ups.
