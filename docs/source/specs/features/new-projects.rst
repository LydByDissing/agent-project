Works in New Projects and on Windows
====================================

.. feat:: Works in New Projects and on Windows
   :id: FEAT-NEW-PROJECTS
   :status: approved

   ``/sdd`` can start in an empty project, complete an older one after one
   question, and run on Linux, macOS and Windows.

Requirements
------------

.. req:: A new docs site is complete
   :id: REQ-NEW-PROJECTS-001
   :links: FEAT-NEW-PROJECTS
   :status: approved
   :rationale: A run needs every record type and page it writes to.
   :acceptance: Given a project without a docs site, bootstrap creates one
       with the threat and risk types, their fields and id prefixes, the
       security warning check, the security pages with the review table
       header, the knowledge index and links to them, and a minimum
       sphinx-needs version of 7.0. A build of the result with warnings as
       errors succeeds, and a threat record in it is parsed by the gate.
       Example pages do not count as requirements or decisions.
   :non_goal: Does not fill in architecture pages.
   :c4_component: docs_skill
   :c4_container: sdd_skills

   The bootstrap script shall create a docs site that supports every phase of
   a run.

.. req:: Older projects are completed after one question
   :id: REQ-NEW-PROJECTS-002
   :links: FEAT-NEW-PROJECTS
   :status: approved
   :rationale: The operator chose to be asked before an existing project is
       changed.
   :acceptance: Given a project where parts are missing, a check lists them
       without changing anything. ``/sdd`` shows the list and asks once,
       before the interview. After a yes only missing parts are added,
       existing text stays byte for byte, and the change is one separate
       commit. After a no the run stops and names what is missing. A second
       check finds nothing.
   :non_goal: Does not migrate content or change custom types the project
       added.
   :c4_component: docs_skill
   :c4_container: sdd_skills

   The system shall add missing setup to an existing project only after the
   operator agrees.

.. req:: Preconditions are checked before the interview
   :id: REQ-NEW-PROJECTS-003
   :links: FEAT-NEW-PROJECTS
   :status: approved
   :rationale: A run should not fail late on something that could be seen at
       the start.
   :acceptance: Before the interview, ``/sdd`` checks for a commit to start
       from, the default branch, a usable Python and ``bd`` with its project
       setup, and the ignore rules for ``docs/.venv/``, ``docs/_build/`` and
       ``.sdd/``. What setup can add is part of the question in
       REQ-NEW-PROJECTS-002. What it cannot add is named with the fix. A
       missing remote or ``gh`` is a warning.
   :non_goal: Does not install programs.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The SDD orchestrator shall check its preconditions before it interviews the
   operator.

.. req:: Skill headers are readable
   :id: REQ-NEW-PROJECTS-004
   :links: FEAT-NEW-PROJECTS
   :status: approved
   :rationale: Claude Code reads a skill header only when it starts on line 1.
   :acceptance: Every ``SKILL.md`` starts with its header on line 1 and has a
       name and a description. A test fails for a file with anything above it.
   :non_goal: Does not change which skills the operator can call.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   Every skill shall start with its header.

.. req:: Python is found on every system
   :id: REQ-NEW-PROJECTS-005
   :links: FEAT-NEW-PROJECTS
   :status: approved
   :rationale: The command is called python3, python or py depending on the
       system.
   :acceptance: Hooks and skill commands start Python through one launcher
       script that tries the known names, skips aliases that do not run, needs
       Python 3.11 or newer and turns on UTF-8. Without a usable Python it
       exits non-zero with one clear line. Scripts use the right venv folder
       for the system, do not need ``make``, and import on Windows.
   :non_goal: Does not support Windows without Git for Windows.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The plugin shall run its scripts on Linux, macOS and Windows.

.. req:: Fingerprints ignore line endings
   :id: REQ-NEW-PROJECTS-006
   :links: FEAT-NEW-PROJECTS
   :status: approved
   :rationale: Git changes line endings on Windows, so equal files get
       different fingerprints.
   :acceptance: The tree hash and the approval hashes are the same for a file
       with Windows or Linux line endings, in the working tree and in a
       commit. Hashes recorded on Linux before this change stay valid. Any
       other change to a file still changes the hash. The default protected
       set includes ``docs/ways-of-working/rules.md``.
   :non_goal: Does not relax any other part of the gate.
   :c4_component: security_review
   :c4_container: sdd_skills

   The security gate shall compare file contents independently of line
   endings.

.. req:: Skills work from any project and bd version
   :id: REQ-NEW-PROJECTS-007
   :links: FEAT-NEW-PROJECTS
   :status: approved
   :rationale: Text that assumes this repo or one tool version breaks
       elsewhere.
   :acceptance: Skill text refers to plugin files through the plugin root,
       including the GitHub issue helpers. The default branch is detected and
       passed to the gate. Ids are read from the JSON output of ``bd``, and a
       flag that only newer versions have is used only when it exists.
   :non_goal: Does not support bd before 0.49.
   :c4_component: conductor
   :c4_container: sdd_skills

   The skills shall not depend on the plugin's own repo or on one bd version.
