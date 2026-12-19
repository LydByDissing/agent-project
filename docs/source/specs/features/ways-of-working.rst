Ways of Working — Agree Intent Up Front, Then Work Without Asking
=================================================================

.. feat:: Ways of Working
   :id: FEAT-WAYS-OF-WORKING
   :status: approved

   A user-invoked skill, ``/agent-project:ways-of-working``, that lets the
   operator agree on intent and guardrails once, so the agent can work for
   hours without asking for small decisions. It has five modes.
   ``guardrails`` sets up and approves the project's rules, zones and
   enforcement. ``start``
   interviews the operator once and writes a one-page brief. ``work``
   carries out the approved brief inside three zones: Free, Decide and log,
   and Stop. ``review`` writes a short end-of-block handover. ``learn`` turns
   the operator's corrections into proposed rules, saved only when approved.

   The method lives in the plugin (``skills/ways-of-working/``). What is
   specific to a project lives in that project's
   ``docs/ways-of-working/``: ``rules.md``, ``decisions.md`` and
   ``briefs/``. Everything is plain Markdown; the skill ships no scripts.

   The operator usually starts work with ``/sdd``, so the pipeline uses the
   method too. ``/sdd`` will not start a run until the project's guardrails
   are in place and approved. During its autonomous phases it follows the
   zones and writes to the decision log. Rules found during a run are
   proposed at the pipeline's existing approval gates, so the guardrails
   keep growing without adding interruptions.

   Motivation: the operator spends the day answering small questions, and
   most of them could be settled from the goal, the code or an earlier
   choice. The aim is to make decisions in two or three short blocks a day,
   and spend them on what only the operator can decide. The decision log
   also makes it possible to judge later whether a decision model could
   answer some of these questions. Building such a model is out of scope.

Requirements
------------

.. req:: Zones and the do-not-ask rule open the skill
   :id: REQ-WAYS-OF-WORKING-001
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: After compaction only the first 5,000 tokens of a skill are
       kept. The rules that stop needless questions and keep the agent out
       of the Stop zone must survive a long session.
   :acceptance: Given ``skills/ways-of-working/SKILL.md``, the do-not-ask
       rule and the three-zone table (Free, Decide and log, Stop, with the
       stricter-zone default and the project override) appear before the
       mode sections, the whole file stays under 5,000 tokens (estimated as
       characters / 4), and the frontmatter sets
       ``disable-model-invocation: true``. It does not rely on
       ``allowed-tools`` as a guardrail.
   :non_goal: Does not decide zones for a specific project. Project-specific
       zones live in that project's ``rules.md``.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill shall open with the rule "never ask what you can look up or
   safely undo" and with the three zones. Free covers code on the working
   branch, tests and refactoring within scope. Decide and log covers small
   design choices, naming and minor dependencies. Stop covers production,
   customer data, auth, secrets, spending, public APIs, deleting data and
   anything outside the brief. When the zone is unclear, the stricter one
   applies. A project's ``rules.md`` may adjust the zones.

.. req:: start mode writes a one-page brief from one interview
   :id: REQ-WAYS-OF-WORKING-002
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: Most interruptions come from intent that was never written
       down. One planned stop, at the start, replaces many unplanned ones.
   :acceptance: Given ``start <task>``, the agent first reads the code,
       CLAUDE.md, ``rules.md`` and ``decisions.md``. It then asks all of its
       questions in one round, grouped, each with a recommended answer, and
       writes ``docs/ways-of-working/briefs/<date>-<slug>.md``. The brief has
       the headings Goal, Why, Done when, Not in scope, When in doubt,
       Assumptions and Open questions, and fits on one page (60 lines of
       content or fewer). The agent then stops until the operator approves,
       and records the approval in the brief's ``Status:`` line.
   :non_goal: Does not plan tasks in detail or create issues. Does not
       replace the SDD docs phase for work that goes through ``/sdd``.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill's ``start`` mode shall look up everything it can before asking
   anything. It shall ask most about why the work matters, how done is
   measured, what is out of scope and which way to lean when two good
   options conflict. It shall list the assumptions it would otherwise have
   asked about, and wait for approval. The approval is the one planned stop.
   It shall create an empty ``decisions.md`` if the project has none.

