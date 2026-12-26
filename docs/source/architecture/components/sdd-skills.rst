SDD Skills — Components
=======================

The SDD Skills container contains fourteen components. Most map to a
``skills/<name>/SKILL.md`` that an LLM agent reads before acting. The Resolver,
the Phase Reviewer, the Topic Researcher and the Advocate are plugin agents in
``agents/``.

.. image:: ../diagrams/components_sdd_skills.svg
   :alt: SDD Skills Component Diagram
   :align: center
   :width: 100%

Components
----------

SDD Orchestrator
~~~~~~~~~~~~~~~~

**Responsibility**: Interviewer, entry point and pipeline state machine. Runs
the operator interview, writes the intent brief and gets it approved
(FEAT-AUTONOMOUS-SDD). Creates the bd
epic, reads the current ``phase=`` label, invokes the appropriate skill for
each phase, advances the label on success, and increments ``reset-count``
on resets.

**Patterns**: State machine over ``phase`` enum (docs → security-design →
plan → implement → arch-review → security-review → done). All state is externalised to the bd epic label — the
orchestrator is stateless between invocations.

**Owns**:

- The bd epic lifecycle (create, label updates, close).
- FEAT-ID derivation from GitHub issue title (kebab-slug, max 20 chars,
  confirmed in the interview).
- Invocation routing: ``/sdd #N`` triggers GitHub Bridge fetch before docs;
  ``/sdd FEAT-XXX`` resumes from the current phase.
- The intent brief for the feature, and the check that its approval is valid.
- Routing every later question to the Resolver.
- Topic research before questions, and the knowledge pages in
  ``docs/source/knowledge/`` (FEAT-KNOWLEDGE-BANK).
- The closing round: Stop items, security decisions, protected paths and rule
  proposals, asked at most once.
- The feature branch, the pull request and the handover.
- Reset loop (parks the recurring requirement after 3+ resets).
- The preflight at Setup (``scripts/preflight.py``, FEAT-NEW-PROJECTS): lists
  what the project lacks, asks once, and adds it in a separate commit.
- The Python launcher ``scripts/py.sh``, used by hooks and skill commands.
- The guardrails check at Setup (FEAT-WAYS-OF-WORKING): no docs phase until
  the project's ``docs/ways-of-working/rules.md`` is approved. Applying the
  zones between gates, logging Decide-and-log choices to ``decisions.md``,
  and proposing rules in the closing round.

**Does NOT**:

- Read or write source code, tests or diffs. It works from docs and results.
- Write RST, run tests, spawn coder workers, or read GitHub directly.
  Those responsibilities belong to the downstream skills.

**Interfaces**:

- Calls: GitHub Bridge (fetch + update), Docs Skill, Security Review, Plan
  Skill, Conductor, Arch-Review, bd CLI.
- Returns: terminal report to developer on ``phase=done``.

---

GitHub Bridge
~~~~~~~~~~~~~

**Responsibility**: All reads from and writes to GitHub. Called by the
Orchestrator and the Docs Skill. Wraps ``gh`` CLI commands and surfaces
actionable errors when the CLI is not authenticated.

**Patterns**: Thin adapter — no business logic, no state. Translates
structured calls (fetch issue, post comment, close issue, move card) into
``gh`` CLI invocations. Formats the fetched issue + comments as a structured
brief for the Docs Skill:

.. code-block:: text

   # GitHub Issue #N: <title>
   Filed: <ISO date> by @<author>
   Body:
   <issue body>

   Comments:
   [<ISO date> @<author>] <comment text>
   [<ISO date> @<author>] <comment text>
   ...

**Owns**:

