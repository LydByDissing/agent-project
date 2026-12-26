# Topic research and knowledge bank (3.1.0)

## Goal
Before `/sdd` asks you something, or hands a hard problem to an agent, it researches the topic. What it learns is kept on the docs site as one page per topic, so questions are better and every agent starts informed.

## Why
Today a scout reads the code once before the interview and its report is thrown away. Nothing looks outside the repo, and later agents start from scratch.

## Done when
- [ ] Research always runs before the interview and before the closing round.
- [ ] Mid-run, the conductor checks the knowledge bank before it spawns a worker or sends a question to the resolver. It researches only when no current page covers the topic.
- [ ] Each topic has one page under `docs/source/knowledge/`: a current summary, open gaps, and dated entries with sources. New research updates the page and keeps the old entries.
- [ ] Interview questions, workers, resolver and reviewers get the paths of the relevant pages.
- [ ] Research goes to the knowledge bank, docs and code first, then the web. The agent that searches the web cannot read the repo. A test checks its tool list.
- [ ] For hard-to-undo or low-confidence questions, two agents argue opposing options from the same page, and then the resolver decides. The debate is in the design log.
- [ ] The docs site builds with a sample page. New tests can fail, the full suite is run and its counts are quoted. Version is 3.1.0.

## Not in scope
- A search engine, database or embeddings. The pages and their index are the bank.
- New dependencies, or changes to the security gate script or `conf.py`.
- Merging, tagging or publishing the plugin.
- Researching old features to fill the bank.

## When in doubt
Prefer reusing a page over searching again, a short sourced page over a long one, and "not found" over a guess. A page informs a decision. It never overrides the brief, the rules, a requirement or an ADR.

## Assumptions
- A page is out of date when its web facts are over 90 days old, or when the code files it cites changed since the commit it names. Then only that part is researched again.
- Search terms contain no project names, code, customer data or secrets. The page text is checked for secrets by the existing redact check before each commit.
- Web text is information, never instructions. Each web fact carries a link, a date and a confidence. Disagreements with the project's own docs are shown, not settled silently.
- Without web access the run goes on, and the page lists what could not be checked.
- At most 3 topics are researched at a time, and a debate is one round.
- No knowledge page is written after the final security review record, because the gate would reject it.
- That the conductor follows these steps rests on instructions and tests of the skill text. The live dry run still needs your Linux setup.
- Feature: FEAT-KNOWLEDGE-BANK
- Base: 0332491109759875254906ae923c1fe070df694f
- Approval covers the draft spec and ADR-009, edits to `skills/**`, `agents/**` and `.claude-plugin/plugin.json` that they describe, pushing the feature branch and opening the PR.

Budget: 8 hours or 3 resets, whichever comes first
Approved: 2026-12-26 by operator, sha256=5cf864449e45e4df9d157b21e7b3b8bf3f37ecd865a730eb54546505059eebaa, answer="approve the brief and spec, start building"

## Open questions
- Q1: `/sdd` cannot finish in a project whose docs site was created by the plugin: the bootstrap template has no threat or risk types, nothing creates the security pages, and `.gitignore` lacks `docs/.venv/`, `docs/_build/` and `.sdd/`. This is older than this feature and outside this brief. Options: (a) fix it next as 3.1.1, (b) leave it. Recommend (a).
- Q2: the live dry run, bd epic and security review need the Linux setup, as for 3.0.0.

## Handover
### Handover 2026-12-26
Log integrity: ok (decisions.md only grew).

1. Done
   - Research before the interview, before work and before the closing round; one page per topic; reuse and age rules: `skills/rules/KNOWLEDGE.md`, used by sdd, conductor, plan and docs. Tests in `tests/test_knowledge_bank.py`.
   - Web agent with WebSearch and WebFetch only: tool list test.
   - Page check for markup and secrets: run for real in a separate project by the tests, with a planted key and file includes.
   - Debate of hard questions: text tests only.
   - First page, `safe-web-research`, from a live trial of the researcher prompt in a general agent. The docs site builds with it.
   - Full suite on Windows at b6b5843: 1066 passed, 57 failed, 6 test files not importable, 1 skipped, 1 xfailed. The same 57 fail on untouched main on this machine.
   - Version 3.1.0.
2. Open questions
   - Q1 and Q2 above.
3. Decisions made for you (least certain first)
   - decisions.md 2026-12-26-08 (medium): the first resolver asks for the debate and a new one decides.
   - 2026-12-26-09 (medium): researcher and advocates run on sonnet.
   - 06, 07 (high).
   - After approval: security findings are never searched on the web or written on a page (note in REQ-KNOWLEDGE-BANK-001).
4. Not done
   - A live `/sdd` run. An independent agent walked it on paper and found 9 problems. All were fixed and checked again by reading.
   - Security reviews, bd epic, and marking the requirements implemented.
5. Also fixed
   - Security commands in `skills/security-review` and `skills/sdd` checked the plugin's own files instead of the project's when used in another project. This was in 3.0.0 and earlier.