.. req:: work mode runs the approved brief without reversible questions
   :id: REQ-WAYS-OF-WORKING-003
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: The value of the brief is lost if the agent keeps asking.
       Being blocked on one item must not stop work on the others.
   :acceptance: Given an approved brief, ``work`` refuses to begin if the
       brief's status is not approved. It works on a non-default branch in
       small commits, and re-reads the brief from disk before each step and
       after compaction. It runs the project's tests, type checks and linting
       and shows the output before marking any Done-when item met, and never
       weakens a check to make it pass. A Stop-zone need is added to the
       brief's Open questions, and work continues on items that do not
       depend on it. After three failures of the same approach it stops that
       approach and records what it learned. If the brief itself is wrong,
       it stops and says so instead of redefining the goal.
   :non_goal: Does not coordinate several agents. Does not answer questions
       on the operator's behalf through a decision model or hook.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill's ``work`` mode shall act in the Free zone without asking, log
   every Decide-and-log choice, queue every Stop-zone need as an open
   question, and stop only when nothing unblocked is left, or when the brief
   is wrong.

.. req:: Every choice made for the operator is in the decision log
   :id: REQ-WAYS-OF-WORKING-004
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: Deciding for the operator is only safe if every decision can
       be reviewed in minutes and undone. The log is also the data set for
       judging a decision model later.
   :acceptance: Given a Decide-and-log choice during ``work``, an entry is
       appended to ``docs/ways-of-working/decisions.md`` with the fields
       Chose, Instead of, Why, Confidence (high, medium or low), To undo,
       Reviewed (pending), and a reference to the brief. Existing entries are
       never rewritten, except for their Reviewed field.
   :non_goal: Does not log Free-zone actions; the git history covers those.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill shall record each choice it makes for the operator in the
   project's decision log, in the format from ``templates.md``, at the
   moment it makes the choice.

.. req:: review mode writes a five-minute handover
   :id: REQ-WAYS-OF-WORKING-005
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: Decision blocks only work if the handover can be read
       quickly and puts the operator's decisions first.
   :acceptance: Given ``review``, the agent writes a handover with four
       sections in this order. First, what is done, with evidence against
       each Done-when item. Second, the open questions, each with options and
       a recommendation. Third, the decisions made for the operator, least
       certain first. Fourth, what is not done and why. The handover is 600
       words or fewer and is appended to the brief.
   :non_goal: Does not build a dashboard or any other interface.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill's ``review`` mode shall produce the handover from the brief,
   the decision log entries for that brief, and the check output, and shall
   mark decisions the operator corrects with ``corrected (...)`` in the log.

.. req:: learn mode proposes rules and saves only approved ones
   :id: REQ-WAYS-OF-WORKING-006
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: Corrections that are never generalised get repeated. The
       operator stays in control of what becomes a rule.
   :acceptance: Given decisions marked corrected, rejected proposals, or
       open questions that keep coming back, ``learn`` proposes rules in the
       rule format (Rule, one ✅/❌ pair that prefers a near miss, Why, Ask me
       when). It asks the operator to approve, edit or reject each one, and
       writes only the approved rules to ``rules.md``. It also proposes
       merging or removing rules that overlap or are out of date.
       Unapproved proposals are not saved.
   :non_goal: Does not change the plugin's shared method files from a
       project's corrections.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill's ``learn`` mode shall turn corrections into proposed rules and
   change ``rules.md`` only with the operator's approval.

.. req:: Stop zone enforced by settings, proposed and approved first
   :id: REQ-WAYS-OF-WORKING-007
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: A skill is only instructions and cannot guarantee the Stop
       zone. Permission rules, the sandbox and branch protection can, for
       part of it.
   :acceptance: Given the ``guardrails`` mode (run directly, or because
       REQ-WAYS-OF-WORKING-009 found the guardrails missing), the agent proposes the exact
       ``.claude/settings.json`` changes (permission ``deny`` and ``ask``
       rules, sandbox keys) and any branch protection that matches the
       project's Stop zone. It shows them as a diff and applies nothing
       until the operator approves. It lists by name the Stop items that
       settings cannot enforce. The approved result is recorded in
       ``rules.md`` under ``Enforcement``.
   :non_goal: Does not claim that permission rules are a full guarantee.
       Bash rules match command text, so they can be bypassed.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill shall propose enforcement for the Stop zone and apply it only
   after approval. It shall say plainly which Stop items depend on the
   instructions alone.

