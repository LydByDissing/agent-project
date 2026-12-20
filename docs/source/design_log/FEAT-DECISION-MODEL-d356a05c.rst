FEAT-DECISION-MODEL Design Session — run d356a05c
=================================================

:Date: 2026-12-19
:Feature: FEAT-DECISION-MODEL
:Run: d356a05c
:c4_elements: decision_scorer ways_of_working_skill sdd_skills
:Requirements: FEAT-DECISION-MODEL REQ-DECISION-MODEL-001 REQ-DECISION-MODEL-002 REQ-DECISION-MODEL-003 REQ-DECISION-MODEL-004 REQ-DECISION-MODEL-005 REQ-DECISION-MODEL-006 REQ-DECISION-MODEL-007 REQ-DECISION-MODEL-008

Interview Transcript
--------------------

**User** (brief, with ``/sdd``): add a local decision model to
ways-of-working, phase 1 (record only): score every new decision entry
before review, never block work, hide scores until review, no data to
outside services, one evaluation command comparing three rankings, and a
dry run with 10 made-up entries. Use the ``decider`` tool on :9931 with
``kev-4b``.

**Agent** (findings): no ``decider`` tool or :9931 server here; Unsloth
Studio's SystemOne API answers on 127.0.0.1:8888 with Bearer auth (model
``laya-english``). The log uses ``Zone: decide|stop`` and list-item
fields, with no ID or Rule used. PostToolUse on Edit|Write misses Bash
appends.

**Agent**: Backend? Recommended: Studio SystemOne with a token from an env
var.

**User**: "1, can't we call it over MCP? Is already running. If now create
local .env and I mint a token for the running API."

**Agent**: An ``mcp_tool`` hook only templates arguments from the hook
input and is not documented as async, so it cannot build the payload in
the background (ADR-006). Using a git-ignored ``.env`` token.

**Agent**: Log format? **User**: Add ID + Rule used (Recommended).

**Agent**: Hook location? **User**: Plugin hook, opt-in (Recommended).

**Agent**: Baseline LLM? **User**: Local Qwen3-0.6B (Recommended).

Assumptions logged instead of asked
-----------------------------------

- Project: agent-project. Config ``docs/ways-of-working/decider.json``.
- ``.env``, scores.jsonl and decider.log are git-ignored.
- The truly-disconnected network check is run by the operator; the
  scorer proves it only uses loopback.
- Hook timeout 30 s; max_input_chars 6000 until the model's window is
  known.
