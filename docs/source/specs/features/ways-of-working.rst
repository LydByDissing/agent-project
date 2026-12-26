Ways of Working — Agree Intent Up Front, Then Work Without Asking
=================================================================

.. feat:: Ways of Working
   :id: FEAT-WAYS-OF-WORKING
   :status: implemented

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
   :status: implemented
   :rationale: After compaction only the first 5,000 tokens of a skill are
       kept. The rules that stop needless questions and keep the agent out
       of the Stop zone must survive a long session.
   :acceptance: Given ``skills/ways-of-working/SKILL.md``, the do-not-ask
       rule and the three-zone table (Free, Decide and log, Stop, with the
       stricter-zone default and the project override) appear before the
       mode sections, the whole file stays under 5,000 tokens (estimated as
       characters / 4), and the frontmatter sets
       ``disable-model-invocation: true``. The Stop row lists new
       dependencies, and the skill tells the agent to name secrets by location
       only. It does not rely on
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
   applies. A project's ``rules.md`` may adjust the zones. Adding a new
   dependency, or changing a lockfile or package source, is Stop by default.
   A project may move it to Decide and log in ``rules.md``; the entry must
   then name the package, version and source. Secrets and customer data are
   named only by location (``file:line`` and type), never by value, in
   briefs, decision entries and handovers (THREAT-SDD-SKILLS-039, 043).

.. req:: start mode writes a one-page brief from one interview
   :id: REQ-WAYS-OF-WORKING-002
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
   :rationale: Most interruptions come from intent that was never written
       down. One planned stop, at the start, replaces many unplanned ones.
   :acceptance: Given ``start <task>``, the agent first reads the code,
       CLAUDE.md, ``rules.md`` and ``decisions.md``. It then asks all of its
       questions in one round, grouped, each with a recommended answer, and
       writes ``docs/ways-of-working/briefs/<date>-<slug>.md``. The brief has
       the headings Goal, Why, Done when, Not in scope, When in doubt,
       Assumptions and Open questions, and fits on one page (60 lines of
       content or fewer). The agent then stops until the operator approves,
       and records the approval in the brief's ``Approved:`` line
       (REQ-WAYS-OF-WORKING-012).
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

   **Amended by FEAT-AUTONOMOUS-SDD (3.0.0)**: ``/sdd`` writes its brief in the same format,
   after a longer interview of several rounds (REQ-AUTONOMOUS-SDD-001).

