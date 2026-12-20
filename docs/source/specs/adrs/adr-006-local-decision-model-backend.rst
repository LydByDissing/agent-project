ADR-006: Local Decision Model via Unsloth Studio's SystemOne HTTP API
=====================================================================

.. adr:: Local decision model via Unsloth Studio's SystemOne HTTP API
   :id: ADR-006
   :status: superseded
   :c4_scope: decision_scorer ways_of_working_skill

   **Superseded** by ADR-007 as the default backend; Studio remains a
   supported ``studio`` profile.

   **Context**: FEAT-DECISION-MODEL scores decision-log entries with a
   locally hosted decision model, from a background hook. The brief named a
   ``decider`` tool on ``127.0.0.1:9931``; that tool is not installed. Unsloth
   Studio runs on the operator's machine (``127.0.0.1:8888``) and serves a
   decision API (SystemOne) at ``POST /v1/systemone`` with Bearer auth, typed
   questions (``noul`` yes/no probability, ``choice``, ``score``) and
   ``GET /api/health``. Claude Code reaches the same API over MCP.

   **Decision**: The scorer calls ``POST /v1/systemone`` over loopback HTTP
   with a token from ``WOW_DECIDER_TOKEN`` or the project's git-ignored
   ``.env``. The address, model and limits live in
   ``docs/ways-of-working/decider.json``. Device comes from
   ``GET /api/settings/systemone`` (``loaded_device``).

   **Rationale**: A background hook runs outside the conversation and cannot
   use Claude's MCP session. An ``mcp_tool`` hook only templates arguments
   from the hook input, so it cannot build the per-entry payload, and it is
   not documented as async. HTTP with a token keeps the scorer a plain
   script, independent of how or where Studio runs the model.

   **Consequences**: The operator mints a token for the running API and
   puts it in ``.env``. Swapping the model or backend means editing
   decider.json only. If Studio is down, scoring silently does nothing.

   **Alternatives considered**:

   - The ``decider`` tool on :9931 — rejected: not installed.
   - An ``mcp_tool`` hook — rejected: no computed arguments, not async.
   - Studio with auth turned off — rejected: weakens the local API for
     every other caller.
