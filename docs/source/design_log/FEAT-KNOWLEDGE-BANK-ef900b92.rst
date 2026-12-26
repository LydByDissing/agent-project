FEAT-KNOWLEDGE-BANK Design Session — run ef900b92
==================================================

:Date: 2026-12-26
:Feature: FEAT-KNOWLEDGE-BANK
:Run: ef900b92
:c4_elements: sdd_orchestrator conductor docs_skill resolver topic_researcher advocate sdd_skills
:Requirements: FEAT-KNOWLEDGE-BANK REQ-KNOWLEDGE-BANK-001 REQ-KNOWLEDGE-BANK-002 REQ-KNOWLEDGE-BANK-003 REQ-KNOWLEDGE-BANK-004 REQ-KNOWLEDGE-BANK-005 REQ-KNOWLEDGE-BANK-006 REQ-KNOWLEDGE-BANK-007 ADR-009

Interview Transcript
--------------------

**User**: we should build in some topic analysier, that fires off before
asking questions to the operator; also before the interview. This is meant to
find enough information on a specific topic to ask better questions, but also
to help any subagent to have enough knowledge for problem solving later.
The conductor can start a search subagent mid run, before telling other
subagents to solve a task or debate a set of questions.
We should store each search result as part of the docs site for easy
retrieval. This is our knowledge bank, based on each topic.

**Agent**: Where may the topic researcher look? Options: repo, then web
(recommended); repo only; web if rules allow.

**User**: Repo, then web.

**Agent**: When should research run? Options: only when needed (recommended);
before every question; interview only.

**User**: Only when needed.

**Agent**: How should the knowledge bank be organised? Options: one page per
topic (recommended); one page per search.

**User**: One page per topic.

**Agent**: Should sub-agents debate questions? Options: debate hard ones
(recommended); debate every question; no debate yet.

**User**: Debate hard ones.

**Agent**: Do you approve this brief and spec, including edits to
``skills/**``, ``agents/**`` and ``.claude-plugin/plugin.json`` (3.1.0),
pushing the branch and opening a PR?

**User**: approve the brief and spec, start building