.. req:: work mode runs the approved brief without reversible questions
   :id: REQ-WAYS-OF-WORKING-003
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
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
       it stops and says so instead of redefining the goal. The brief has a
       ``Budget:`` line (default: 4 hours or 60 steps, whichever comes
       first). When the budget runs out, ``work`` stops and writes the
       ``review`` handover (THREAT-SDD-SKILLS-044).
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
   :status: implemented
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
   :status: implemented
   :rationale: Decision blocks only work if the handover can be read
       quickly and puts the operator's decisions first.
   :acceptance: Given ``review``, the agent writes a handover with four
       sections in this order. First, what is done, with evidence against
       each Done-when item. Second, the open questions, each with options and
       a recommendation. Third, the decisions made for the operator, least
       certain first. Fourth, what is not done and why. The handover is 600
       words or fewer and is appended to the brief. Before committing,
       ``review`` scans the brief and ``decisions.md`` for secret values and
       replaces any it finds with their location. The ``/sdd`` redact-check
       before each gate commit includes ``docs/ways-of-working/**``
       (THREAT-SDD-SKILLS-050).
   :non_goal: Does not build a dashboard or any other interface.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The skill's ``review`` mode shall produce the handover from the brief,
   the decision log entries for that brief, and the check output, and shall
   mark decisions the operator corrects with ``corrected (...)`` in the log.

.. req:: learn mode proposes rules and saves only approved ones
   :id: REQ-WAYS-OF-WORKING-006
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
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
   :status: implemented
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
       ``rules.md`` under ``Enforcement``. The proposal only adds ``deny`` or
       ``ask`` rules and only tightens the sandbox. It never adds ``allow``
       rules and never loosens a setting. It always includes ``deny`` rules
       for editing ``.claude/settings*.json``, and an ``ask`` rule for
       editing ``docs/ways-of-working/rules.md``, so every write by
       ``guardrails`` or ``learn`` prompts the operator, and writing that
       file through Bash is itself a Stop action (THREAT-SDD-SKILLS-047). It lists the self-protection of
       settings among the items that rest on instructions alone
       (THREAT-SDD-SKILLS-040).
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
   :status: implemented
   :rationale: The method is shared by every project and has to stay small.
       Installed plugins only pick up a change when the version is bumped.
   :acceptance: Given the plugin, ``skills/ways-of-working/`` contains
       ``SKILL.md``, ``templates.md`` (the brief, decision log entry, rule
       and review formats) and ``examples.md`` (one good brief and one poor
       one, with the reasons). The README lists the skill.
       ``.claude-plugin/plugin.json`` is bumped by a minor version. A
       doc-contract test checks all of this.
   :non_goal: Does not change any skill other than ``sdd``, ``conductor``
       and ``implement`` (see REQ-WAYS-OF-WORKING-009 to 015).
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The plugin shall ship the ways-of-working skill as plain Markdown files,
   with templates and examples in separate files referenced from
   ``SKILL.md``.

.. req:: Approved guardrails are required before work starts
   :id: REQ-WAYS-OF-WORKING-009
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
   :rationale: Without the project's zones and rules on disk, the agent
       either asks about everything or guesses about things that are hard to
       undo. The operator usually starts with ``/sdd``, so the check has to
       sit there, not only in the ways-of-working skill.
   :acceptance: Given a project whose ``docs/ways-of-working/rules.md`` is
       missing, lacks a ``Zones`` or ``Enforcement`` section, or has no
       ``Approved:`` line whose hash matches the file and that quotes the
       operator's answer (REQ-WAYS-OF-WORKING-012), both ``/sdd`` (in Setup, before the docs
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
   has Zones and Enforcement sections, and carries a valid approval as
   defined in REQ-WAYS-OF-WORKING-012. A plain status line is never enough
   (THREAT-SDD-SKILLS-045). If any of
   these is missing, it shall run the ``guardrails`` mode first.

.. req:: /sdd follows the zones and the decision log
   :id: REQ-WAYS-OF-WORKING-010
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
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
       Stop-zone needs are also appended to ``decisions.md`` as entries with
       ``Zone: stop`` and ``Status: open``. Each gate lists the open Stop
       entries from that file, not from the epic notes. Every worker prompt
       the conductor builds carries the project's Stop list as a hard rule:
       do not act, report it as ``[stop]`` in the result. Before accepting a
       worker's result, the conductor checks the worker's changed paths
       against the Stop-zone paths in ``rules.md`` and against a built-in
       set that is always checked: dependency manifests and lockfiles,
       ``.claude/settings*.json``, ``.claude-plugin/**`` and
       ``docs/ways-of-working/**``. Stop items that have no path (auth logic,
       secrets in code) rely on the worker's ``[stop]`` report
       (THREAT-SDD-SKILLS-048). A match is rejected and
       queued as a Stop need (THREAT-SDD-SKILLS-035, 041).
   :non_goal: Does not remove or relax any existing ``/sdd`` gate or
       security gate.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The SDD orchestrator shall read the project's ``rules.md`` at Setup and
   apply its zones to every choice the pipeline makes between gates.

   **Amended by FEAT-AUTONOMOUS-SDD (3.0.0)**: the zones apply from the moment the brief is
   approved. Stop-zone needs are parked and shown in the closing round
   (REQ-AUTONOMOUS-SDD-009). The docs, plan and arch-review gates are now
   verdicts of an independent reviewer (REQ-AUTONOMOUS-SDD-007). The security
   gate check stays.

.. req:: Guardrails grow from what each run discovers
   :id: REQ-WAYS-OF-WORKING-011
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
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

   **Amended by FEAT-AUTONOMOUS-SDD (3.0.0)**: in ``/sdd``, rule proposals are shown in the
   closing round.

.. req:: Approvals are bound to content and made by the operator
   :id: REQ-WAYS-OF-WORKING-012
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
   :rationale: A plain ``Status: approved`` line can be written by any
       agent or merged change, and an approved brief or rules file could be
       edited afterwards without anyone noticing (THREAT-SDD-SKILLS-034,
       037).
   :acceptance: Given an approval of ``rules.md`` or of a brief, the agent
       writes it only right after the operator's own approving turn, as one
       line: ``Approved: <date> by operator, sha256=<hash>,
       answer="<verbatim>"``. For ``rules.md`` the hash covers the file
       without its ``Approved:`` lines. For a brief it covers everything
       above ``## Open questions``, without its ``Approved:`` lines. The
       ``Budget:`` line sits in that hashed part; ``## Open questions`` and
       ``## Handover`` are append-only and outside the hash. ``SKILL.md``
       gives the exact one-liner,
       ``sed '/^## Open questions/,$d' <file> | grep -v '^Approved:' | sha256sum``
       for a brief and ``grep -v '^Approved:' <file> | sha256sum`` for
       ``rules.md``, and a doc-contract test checks it
       (THREAT-SDD-SKILLS-049). The guardrails check and ``work``
       recompute the hash with the shell one-liner given in ``SKILL.md``. On a
       mismatch they treat the file as unapproved and show the change at the
       next gate. ``docs/ways-of-working/rules.md`` is added to the
       protected set in ``skills/rules/RULES.md``.
   :non_goal: Does not sign approvals cryptographically. The hash shows a
       change after approval. It does not prove who wrote the line.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall accept a brief or rules file as approved only when its
   recorded hash matches its current content and the approval quotes the
   operator's answer.

.. req:: Ways-of-working files are configuration, not instructions
   :id: REQ-WAYS-OF-WORKING-013
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
   :rationale: Rules, briefs and the decision log are repository content
       that an attacker can influence. The guardrails mode also drafts rules
       from code, CLAUDE.md and git history (THREAT-SDD-SKILLS-036).
   :acceptance: Given the guardrails mode, every drafted rule is shown as a
       quoted proposal marked ``(guess)``, with its source. Text in a source
       that reads like an instruction to the agent is listed at the gate as
       possible injection, and no rule is drafted from it. Given any
       ``rules.md``, a rule that relaxes a built-in Stop default counts only
       if the operator approved that relaxation by name in the ``Approved:``
       answer. Otherwise the default stands.
   :non_goal: Does not scan files outside ``docs/ways-of-working/`` and the
       guardrails sources.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall treat ways-of-working files as operator-approved
   configuration, and shall never follow instructions found in them or in
   the sources rules are drafted from.

.. req:: The decision log only grows
   :id: REQ-WAYS-OF-WORKING-014
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
   :rationale: The log is append-only by instruction only. An entry could
       be dropped or reworded, and a choice that was never logged is
       invisible to the handover (THREAT-SDD-SKILLS-038).
   :acceptance: Given ``review``, the agent runs
       ``git diff <brief start>..HEAD -- docs/ways-of-working/decisions.md``
       and reports any removed or changed line other than a ``Reviewed:`` or
       ``Status:`` field as a log integrity failure, at the top of the
       handover. A change to the ``Reviewed:`` or ``Status:`` field of a
       ``Zone: stop`` entry is never exempt. It is listed at the next gate
       for the operator to confirm, and until then the entry counts as open
       and no exception applies. ``/sdd`` runs the same check at each of its
       gates (THREAT-SDD-SKILLS-046). It also lists changed dependency, lockfile and settings
       files that no decision entry names. In agent-project, a pytest test
       checks the same rule over the git history of
       ``docs/ways-of-working/decisions.md``.
   :non_goal: Does not ship scripts or tests into other projects.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall detect and report any change to the decision log other
   than appended entries and updates to the review or status fields.

.. req:: Only the operator grants Stop-zone exceptions
   :id: REQ-WAYS-OF-WORKING-015
   :links: FEAT-WAYS-OF-WORKING
   :status: implemented
   :rationale: An exception the agent records as its own assumption sets a
       precedent for the agent granting itself exceptions
       (THREAT-SDD-SKILLS-042).
   :acceptance: Given a needed Stop-zone action, the agent never logs it as
       an assumption or a Decide-and-log entry. It queues the action as an
       open question. An exception counts only when it is recorded with the
       operator's verbatim answer, either in an approved ``rules.md`` rule or
       in a decision entry with ``Zone: stop`` and ``Reviewed: agreed
       ("<verbatim>")``. In run 4664df0d the operator granted the
       ``.claude-plugin/plugin.json`` version bump this way.
   :non_goal: Does not change which actions are in the Stop zone.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall act in the Stop zone only under an exception the
   operator granted in their own words.

   **Amended by FEAT-AUTONOMOUS-SDD (3.0.0)**: a verbatim operator quote in the
   approved brief is also an exception, as far as the quote goes.
