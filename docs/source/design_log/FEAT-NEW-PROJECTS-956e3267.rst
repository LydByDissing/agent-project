FEAT-NEW-PROJECTS Design Session — run 956e3267
===============================================

:Date: 2026-12-26
:Feature: FEAT-NEW-PROJECTS
:Run: 956e3267
:c4_elements: sdd_orchestrator docs_skill security_review conductor sdd_skills
:Requirements: FEAT-NEW-PROJECTS REQ-NEW-PROJECTS-001 REQ-NEW-PROJECTS-002 REQ-NEW-PROJECTS-003 REQ-NEW-PROJECTS-004 REQ-NEW-PROJECTS-005 REQ-NEW-PROJECTS-006 REQ-NEW-PROJECTS-007 ADR-010

Interview Transcript
--------------------

**User**: pr merged, we can now do the fixes using 3.1.0

**Agent**: How far should this fix go? Options: new projects and Windows
(recommended); new projects only; only the 3 known gaps.

**User**: New projects + Windows.

**Agent**: What should ``/sdd`` do with docs sites made by an older version?
Options: add missing parts (recommended); ask first; new sites only.

**User**: Ask first.

**Agent**: May the minimum sphinx-needs version be raised to 7.0? Options:
yes, both places (recommended); template only; no change.

**User**: Yes, both places.

**Agent**: How should it be proven before the PR? Options: fresh sample
project (recommended); full live run; automated tests only.

**User**: Fresh sample project.

**Agent**: Do you approve this brief and spec, including edits to the skills,
agents, hooks, MCP config, security gate scripts, tests and
``docs/requirements.txt``, pushing the branch and opening a PR?

**User**: approve the brief and spec, start building