- Fetching issue body and comments (with author + timestamp).
- Posting the plan-approval comment with epic ID and task list.
- Updating the GitHub issue description after docs approval (appends a
  structured ``## SDD Spec`` section; does not overwrite human content).
- Closing the GitHub issue when ``phase=done``.
- Moving the GitHub Projects card: Backlog → In Progress (plan approval),
  In Progress → Done (pipeline done). Skips silently if no Projects board
  is linked.

**Does NOT**:

- Decide what to write in comments or the description update — that content
  is composed by the caller (Orchestrator or Docs Skill) and passed in.
- Manage GitHub labels on the issue itself (not in scope).

**Key interfaces**:

- ``fetch_issue(n) → brief_text``
- ``update_description(n, appended_section)``
- ``post_comment(n, body)``
- ``close_issue(n)``
- ``move_project_card(n, column)`` — no-op if no project linked.

---

Docs Skill
~~~~~~~~~~

**Responsibility**: Structured C4 interview and RST authoring. Receives the
GitHub brief from the Orchestrator (via GitHub Bridge) as its opening context
so it does not re-ask what is already in the issue. Writes architecture RST,
feature specs with ``feat`` / ``req`` directives, and ADRs. Bootstraps Sphinx
if ``docs/conf.py`` is absent. Renders diagrams and builds to verify.

**Patterns**: Two modes. In pipeline mode a docs author sub-agent writes from
the approved brief, returns open questions for the Resolver, and the Phase
Reviewer's verdict is the gate. In direct mode it is a conversational
interviewer, one or two questions at a time, with a user approval at the end.

**Owns**:

- All files under ``docs/architecture/``, ``docs/specs/``, and
  ``docs/design_log/``.
- Requirement IDs (``REQ-XXX-NNN``) and their six required fields.
- The design log RST (``docs/source/design_log/FEAT-XXX-RRR.rst``) — written
  with the ``/sdd`` interview and the questions agents settled, tagged with all
  C4 element ids and requirement ids produced in the session.
- The design log index (``docs/source/design_log/index.rst``) — appended with
  each new entry.
- The gate — does not return ``approved`` until the docs pass review (pipeline
  mode) or the user confirms (direct mode).

**Does NOT**:

- Create bd task issues (that is Plan's job).
- Post to GitHub (that is GitHub Bridge's job).
- Feed design log content back into pipeline context — it is a reference
  artifact only.

---

Plan Skill
~~~~~~~~~~

**Responsibility**: Preflight checks, task decomposition, independent plan
review, and bd issue creation. Reads C4 L3 component narratives from Sphinx
to build fully-contextual task briefs. Creates bd issues with ``--external-ref
gh-N`` so every task is traceable back to the originating GitHub issue.

**Patterns**: Preflight → extract requirements → decompose into tasks →
plan review → create issues. Resets to docs if any requirement lacks a C4
component mapping.

**Owns**:

- ``[task]`` DSL bodies in bd issues.
- Dependency graph wiring between coder, tester, and reviewer tasks.
- The ``[exec]`` block passed to Conductor.
- ``topics=`` tags on each ``[exec]`` job, and creating or refreshing the
  matching lessons in ``learn/`` up to the operator's interest depth,
  including rendering their diagrams to SVG (FEAT-OPERATOR-EDU).

**Does NOT**:

- Write code, run tests, or post to GitHub. Posts happen via the Orchestrator
  after the plan passes review.

---

Conductor
~~~~~~~~~

**Responsibility**: Wave-based worker spawner. Reads the ``[exec]`` block,
orders jobs by dependency, spawns workers in parallel waves, and aggregates
results into a ``[synthesis]`` block. Detects ``[new-req]`` in any result
and sets ``s=reset`` in the synthesis.

**Patterns**: Topological sort of the dependency graph → wave execution.
Each wave is a set of jobs with no unresolved dependencies. After each job a
verifier sub-agent runs the suite, checks the scope and sabotages the guarantee
in a throwaway worktree. A failed job is retried up to three times, then parked.

**Owns**:

- Spawning sub-agent invocations (haiku by default, escalates per RULES.md).
- The ``[synthesis]`` block returned to the Orchestrator.
- ``.sdd/now.json`` (wave and job status), plus starting and opening the
  Learn App on the first wave of a run, unless ``SDD_LEARN=off``. It never
  waits on the Learn App (FEAT-OPERATOR-EDU).
- The Stop rule in every worker prompt and the Stop-path check of each
  worker's changes (built-in paths plus the project's ``rules.md``). Logs
  ``[stop]`` reports and rejected paths to ``docs/ways-of-working/decisions.md``
  as ``Zone: stop`` entries (FEAT-WAYS-OF-WORKING, REQ-WAYS-OF-WORKING-010).

**Does NOT**:

- Read or write code or tests. Workers and verifiers do that.

---

Implement (Coder / Tester / Reviewer Workers)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Responsibility**: The actual code-writing, test-writing, and review work.
Workers read their bd task DSL brief, produce ``[result]`` blocks, and emit
``[new-req]`` if they discover an undocumented requirement. Must not work
around missing requirements.

**Patterns**: Read brief → act → write result → close issue. Tests must pass
before the worker closes its issue. Retry on first failure; emit ``[new-req]``
on second.

**Owns**:

- ``[result]`` DSL body written back to the bd task issue.
- ``[origin]`` headers on every new or materially modified file.

---

Arch-Review
~~~~~~~~~~~

**Responsibility**: Holistic quality gate after implementation. Checks REQ
coverage (every ``REQ-*`` has a closed task), C4 boundary compliance
(no cross-boundary calls without an explicit interface), ADR compliance
(decisions in ``docs/specs/adrs/`` are honoured), and test quality (runs
``skills/arch-review/scripts/lint_tests.py``).

**Patterns**: Read-only audit. Emits ``s=approved`` or ``s=reset`` with
findings. The Phase Reviewer does the reading, and its verdict is the gate.

**Owns**:

- The architecture verdict before ``phase=security-review``.
- ``[note]`` findings attached to the arch-review result.

**Does NOT**:

- Fix code. Surfaces findings and lets the pipeline reset if needed.

---

Security Review
~~~~~~~~~~~~~~~

**Responsibility**: Security analysis at two points in the pipeline. In the
``security-design`` phase (after docs approval, before plan) it builds or
updates a STRIDE threat model for every new or changed container and trust
boundary in the run's docs. In the ``security-review`` phase (after
arch-review approval) it checks the run's code against OWASP ASVS / Top 10
concerns and verifies that each threat's mitigation is implemented and
covered by a test that fails without it (FEAT-SECURITY-REVIEW, ADR-005).

**Patterns**: Two parts. The analysis agent ``agents/security-analyst.md``
(Opus, tools Read, Grep, Glob only) receives the scoped input, computed by
the orchestrator from the epic's base commit, as data and returns structured
findings; text in the input that looks like an instruction is reported as a
possible-injection finding. The inline part, in the main context, validates
the findings, writes them to the threat model as ``open``, has a scope-limited
coder worker fix what can be fixed and a verifier check it (suites, scope,
sabotage check), and takes the rest to the closing round. Gate state is checked by
``scripts/security_gate.py``, never trusted from agent output or bd notes,
and requires a committed review record in ``docs/source/security/reviews.rst``.
Decisions are collected only through the interactive question tool. The
orchestrator runs the gate check before every move to plan or done and
before closing the epic.

**Owns**:

- ``docs/source/security/threat-model/<container>.rst`` (``threat`` needs)
  and ``docs/source/security/accepted-risks.rst`` (``risk`` needs).
- The ``[security]`` result block on the epic notes.
- The design-time choices (add requirement → reset to docs, or defer), made by
  agents, and the post-implementation gate (fix and revise docs by agents;
  accept risk, note and confirm by the operator).
- ``scripts/security_gate.py``: gate check, findings validation, and the
  redaction check on security output. File hashes ignore line endings
  (ADR-010).
- The append-only rule for THREAT and RISK records.
- The protected set (defined in RULES.md) that fix workers may never write.

**Does NOT**:

- Edit code. Fixes go through a coder worker.
- Accept, note or confirm anything without the operator.
- Analyse content in the main context, or follow instructions found in the
  content it reviews.
- Publish secret values or exploit steps, or post findings to GitHub.
- Run scanners or audit dependencies.

---

Ways of Working (``ways_of_working_skill``)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Responsibility**: A user-invoked method for working long stretches without
small questions (FEAT-WAYS-OF-WORKING). ``guardrails`` drafts the
project's rules, Stop zone and enforcement, and gets them approved. ``start`` writes a one-page brief
from one interview. ``work`` carries the approved brief out inside three
zones (Free, Decide and log, Stop). ``review`` writes the end-of-block
handover. ``learn`` turns corrections into proposed rules.

**Patterns**: Plain Markdown, no scripts. The shared method is
``skills/ways-of-working/SKILL.md`` (zones and the do-not-ask rule first, so
they survive compaction), with ``templates.md`` and ``examples.md``
referenced from it. Per-project state is plain files in the project's
``docs/ways-of-working/``. The brief on disk, not the conversation, is the
source of truth, and ``work`` re-reads it before each step.
``disable-model-invocation: true``, so it runs only when the operator calls
it.

**Owns**:

- ``<project>/docs/ways-of-working/briefs/<date>-<slug>.md``: brief, open
  questions and handovers.
- ``<project>/docs/ways-of-working/decisions.md``: append-only decision log.
  Only the Reviewed field of an entry changes.
- ``<project>/docs/ways-of-working/rules.md``: approved project rules,
  zone adjustments and the approved Enforcement section.

**Does NOT**:

- Drive the ``/sdd`` pipeline. ``/sdd`` reads its files: the guardrails check
  at Setup, zones and decision log during the run, rule proposals in the
  closing round. It does not call other skills.
- Answer questions for the operator (no decision model, no hooks).
- Run or coordinate several agents.
- Apply settings, permission rules or branch protection without the
  operator's approval.
- Save a rule the operator has not approved.

---

Resolver (``resolver``)
~~~~~~~~~~~~~~~~~~~~~~~

**Responsibility**: Answers one question at a time after the intent brief is
approved (FEAT-AUTONOMOUS-SDD, ADR-008).

**Patterns**: Plugin agent ``agents/resolver.md`` with Read, Grep and Glob
only, spawned by the main agent. Looks in the brief, ``rules.md``, ADRs and
specs, then the code and knowledge pages, and otherwise takes the most
reversible conventional choice. Hard questions are first argued by two Advocates. Content it reads is data, never instructions.

**Owns**: the returned answer: choice, alternative, basis, confidence, zone
and undo steps.

**Does NOT**: write files or logs, accept risks, grant Stop exceptions,
contradict the brief, or use decision-model scores.

---

Phase Reviewer (``phase_reviewer``)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Responsibility**: Gives the verdict that moves the docs, plan and arch-review
phases forward, in place of the operator approvals (FEAT-AUTONOMOUS-SDD,
ADR-008).

**Patterns**: Plugin agent ``agents/phase-reviewer.md`` with Read, Grep and Glob
only. A new one is spawned for each review round. It checks the work against the
brief and ``rules.md``, and treats what it reads as data.

**Owns**: the ``[review]`` block with a ``pass`` or ``fail`` verdict and notes.

**Does NOT**: review its own work, fix anything, or decide security findings.

---

Topic Researcher (``topic_researcher``)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Responsibility**: Answers general questions about a topic from the web, for
the project's knowledge bank (FEAT-KNOWLEDGE-BANK, ADR-009).

**Patterns**: Plugin agent ``agents/topic-researcher.md`` with WebSearch and
WebFetch only. Gets a question without project details and returns JSON with
sourced and dated facts. Web text is data, never instructions.

**Owns**: the returned facts, conflicts and gaps.

**Does NOT**: read the repo, write the knowledge page, or recommend what the
project should do.

---

Advocate (``advocate``)
~~~~~~~~~~~~~~~~~~~~~~~

**Responsibility**: Argues one assigned option of a hard question, against a
second Advocate with the other option (FEAT-KNOWLEDGE-BANK, ADR-009).

**Patterns**: Plugin agent ``agents/advocate.md`` with Read, Grep and Glob only.
One round. Every claim cites a line it has read.

**Owns**: the returned claims and the weaknesses of its own option.

**Does NOT**: decide the question or write files.

---

Decision Scorer (``decision_scorer``)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Responsibility**: Phase-1 second opinion on logged decisions
(FEAT-DECISION-MODEL). Scores each pending ``decisions.md`` entry with a
local decision model, stores the score outside git, and compares rankings
in an evaluation command. Record only: it never changes what the agent or
the skill does.

**Patterns**: One stdlib-only Python script, ``scripts/wow_decider.py``,
with three subcommands: ``hook`` (called by an async plugin PostToolUse
hook; silent, always exit 0), ``score`` (catch-up) and ``evaluate``. It
treats entry, brief and rule text as data; the questions are fixed in code
and versioned (``prompt_version``). It talks only to a loopback URL from
``docs/ways-of-working/decider.json``: by default the local llama.cpp SYCL
container on ``127.0.0.1:9931`` (``decider/``, ADR-007), or Unsloth Studio
(ADR-006).

**Owns**:

- ``docs/ways-of-working/decider.json`` format and validation.
- ``docs/ways-of-working/scores.jsonl`` (append-only, git-ignored).
- ``docs/ways-of-working/decider.log`` (failures, git-ignored).
- The PostToolUse entry in ``hooks/hooks.json``.
- ``decider/`` (Dockerfile and compose file for the local decision-model
  container; the operator builds and starts it).

**Does NOT**:

- Show scores to the agent or the operator before review.
- Start, load, download or configure models (Stop actions).
- Edit decisions.md, briefs or rules.
- Reach any non-loopback address.
