FEAT-WAYS-OF-WORKING Design Session — run 4664df0d
==================================================

:Date: 2026-12-19
:Feature: FEAT-WAYS-OF-WORKING
:Run: 4664df0d
:c4_elements: ways_of_working_skill sdd_orchestrator sdd_skills
:Requirements: FEAT-WAYS-OF-WORKING REQ-WAYS-OF-WORKING-001 REQ-WAYS-OF-WORKING-002 REQ-WAYS-OF-WORKING-003 REQ-WAYS-OF-WORKING-004 REQ-WAYS-OF-WORKING-005 REQ-WAYS-OF-WORKING-006 REQ-WAYS-OF-WORKING-007 REQ-WAYS-OF-WORKING-008 REQ-WAYS-OF-WORKING-009 REQ-WAYS-OF-WORKING-010 REQ-WAYS-OF-WORKING-011

Interview Transcript
--------------------

**User** (brief, given with ``/sdd adding ways of working to this skill``):
a full brief for a "ways-of-working" skill with Goal, Why, Done when, Not in
scope and When in doubt, four modes (start, work, review, learn), three
zones (Free, Decide and log, Stop), the decision log and rule formats, a
suggested file structure, and a dry run. The brief is the first worked
example of the format the skill produces.

**Agent**: Where should the skill live? Options: a plugin skill
``skills/ways-of-working/`` invoked as ``/agent-project:ways-of-working``
(recommended); personal ``~/.claude/skills``; a mode of ``/sdd``.

**User**: Plugin skill.

**Agent**: Which project should the dry run and the first ``rules.md`` use?
Recommended: agent-project itself.

**User**: agent-project.

**Agent**: What belongs in agent-project's Stop zone on top of the defaults?
Options: push or merge to main; protected-set edits; public GitHub writes;
marketplace publish.

**User**: Push or merge to main, protected-set edits, marketplace publish.
Public GitHub writes are not in the Stop zone.

**Agent**: Confirm the SDD base commit. Recommended: 508b2ec (main HEAD).

**User**: 508b2ec.

**User** (while the docs were being written): I usually start work by
calling ``/sdd``, so the ways-of-working skill must be triggered when it
runs. A project's guardrails must be in place in the project docs before
work can start, and we must keep adding to them as we discover new rules and
guidelines.

**Agent**: Captured as REQ-WAYS-OF-WORKING-009 (approved guardrails are
required before ``/sdd`` or ``work`` starts, with a new ``guardrails``
mode), REQ-010 (``/sdd`` follows the zones and the decision log between
gates) and REQ-011 (rules are proposed at gates the operator already
attends, and saved only when approved).

Assumptions logged instead of asked
-----------------------------------

- FEAT-ID is FEAT-WAYS-OF-WORKING.
- "One page" means 60 lines of content or fewer; "five minutes" means a
  handover of 600 words or fewer.
- Open questions and handovers live in the brief file, so one file holds a
  block of work.
- Guardrail setup and enforcement proposals are a fifth mode,
  ``guardrails``, run automatically when guardrails are missing.
- In ``/sdd``, rule proposals happen at the arch-review approval gate
  (the last gate before security-review), not as a new stop.
- Worker sub-agents keep their contract. The conductor logs decisions on
  their behalf.
- The version bump in ``.claude-plugin/plugin.json`` is allowed, although
  the directory is in the Stop zone, because the project's memory requires it
  for every behaviour change.
