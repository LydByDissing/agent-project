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

## Handover