.. req:: Shared method files and plugin release
   :id: REQ-WAYS-OF-WORKING-008
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: The method is shared by every project and has to stay small.
       Installed plugins only pick up a change when the version is bumped.
   :acceptance: Given the plugin, ``skills/ways-of-working/`` contains
       ``SKILL.md``, ``templates.md`` (the brief, decision log entry, rule
       and review formats) and ``examples.md`` (one good brief and one poor
       one, with the reasons). The README lists the skill.
       ``.claude-plugin/plugin.json`` is bumped by a minor version. A
       doc-contract test checks all of this.
   :non_goal: Does not change any skill other than ``sdd`` (see
       REQ-WAYS-OF-WORKING-009 to 011).
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The plugin shall ship the ways-of-working skill as plain Markdown files,
   with templates and examples in separate files referenced from
   ``SKILL.md``.

.. req:: Approved guardrails are required before work starts
   :id: REQ-WAYS-OF-WORKING-009
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: Without the project's zones and rules on disk, the agent
       either asks about everything or guesses about things that are hard to
       undo. The operator usually starts with ``/sdd``, so the check has to
       sit there, not only in the ways-of-working skill.
   :acceptance: Given a project whose ``docs/ways-of-working/rules.md`` is
       missing, or has no ``Status: approved`` line, or lacks a ``Zones`` or
       ``Enforcement`` section, both ``/sdd`` (in Setup, before the docs
       phase) and ``ways-of-working start`` or ``work`` first run the
       ``guardrails`` mode. That mode drafts at most ten rules from the
       code, linter config, CLAUDE.md and git history, each marked
       ``(guess)``. It drafts the project's Stop zone, proposes enforcement
       (REQ-WAYS-OF-WORKING-007), and waits for approval. No phase advances
       and no work starts until the file is approved. Given approved
       guardrails, the check passes silently and nothing is asked.
   :non_goal: Does not re-interview the operator about guardrails on every
       run. Does not check guardrails against settings automatically.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall refuse to begin feature work, through ``/sdd`` or
   through ``ways-of-working``, until the project's guardrails file exists,
   has Zones and Enforcement sections, and is marked approved. If any of
   these is missing, it shall run the ``guardrails`` mode first.

.. req:: /sdd follows the zones and the decision log
   :id: REQ-WAYS-OF-WORKING-010
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: The ``/sdd`` phases between gates are meant to run on their
       own. Choices made there should be logged and reviewable, the same as
       in ``work``.
   :acceptance: Given a ``/sdd`` run, the orchestrator and the skills it
       runs inline (plan, conductor, arch-review, security-review) classify
       each choice not settled by the approved docs. Free-zone choices
       proceed. Decide-and-log choices are appended to
       ``docs/ways-of-working/decisions.md``, with the epic id as the brief
       reference. Stop-zone needs are added to the epic notes as open
       questions and shown at the next gate. The pipeline's existing gates,
       and the operator pauses at security-design and security-review, stay
       unchanged.
   :non_goal: Does not remove or relax any existing ``/sdd`` gate or
       security gate. Does not pass the zones to worker sub-agents. Workers
       keep their current contract, and the conductor logs on their behalf.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The SDD orchestrator shall read the project's ``rules.md`` at Setup and
   apply its zones to every choice the pipeline makes between gates.

.. req:: Guardrails grow from what each run discovers
   :id: REQ-WAYS-OF-WORKING-011
   :links: FEAT-WAYS-OF-WORKING
   :status: approved
   :rationale: Rules and guidelines turn up during work: an operator
       correction at a gate, a reviewer finding, a decision the operator
       overturns. Unless they are captured, the same question comes back on
       the next run.
   :acceptance: Given a ``/sdd`` run or a ``ways-of-working`` block in which
       the operator corrected a decision, rejected a proposal, or answered
       the same kind of question twice, the run proposes rules in the rule
       format at its last gate (``/sdd``: the arch-review approval gate;
       ``ways-of-working``: ``review``). It also proposes them at any gate
       where a correction was made. Only rules the operator approves are
       written to ``rules.md``, and the file's change history stays in git.
       No new stops are added for this.
   :non_goal: Does not write rules without approval. Does not change the
       plugin's shared method from one project's lessons.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall propose new project rules from what a run discovers, at
   gates the operator already attends, and save only the approved ones.
