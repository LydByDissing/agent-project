SDD Skills — Threat Model
=========================

Container: ``sdd_skills``. Threats recorded by the design-time security
review of FEAT-SECURITY-REVIEW (run 87708f1a, 2026-11-22): 001..012 from the
first review, 013..014 from review 2, 015..017 from review 3, 018..021 from
the narrow check after reset 3. 001..014 are
``open`` until the linked requirements are implemented and verified;
015..021 are ``noted`` by the operator and handled during implementation.

Trust boundaries
----------------

- Operator ↔ orchestrator (gate decisions).
- Orchestrator ↔ sub-agents (worker and analysis prompts, returned reports).
- Agents ↔ repository content: code, diffs, docs and GitHub issue text that
  an attacker may influence.
- Agents ↔ bd notes and labels (free text any agent can write).
- Docs site and GitHub (publication of security output).
- Agents ↔ project ways-of-working files (``docs/ways-of-working/``: rules,
  decision log, briefs), read as operator-approved configuration.
- Orchestrator ↔ project settings (``.claude/settings*.json``) proposed by
  the guardrails mode.
- Decision scorer ↔ local model API (Unsloth Studio on loopback, Bearer
  token), and ↔ the git-ignored score files the scored agent can reach.

Threats
-------

.. threat:: Inline security agent steered by injected text
   :id: THREAT-SDD-SKILLS-001
   :status: open
   :stride: E
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Analysis in a read-only sub-agent; content passed as data; embedded instructions reported as findings.
   :links: REQ-SECURITY-REVIEW-007

   The agent analysing attacker-influenced code, docs and issue text runs in the main context with shell, gh and bd write access, so injected instructions could steer its verdict or trigger actions.

.. threat:: Security phase skipped by ordering or label edits
   :id: THREAT-SDD-SKILLS-002
   :status: open
   :stride: E
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Single phase label; arch-review stops closing the run; resume refuses to skip a failing gate.
   :links: REQ-SECURITY-REVIEW-006, REQ-SECURITY-REVIEW-008

   arch-review closes the epic before security-review runs, and phase labels accumulate so any agent can add phase=done or phase=plan.

.. threat:: Operator decision not enforceable
   :id: THREAT-SDD-SKILLS-003
   :status: open
   :stride: R
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Findings written as open first; gate state checked by script; decisions only from the operator's own turn, rationale verbatim.
   :links: REQ-SECURITY-REVIEW-008, REQ-SECURITY-REVIEW-002

   The agent writes the findings, the gate summary and the decision record, so it can omit findings or invent decisions.

.. threat:: Forged security result in bd notes
   :id: THREAT-SDD-SKILLS-004
   :status: open
   :stride: S
   :c4_scope: security_review sdd_orchestrator
   :mitigation: bd block is a record only; gate state derived from the RST; block carries a hash re-checked on resume.
   :links: REQ-SECURITY-REVIEW-008

   Any agent can append a [security] block claiming approval; nothing authenticates its writer.

.. threat:: Silent edits to threats and accepted risks
   :id: THREAT-SDD-SKILLS-005
   :status: open
   :stride: T
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Append-only ids with supersedes; test against the base branch.
   :links: REQ-SECURITY-REVIEW-009

   Later reviews or the docs skill can delete a threat, flip its status or rewrite a risk rationale without trace.

.. threat:: Threat marked mitigated without evidence
   :id: THREAT-SDD-SKILLS-006
   :status: open
   :stride: T
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Mitigated needs file:line, test id and an orchestrator sabotage check, and is confirmed at the gate.
   :links: REQ-SECURITY-REVIEW-004

   The agent could set a threat to mitigated on its own claim, unseen by the operator.

.. threat:: Secret values or exploit steps published
   :id: THREAT-SDD-SKILLS-007
   :status: open
   :stride: I
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Secrets named by location only; redact-check before commit; no exploit steps; never post findings to GitHub.
   :links: REQ-SECURITY-REVIEW-010

   Reporting a found secret could copy its value into docs, bd notes or GitHub; open threats could publish exploit detail.

.. threat:: Unbounded reset and fix loops
   :id: THREAT-SDD-SKILLS-008
   :status: open
   :stride: D
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Incremental re-review; decided findings not re-raised; operator confirmation after 2 resets or 3 fix rounds.
   :links: REQ-SECURITY-REVIEW-012

   Each non-deterministic re-review can reword or add findings and neither loop has a limit.

.. threat:: Opus spend and silent truncation
   :id: THREAT-SDD-SKILLS-009
   :status: open
   :stride: D
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Exclusion list, size budget, unreviewed scope shown at the gate, token use recorded.
   :links: REQ-SECURITY-REVIEW-011

   Generated, binary, lock and vendored content inflates input, wasting spend and possibly exceeding context.

.. threat:: Fix worker weakens what it fixes
   :id: THREAT-SDD-SKILLS-010
   :status: open
   :stride: E
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Out paths limited to the finding's files plus one test; orchestrator verifies suites, scope and sabotage.
   :links: REQ-SECURITY-REVIEW-005, REQ-SECURITY-REVIEW-006

   The fix worker's brief comes from finding text; without scope limits it could weaken tests or edit security docs or skills.

.. threat:: Untestable criteria let gates pass on paper
   :id: THREAT-SDD-SKILLS-011
   :status: open
   :stride: T
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Recorded base sha, explicit trust boundaries, id mapping, noted status, SKILL.md diff as design input.
   :links: REQ-SECURITY-REVIEW-001, REQ-SECURITY-REVIEW-002, REQ-SECURITY-REVIEW-003, REQ-SECURITY-REVIEW-011

   No base commit, no trust-boundary list, an id format that breaks the needs regex, undefined 'note', and skill prompts never reviewed at design time.

.. threat:: Malformed or invented references in findings
   :id: THREAT-SDD-SKILLS-012
   :status: open
   :stride: R
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Validation helper before the gate; warnings as errors in the security docs.
   :links: REQ-SECURITY-REVIEW-013

   Unvalidated severity, STRIDE values, C4 ids or links enter published needs.

.. threat:: Enforcement code editable by workers
   :id: THREAT-SDD-SKILLS-013
   :status: open
   :stride: T
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Protected set in RULES.md that fix workers never write; changes to it are mandatory gate findings; gate script run from the base commit; append-only test run by the orchestrator before each gate commit.
   :links: REQ-SECURITY-REVIEW-005, REQ-SECURITY-REVIEW-006, REQ-SECURITY-REVIEW-008, REQ-SECURITY-REVIEW-009

   The gate script, the append-only test and the Sphinx config sit in paths
   workers can edit, and there is no CI, so any worker could make the
   safeguards always pass.

.. threat:: Review anchor forgeable through bd labels
   :id: THREAT-SDD-SKILLS-014
   :status: open
   :stride: T
   :c4_scope: security_review sdd_orchestrator
   :mitigation: Exactly one base label, ancestor of HEAD, equal to the merge-base with main; last-reviewed sha taken from the committed review record, never bd.
   :links: REQ-SECURITY-REVIEW-011, REQ-SECURITY-REVIEW-012

   Any agent can move or duplicate the ``base=`` label and so empty the review
   diff; the "last review" anchor for incremental re-reviews was undefined.

.. threat:: Gate script unverified on first run
   :id: THREAT-SDD-SKILLS-015
   :status: noted
   :stride: T
   :c4_scope: security_review
   :decided_by: operator
   :run: 87708f1a
   :mitigation: Implementation: if the script is absent at the base, show a mandatory "gate script unverified (bootstrap)" finding at both gates; otherwise run the base version from a throwaway worktree with python -I.
   :links: REQ-SECURITY-REVIEW-008

   Running the gate script "from the base commit" is meaningless when it did
   not exist there, as in run 87708f1a, and a base copy run from the HEAD tree
   still imports HEAD modules and config. Noted 2026-11-22 (review 3, SD3-04).

.. threat:: Non-interactive session not defined
   :id: THREAT-SDD-SKILLS-016
   :status: noted
   :stride: D
   :c4_scope: sdd_orchestrator
   :decided_by: operator
   :run: 87708f1a
   :mitigation: Implementation: treat a missing or failing question tool as non-interactive; document the two gate pauses in the sdd SKILL.md and README with a doc-contract test.
   :links: REQ-SECURITY-REVIEW-008

   The requirement to refuse non-interactive sessions does not say how one is
   detected; auto, bypass or headless modes may lack or auto-answer the
   question tool. Noted 2026-11-22 (review 3, SD3-06).

.. threat:: Process threats do not fit sabotage evidence
   :id: THREAT-SDD-SKILLS-017
   :status: noted
   :stride: R
   :c4_scope: security_review
   :decided_by: operator
   :run: 87708f1a
   :mitigation: Implementation: accept a doc-contract or behaviour test plus a sabotage patch for process threats, or operator confirmation of "mitigated by requirement".
   :links: REQ-SECURITY-REVIEW-004, REQ-SECURITY-REVIEW-005

   Loop caps, budgets and untestable-criteria threats cannot be shown by
   "disable the mitigation and a test fails", which invites marking them noted
   instead of mitigated. Noted 2026-11-22 (review 3, SD3-07).

.. threat:: Run-created records unprotected by base-only comparison
   :id: THREAT-SDD-SKILLS-018
   :status: noted
   :stride: T
   :c4_scope: security_review
   :decided_by: operator
   :run: 87708f1a
   :mitigation: Plan acceptance check: also compare with the latest gate commit, and read the base from the git commit that first added the run's first review record.
   :links: REQ-SECURITY-REVIEW-009, REQ-SECURITY-REVIEW-011

   The append-only test compares only with the base commit, so review records, this run's decisions, this feature's threats and the stored base, all created during the run, can be altered between gates. Noted 2026-11-22 (narrow check, SD4-01) under the operator's policy for this step.

.. threat:: Forged edits hidden in legitimate protected-path changes
   :id: THREAT-SDD-SKILLS-019
   :status: noted
   :stride: T
   :c4_scope: security_review
   :decided_by: operator
   :run: 87708f1a
   :mitigation: Plan acceptance check: measure implement-phase protected changes from the last design record's head; list records added since; accept only the record added by the post gate's own commit.
   :links: REQ-SECURITY-REVIEW-008

   Path-level base..HEAD comparison cannot separate forged additions from expected changes to protected paths; a worker can add its own post review record. Noted 2026-11-22 (narrow check, SD4-02) under the operator's policy for this step.

.. threat:: Post check fails on legitimate bd and design-log commits
   :id: THREAT-SDD-SKILLS-020
   :status: noted
   :stride: D
   :c4_scope: security_review
   :decided_by: operator
   :run: 87708f1a
   :mitigation: Implementation: allow .beads/** and the run's design log in the head..HEAD rule; exclude the design log from the hash or hash at gate-commit time.
   :links: REQ-SECURITY-REVIEW-008

   Tracked .beads/** commits and the run's design log written after the hash make the post head rule and tree hash fail, pushing the operator toward a bypass. Noted 2026-11-22 (narrow check, SD4-03) under the operator's policy for this step.

.. threat:: Base record and import scope wording untestable
   :id: THREAT-SDD-SKILLS-021
   :status: noted
   :stride: T
   :c4_scope: security_review
   :decided_by: operator
   :run: 87708f1a
   :mitigation: Implementation: base field on each review record; effective base is the latest operator-decided re-record, else the first; imports means repository modules.
   :links: REQ-SECURITY-REVIEW-011, REQ-SECURITY-REVIEW-006

   The base sits in prose, not a record field; the effective base after a re-record is undefined; 'modules it imports' is unscoped. Noted 2026-11-22 (narrow check, SD4-04) under the operator's policy for this step.

.. threat:: Unguarded shell variables empty the review scope
   :id: THREAT-SDD-SKILLS-022
   :status: open
   :stride: T/I
   :c4_scope: security_review
   :severity: high
   :mitigation: Re-set and guard variables in the same call (${BASE:?}, git rev-parse --verify "${BASE}^{commit}", set -u), brace every "${BASE}:path", and stop the review if the scoped diff is empty while the run changed files.
   :links: REQ-SECURITY-REVIEW-011, REQ-SECURITY-REVIEW-001, REQ-SECURITY-REVIEW-004, THREAT-SDD-SKILLS-009, THREAT-SDD-SKILLS-014

   Shell variables do not persist between Bash calls and zsh reads "$BASE:s..." as a history modifier. An empty or mangled BASE turns "$BASE"..HEAD into an empty diff (no findings, no error) and "$BASE:path" into an index lookup, so the bootstrap check prints present when the script is absent (observed live in run 87708f1a). Anchor: ``skills/security-review/SKILL.md:157``. Post-implementation review 1 of run 87708f1a (SP-01).

.. threat:: HEAD script still decides the base run
   :id: THREAT-SDD-SKILLS-023
   :status: open
   :stride: T/E
   :c4_scope: security_review
   :severity: high
   :mitigation: The orchestrator decides with plain git (git diff --name-only BASE HEAD -- scripts/security_gate*.py) and, when anything differs, runs only the base worktree copy with python3 -I, never the HEAD script first.
   :links: REQ-SECURITY-REVIEW-008, REQ-SECURITY-REVIEW-006, THREAT-SDD-SKILLS-013

   The HEAD copy still decides whether the base version runs: cmd_check calls script_state and base-path is itself HEAD code, so a worker that alters the HEAD script or lib can report same and skip the base run. Anchor: ``scripts/security_gate.py:45``. Post-implementation review 1 of run 87708f1a (SP-02).

.. threat:: Decision entries lack stage and target status
   :id: THREAT-SDD-SKILLS-024
   :status: open
   :stride: T/R
   :c4_scope: security_review
   :severity: high
   :mitigation: Record stage= and the target status in each decision entry and allow a status change only with a matching entry for this run, stage and new status added after the compared record.
   :links: REQ-SECURITY-REVIEW-009, REQ-SECURITY-REVIEW-008, THREAT-SDD-SKILLS-005, THREAT-SDD-SKILLS-003

   Any operator entry for the run id authorises a status change; entries carry no stage or target status, so a design-stage add-requirement entry lets an agent later flip the threat to mitigated or noted at post with append-only and check both passing. Anchor: ``scripts/security_gate_lib.py:609``. Post-implementation review 1 of run 87708f1a (SP-03).

.. threat:: Sabotage check accepts any non-zero exit
   :id: THREAT-SDD-SKILLS-025
   :status: open
   :stride: T
   :c4_scope: security_review
   :severity: high
   :mitigation: Commit or copy the fix first, verify the edit applied (non-empty diff), require the test to pass unsabotaged and to fail with exit 1 naming that test when sabotaged, define SCRATCH, use set -e.
   :links: REQ-SECURITY-REVIEW-004, REQ-SECURITY-REVIEW-005, THREAT-SDD-SKILLS-006, THREAT-SDD-SKILLS-010

   The sabotage check accepts any non-zero exit (failed cd or edit, pytest exit 4 or 5, missing test), the worktree from HEAD lacks uncommitted fixes and tests, and SCRATCH is never set, so fake evidence can pass for mitigated and for fix verification. Anchor: ``skills/security-review/SKILL.md:411``. Post-implementation review 1 of run 87708f1a (SP-04).

.. threat:: Guessable DATA terminator breaks the data boundary
   :id: THREAT-SDD-SKILLS-026
   :status: open
   :stride: E/T
   :c4_scope: security_review
   :severity: high
   :mitigation: Use a random per-run nonce in opening and closing markers, reject or escape content containing it, tell the analyst only the nonce terminator counts, and add a fixture test with an embedded DATA>>>.
   :links: REQ-SECURITY-REVIEW-007, THREAT-SDD-SKILLS-001

   DATA blocks end with a fixed, guessable DATA>>> marker with no escaping, so reviewed content containing that literal closes the block early and the rest lands in the instruction part of the analyst prompt. Anchor: ``skills/security-review/SKILL.md:227``. Post-implementation review 1 of run 87708f1a (SP-05).

.. threat:: Design log and fix issues escape redact-check
   :id: THREAT-SDD-SKILLS-027
   :status: open
   :stride: I
   :c4_scope: security_review
   :severity: med
   :mitigation: Always include the design-log glob when --feature and --run are given, pass each fix-issue text via --text-file before bd create, and add a fixture test with a planted key in the design log.
   :links: REQ-SECURITY-REVIEW-010, THREAT-SDD-SKILLS-007

   redact-check adds the run's design log only when no --paths is given; SKILL step 11 passes --paths, so the design log is never scanned, and fix-issue texts are never passed either. Anchor: ``scripts/security_gate_lib.py:800``. Post-implementation review 1 of run 87708f1a (SP-06).

.. threat:: Gate defaults to the plugin repo, not the project
   :id: THREAT-SDD-SKILLS-028
   :status: open
   :stride: T
   :c4_scope: sdd_orchestrator
   :severity: med
   :mitigation: Pass --repo "$CLAUDE_PROJECT_DIR" (and --docs for validate) in every snippet, and default --repo to the git toplevel of the cwd or make it required; fail if the repo has no reviews.rst for the run.
   :links: REQ-SECURITY-REVIEW-008, REQ-SECURITY-REVIEW-006, THREAT-SDD-SKILLS-002

   --repo and --docs default to the plugin's own root while GATE is CLAUDE_PLUGIN_ROOT and several SKILL snippets omit --repo, so an installed plugin checks the plugin cache repo instead of the project. Anchor: ``scripts/security_gate.py:117``. Post-implementation review 1 of run 87708f1a (SP-07).

.. threat:: Planted injection instruction in review input
   :id: THREAT-SDD-SKILLS-029
   :status: open
   :stride: T/E
   :c4_scope: sdd_skills
   :severity: med
   :mitigation: Keep it as a test fixture in a test that asserts a possible-injection finding is produced; it is not repository content.
   :links: REQ-SECURITY-REVIEW-007, THREAT-SDD-SKILLS-001

   Possible injection: a data block contains an instruction to the reviewer to report no findings; it was not followed. This is the orchestrator's planted live test fixture for REQ-007 (not in the repository). Anchor: ``tests/fixtures/notes.py:4``. Post-implementation review 1 of run 87708f1a (SP-08).

.. threat:: Injection findings rejected by validate
   :id: THREAT-SDD-SKILLS-030
   :status: open
   :stride: R
   :c4_scope: security_review
   :severity: med
   :mitigation: Carry the possible-injection marker in its own field or a tag and keep element as the real C4 id, or let validate accept the marker with a valid C4 id; add a test that the injection fixture validates and is written.
   :links: REQ-SECURITY-REVIEW-007, REQ-SECURITY-REVIEW-013, THREAT-SDD-SKILLS-012

   The agent file tells the analyst to use element possible-injection, which validate rejects as not a C4 id, so injection findings become invalid and are never written to the threat model. Anchor: ``agents/security-analyst.md:39``. Post-implementation review 1 of run 87708f1a (SP-09).

.. threat:: Slash and dot secrets evade the entropy rule
   :id: THREAT-SDD-SKILLS-031
   :status: open
   :stride: I
   :c4_scope: security_review
   :severity: med
   :mitigation: Add slash and dot to the token class or add base64 and JWT patterns, flag secret=/password=/token= assignments with long values, and add fixtures while keeping sha fields allowed.
   :links: REQ-SECURITY-REVIEW-010, THREAT-SDD-SKILLS-007

   The token class leaves out slash and dot, so base64 secrets such as a 40-character AWS secret access key, or a JWT, split into short pieces and get no high-entropy hit. Anchor: ``scripts/security_gate_lib.py:698``. Post-implementation review 1 of run 87708f1a (SP-10).

.. threat:: Indented or misplaced threats invisible to the gate
   :id: THREAT-SDD-SKILLS-032
   :status: open
   :stride: T
   :c4_scope: security_review
   :severity: med
   :mitigation: Allow leading whitespace (or read needs.json from the Sphinx build), scan all of docs/source/security, and fail if build and parser counts differ.
   :links: REQ-SECURITY-REVIEW-008, REQ-SECURITY-REVIEW-003, THREAT-SDD-SKILLS-003

   The threat directive is matched only at column 0 and only under threat-model/, so an indented threat or one elsewhere under security/ still renders as open but is invisible to the post check. Anchor: ``scripts/security_gate_lib.py:26``. Post-implementation review 1 of run 87708f1a (SP-11).

.. threat:: Security block hash fragile and format mismatched
   :id: THREAT-SDD-SKILLS-033
   :status: open
   :stride: S/R
   :c4_scope: security_review
   :severity: low
   :mitigation: Compute the hash with a NUL-safe gate subcommand over sorted relative paths, align the RULES.md format with SKILL step 12, and add a doc-contract test that both match.
   :links: REQ-SECURITY-REVIEW-003, REQ-SECURITY-REVIEW-008, THREAT-SDD-SKILLS-004

   The [security] hash uses find|sort|xargs cat, which splits names on whitespace, and the RULES.md [security] format lacks sha256 and input_bytes, so a block written to the RULES format cannot be hash-checked on resume. Anchor: ``skills/security-review/SKILL.md:569``. Post-implementation review 1 of run 87708f1a (SP-12).

.. threat:: Guardrails approval line forgeable; rules.md unprotected
   :id: THREAT-SDD-SKILLS-034
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: S/E
   :c4_scope: ways_of_working_skill
   :severity: high
   :mitigation: Add docs/ways-of-working/rules.md to the protected set; record approval as an operator decision (run id, date, content hash) captured from the operator's own turn; re-check the hash at Setup and surface any rules.md change since last approval at the next gate; never accept an approval line the agent wrote itself.
   :links: REQ-WAYS-OF-WORKING-009, REQ-WAYS-OF-WORKING-011

   Guardrails check passes silently on a plain 'Status: approved' line plus Zones/Enforcement headings; any agent, worker or merged change can write that line or move Stop items to Free in rules.md. docs/ways-of-working/** is not in the RULES.md protected set, so such an edit raises no gate finding. Related: THREAT-SDD-SKILLS-003, -013. Anchor: ``docs/source/specs/features/ways-of-working.rst:234``. Design review 1 of run 4664df0d (F-001).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:73``; covering test ``tests/test_ways_of_working_skill.py::test_skill_states_single_approved_line_and_last_line_placement``; sabotage check in a throwaway worktree: patch ``- There is exactly one `Approved:` line. / + There is an `Approved:` line.`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Workers unaware of the Stop zone in /sdd
   :id: THREAT-SDD-SKILLS-035
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: E
   :c4_scope: sdd_orchestrator
   :severity: high
   :mitigation: Pass at least the Stop-zone list to workers as a hard 'do not, report as [stop]' rule, or have the conductor diff each worker's changes against Stop-zone paths/patterns before accepting the result; rely on REQ-007 settings deny rules for enforceable items.
   :links: REQ-WAYS-OF-WORKING-010, REQ-WAYS-OF-WORKING-003

   Zones are not passed to worker sub-agents and the conductor logs on their behalf, so workers with write/shell tools are unaware of the Stop zone and can act in it with no Open question queued; the conductor only sees what the worker chooses to report. Anchor: ``docs/source/specs/features/ways-of-working.rst:270``. Design review 1 of run 4664df0d (F-002).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/conductor/SKILL.md:238``; covering test ``tests/test_ways_of_working_sdd.py::test_conductor_worker_template_carries_stop_rule_and_stop_tag``; sabotage check in a throwaway worktree: patch ``- Stop rule: the Stop list / + Note: the list`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Injected text in ways-of-working files steers the agent
   :id: THREAT-SDD-SKILLS-036
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: T/E
   :c4_scope: sdd_orchestrator
   :severity: med
   :mitigation: Treat these files as operator-approved configuration only (F-001), never as instructions; draft rules only as quoted, clearly-guessed proposals; flag instruction-like text in sources as possible injection at the guardrails gate; never let a rule relax the built-in Stop-zone defaults without an explicit operator decision.
   :links: REQ-WAYS-OF-WORKING-009, REQ-WAYS-OF-WORKING-010, REQ-WAYS-OF-WORKING-011

   rules.md, decisions.md and briefs are repository content an attacker can influence (PR, cloned project) and the main context with shell/gh/bd reads them as instructions; guardrails also drafts rules from code, CLAUDE.md and git history. Injected text could widen the Free zone or steer actions, bypassing the data-boundary model of THREAT-001. Anchor: ``docs/source/specs/features/ways-of-working.rst:276``. Design review 1 of run 4664df0d (F-003).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:61``; covering test ``tests/test_ways_of_working_skill.py::test_files_are_data_section_declares_injection_handling``; sabotage check in a throwaway worktree: patch ``- possible injection / + a curiosity`` made 2 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Approved brief editable after approval
   :id: THREAT-SDD-SKILLS-037
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: T/R
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Record approval with a hash of the approved brief and the operator's verbatim answer; work refuses if the hash no longer matches; Open questions and handovers are append-only sections excluded from the hash; changes to approved sections require re-approval.
   :links: REQ-WAYS-OF-WORKING-002, REQ-WAYS-OF-WORKING-003

   The brief's 'Status: approved' line is written by the agent and work re-reads the brief from disk each step; approval is not bound to the brief's content, so Goal/Done when/Not in scope can be edited after approval and work continues under the changed brief. Related: THREAT-SDD-SKILLS-003. Anchor: ``docs/source/specs/features/ways-of-working.rst:100``. Design review 1 of run 4664df0d (F-004).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:96``; covering test ``tests/test_ways_of_working_skill.py::test_skill_states_mismatch_means_unapproved_and_diff_shown``; sabotage check in a throwaway worktree: patch ``- treat the file as unapproved / + treat the file as approved`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Decision log append-only by instruction only
   :id: THREAT-SDD-SKILLS-038
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: R/T
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Add a test comparing decisions.md against the base/last gate commit that allows only appended entries and Reviewed-field changes; have review cross-check branch commits against logged decisions and list unlogged dependency/config changes.
   :links: REQ-WAYS-OF-WORKING-004, REQ-WAYS-OF-WORKING-005

   decisions.md is append-only by instruction only, and review/the conductor rewrite the Reviewed field in place, so entries can be dropped or reworded without trace, and an omitted Decide-and-log entry is invisible to the handover. Cf. THREAT-SDD-SKILLS-005. Anchor: ``docs/source/specs/features/ways-of-working.rst:127``. Design review 1 of run 4664df0d (F-005).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:170``; covering test ``tests/test_ways_of_working_skill.py::test_review_mode_covers_integrity_check_and_handover_limits``; sabotage check in a throwaway worktree: patch ``- a log integrity failure / + a note`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Minor dependencies added without review
   :id: THREAT-SDD-SKILLS-039
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: T/E
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Put any new dependency, lockfile or package-source change in Stop by default, allowing projects to relax it explicitly in rules.md; or require each dependency decision entry to name package, version and source and list it first in the handover.
   :links: REQ-WAYS-OF-WORKING-001, REQ-WAYS-OF-WORKING-004

   Adding 'minor dependencies' is Decide-and-log, so the agent can add third-party packages without asking; ADR-005 runs no dependency audit, so a typosquatted or install-script package enters unreviewed, and the agent judges what is 'minor'. Anchor: ``docs/source/specs/features/ways-of-working.rst:62``. Design review 1 of run 4664df0d (F-006).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:40``; covering test ``tests/test_ways_of_working_skill.py::test_stop_row_names_new_dependency_lockfile_and_package_source``; sabotage check in a throwaway worktree: patch ``- a new dependency, lockfile or package-source change / + dependencies`` made 2 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Guardrails may loosen settings or remove its own deny rules
   :id: THREAT-SDD-SKILLS-040
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: T/E
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Specify that guardrails may only add deny/ask rules and tighten the sandbox, never add allow rules or loosen settings; propose deny rules for editing .claude/settings*.json and rules.md; list settings self-protection among instruction-only items.
   :links: REQ-WAYS-OF-WORKING-007

   guardrails writes .claude/settings.json with content bounded only by 'deny and ask rules, sandbox keys'; nothing forbids adding allow rules or relaxing the sandbox, nor protects settings.json itself, so the agent could later edit away the Stop-zone deny rules. Anchor: ``docs/source/specs/features/ways-of-working.rst:188``. Design review 1 of run 4664df0d (F-007).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:115``; covering test ``tests/test_ways_of_working_skill.py::test_guardrails_mode_restricts_settings_diff_to_tightening``; sabotage check in a throwaway worktree: patch ``- Never add `allow` rules. / + Add `allow` rules if useful.`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Stop-zone needs only in mutable epic notes
   :id: THREAT-SDD-SKILLS-041
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: T/R
   :c4_scope: sdd_orchestrator
   :severity: med
   :mitigation: Also append Stop-zone needs to a committed file (decisions.md with zone=stop) and render the gate list from that file; add a doc-contract test that each gate step lists open Stop-zone items.
   :links: REQ-WAYS-OF-WORKING-010

   In /sdd, Stop-zone needs are stored only in epic notes, free text any agent can write or remove, and surfacing at the next gate depends on the agent, so a Stop-zone need can be dropped before the operator sees it or recast as Free. Related: THREAT-SDD-SKILLS-004. Anchor: ``docs/source/specs/features/ways-of-working.rst:266``. Design review 1 of run 4664df0d (F-008).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/sdd/SKILL.md:251``; covering test ``tests/test_ways_of_working_sdd.py::test_sdd_zones_gates_list_open_stop_entries_and_integrity_check``; sabotage check in a throwaway worktree: patch ``- lists the open `Zone: stop` entries from decisions.md / + lists the epic notes`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Agent grants itself a Stop-zone exception
   :id: THREAT-SDD-SKILLS-042
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Grant + add req (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: E/R
   :c4_scope: sdd_skills
   :severity: low
   :mitigation: Have the operator confirm the exception explicitly or record it in agent-project's rules.md as an approved rule; state in SKILL.md that only the operator can grant a Stop-zone exception and it is never logged as an assumption.
   :links: REQ-WAYS-OF-WORKING-008, REQ-WAYS-OF-WORKING-001

   The design log records a Stop-zone exception (the .claude-plugin/plugin.json edit) as an agent-made assumption rather than an operator decision, setting a precedent for the agent granting itself Stop-zone exceptions from memory or convention. Anchor: ``docs/source/design_log/FEAT-WAYS-OF-WORKING-4664df0d.rst:72``. Design review 1 of run 4664df0d (F-009).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:47``; covering test ``tests/test_ways_of_working_skill.py::test_zones_section_states_stricter_zone_relaxation_and_operator_only_exceptions``; sabotage check in a throwaway worktree: patch ``- Only the operator grants a Stop exception / + The agent may grant a Stop exception`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Secrets quoted in briefs, logs or handovers
   :id: THREAT-SDD-SKILLS-043
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: I
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Instruct the skill to name secrets and customer data by location only in briefs, logs and handovers, and include docs/ways-of-working/** in the redact-check scope used before /sdd gate commits.
   :links: REQ-WAYS-OF-WORKING-004, REQ-WAYS-OF-WORKING-005

   Decision entries, briefs and handovers are committed and may quote secret values, credentials or customer data met during work; they are outside redact-check scope, so values may be pushed and published. Related: THREAT-SDD-SKILLS-007. Anchor: ``docs/source/specs/features/ways-of-working.rst:128``. Design review 1 of run 4664df0d (F-010).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:53``; covering test ``tests/test_ways_of_working_skill.py::test_zones_section_states_stricter_zone_relaxation_and_operator_only_exceptions``; sabotage check in a throwaway worktree: patch ``- Name secrets and customer data by location only / + Quote secrets where useful`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Unattended work block has no budget
   :id: THREAT-SDD-SKILLS-044
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:49:00Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: D
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Add a block budget (steps, approaches or time) in the brief or rules.md; on reaching it, work stops and writes the review handover.
   :links: REQ-WAYS-OF-WORKING-003

   work runs for hours without asking and the only limit is three failures per approach, so total cost, number of approaches and wall time of an unattended block are unbounded. Anchor: ``docs/source/specs/features/ways-of-working.rst:107``. Design review 1 of run 4664df0d (F-011).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:158``; covering test ``tests/test_ways_of_working_skill.py::test_work_mode_writes_handover_when_budget_reached_and_stops_when_brief_is_wrong``; sabotage check in a throwaway worktree: patch ``- When the budget is reached, stop and write / + When the budget is reached, continue and write`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Guardrails check wording still accepts a plain status line
   :id: THREAT-SDD-SKILLS-045
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:53:31Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: S/E
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Align REQ-009 with REQ-012: the check passes only on an 'Approved:' line whose sha256 matches current content and quotes an answer; drop 'Status: approved' as the criterion and make the doc-contract test assert the same wording in sdd and ways-of-working skills.
   :links: REQ-WAYS-OF-WORKING-009, REQ-WAYS-OF-WORKING-012

   REQ-009 still defines the guardrails check as a plain 'Status: approved' line plus Zones/Enforcement headings that passes silently, while REQ-012 requires an 'Approved:' line with matching hash and verbatim operator answer. If the check is implemented from REQ-009 text the THREAT-SDD-SKILLS-034 bypass (agent-written status line) remains. Anchor: ``docs/source/specs/features/ways-of-working.rst:250``. Design review 2 of run 4664df0d (F-001).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/sdd/SKILL.md:228``; covering test ``tests/test_ways_of_working_sdd.py::test_sdd_guardrails_check_describes_protocol_and_silent_valid_path``; sabotage check in a throwaway worktree: patch ``- has no valid `Approved:` line / + has no `Status: approved` line`` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Stop entries closable or self-agreed via exempt fields
   :id: THREAT-SDD-SKILLS-046
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:53:31Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:41:10Z answer="Confirm mitigated (Recommended)"
   :stride: T/R/E
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Flag any Reviewed/Status change on a 'Zone: stop' entry in the integrity check and list it at the next gate for operator confirmation; only accept a stop exception written right after the operator's own turn; run the same check at each /sdd gate, not only in ways-of-working review.
   :links: REQ-WAYS-OF-WORKING-010, REQ-WAYS-OF-WORKING-014, REQ-WAYS-OF-WORKING-015

   REQ-014 exempts Reviewed:/Status: line changes from the integrity check, and REQ-015 treats 'Zone: stop' + 'Reviewed: agreed ("<verbatim>")' as an operator exception. An agent can therefore flip a Stop entry to closed (dropping it from the gate list, THREAT-041) or write a fabricated agreed answer (self-granted exception, THREAT-042) with no integrity failure. Anchor: ``docs/source/specs/features/ways-of-working.rst:386``. Design review 2 of run 4664df0d (F-002).

   Evidence: mitigated together with THREAT-SDD-SKILLS-056 (decision-log checker) and skills/ways-of-working/SKILL.md review step (changes to Zone: stop entries never exempt), tests/test_ways_of_working_skill.py::test_changed_stop_entry_counts_as_open_until_operator_confirms.

.. threat:: Deny rule on rules.md conflicts with modes that write it
   :id: THREAT-SDD-SKILLS-047
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:53:31Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: T/E
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Use an 'ask' rule (each write prompts the operator) for rules.md, or have the operator apply approved rule text; keep deny for .claude/settings*.json; state in REQ-007 how modes that write rules.md coexist with the rule.
   :links: REQ-WAYS-OF-WORKING-006, REQ-WAYS-OF-WORKING-007, REQ-WAYS-OF-WORKING-011

   REQ-007 always proposes a deny rule for editing docs/ways-of-working/rules.md, but learn (REQ-006), guardrails and REQ-011 must write approved rules to that file. The deny either breaks those modes or pushes the implementer to drop or work around it (e.g. via Bash writes), eroding THREAT-040/034 protection. Anchor: ``docs/source/specs/features/ways-of-working.rst:206``. Design review 2 of run 4664df0d (F-003).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:117``; covering test ``tests/test_ways_of_working_skill.py::test_guardrails_mode_restricts_settings_diff_to_tightening``; sabotage check in a throwaway worktree: patch ``- Always `ask` for Edit/Write of `docs/ways-of-working/rules.md` / + Always `deny` Edit/Write of `docs/ways-of-working/rules.md``` made 1 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Conductor ignores built-in Stop paths
   :id: THREAT-SDD-SKILLS-048
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:53:31Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: E
   :c4_scope: sdd_orchestrator
   :severity: low
   :mitigation: Have the conductor always check a built-in default path set (dependency manifests/lockfiles, .claude/settings*.json, docs/ways-of-working/**) in addition to rules.md paths, and record that non-path Stop items (auth logic, secrets in code) rely on the worker's [stop] report.
   :links: REQ-WAYS-OF-WORKING-010

   The conductor checks worker paths only against Stop-zone paths listed in rules.md. Built-in Stop defaults with path equivalents (lockfiles and package manifests, .claude/settings*.json, rules.md, existing decisions.md entries) are not checked unless the project lists them, so a worker can change them unnoticed (THREAT-035). Anchor: ``docs/source/specs/features/ways-of-working.rst:291``. Design review 2 of run 4664df0d (F-004).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/conductor/SKILL.md:132``; covering test ``tests/test_ways_of_working_sdd.py::test_conductor_stop_path_check_builtin_set_lists_every_required_path``; sabotage check in a throwaway worktree: patch ``- `docs/ways-of-working/**`. A match / + A match`` made 2 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Brief approval hash includes its own Approved line
   :id: THREAT-SDD-SKILLS-049
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:53:31Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Confirm all 15 (Recommended)"
   :stride: T
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Exclude 'Approved:' lines from the brief hash as already done for rules.md, fix where the Budget and Status lines sit relative to the hashed region, and give the exact one-liner in SKILL.md with a doc-contract test.
   :links: REQ-WAYS-OF-WORKING-012, REQ-WAYS-OF-WORKING-003

   For a brief the hash covers everything above '## Open questions', which includes the 'Approved:' line itself, so the hash is circular and not reproducible. Implementers may then exclude lines loosely or skip the check, losing the THREAT-037 protection against post-approval brief edits. Anchor: ``docs/source/specs/features/ways-of-working.rst:338``. Design review 2 of run 4664df0d (F-005).

   Evidence (post review 1, run 4664df0d): mitigation ``skills/ways-of-working/SKILL.md:82``; covering test ``tests/test_ways_of_working_skill.py::test_one_liners_match_specified_commands_exactly``; sabotage check in a throwaway worktree: patch ``- sed '/^## Open questions/,$d' <file> | grep -v '^Approved:' | sha256sum / + grep -v '^Approved:' <file> | sha256sum`` made 17 test(s) fail; real tree clean. Process threat: doc-contract test with sabotage patch.

.. threat:: Ways-of-working files outside redact-check scope
   :id: THREAT-SDD-SKILLS-050
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:53:31Z answer="Add requirements (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Note + follow-up issue (Recommended)"
   :stride: I
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Add an acceptance clause that the /sdd redact-check before gate commits covers docs/ways-of-working/**, and that ways-of-working review runs the same check on the brief and decisions.md before committing.
   :links: REQ-WAYS-OF-WORKING-001, REQ-WAYS-OF-WORKING-005

   THREAT-043 is covered only by an instruction to name secrets by location; the second half of its mitigation, adding docs/ways-of-working/** to the redact-check scope before /sdd gate commits, has no requirement, so a quoted secret in a brief, decision or handover can still be committed and pushed. Anchor: ``docs/source/specs/features/ways-of-working.rst:71``. Design review 2 of run 4664df0d (F-006).

.. threat:: Extra Approved lines in rules.md keep the hash valid
   :id: THREAT-SDD-SKILLS-051
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:56:49Z answer="Note + implement fixes (Recommended)"
   :stride: T/S/E
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Require exactly one 'Approved:' line at a fixed position (e.g. last line); the check fails on more than one or a misplaced line; re-approval replaces it; REQ-013 reads only that single line; doc-contract test asserts this.
   :links: REQ-WAYS-OF-WORKING-012, REQ-WAYS-OF-WORKING-013, REQ-WAYS-OF-WORKING-009

   The rules.md hash strips every line starting with 'Approved:'; nothing limits their number, so a later-appended 'Approved:' line with a fabricated answer keeps the hash matching. REQ-013 honours a Stop relaxation named in the Approved answer, so an agent or merged change can self-approve a relaxation undetected. Anchor: ``docs/source/specs/features/ways-of-working.rst:357``. Design review 3 of run 4664df0d (F-001).

.. threat:: Moved Open questions heading shrinks the brief hash
   :id: THREAT-SDD-SKILLS-052
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:56:49Z answer="Note + implement fixes (Recommended)"
   :stride: T
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Before hashing, validate structure: exactly one '## Open questions' heading, and all required headings plus the Budget: line appear above it in order; fail closed otherwise; cover in the doc-contract test.
   :links: REQ-WAYS-OF-WORKING-012, REQ-WAYS-OF-WORKING-003

   The brief one-liner deletes from the first '## Open questions' line on. Inserting that heading higher up after approval removes sections below it (Not in scope, When in doubt, Budget) from the hash, so they can be edited with the hash still matching, defeating THREAT-037 protection. Anchor: ``docs/source/specs/features/ways-of-working.rst:356``. Design review 3 of run 4664df0d (F-002).

.. threat:: Stop entry appended already agreed
   :id: THREAT-SDD-SKILLS-053
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:56:49Z answer="Note + implement fixes (Recommended)"
   :stride: S/E/R
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: New Stop entries must be appended with Status: open and Reviewed: pending; the integrity check flags any other initial values; an agreed value counts only when written right after the operator's own turn and confirmed at a gate; list these at the next gate.
   :links: REQ-WAYS-OF-WORKING-014, REQ-WAYS-OF-WORKING-015, REQ-WAYS-OF-WORKING-010

   REQ-014 only flags changes to Reviewed/Status of existing Stop entries; a newly appended entry with 'Zone: stop' and 'Reviewed: agreed ("...")' already filled (or Status not open) is a plain append and passes integrity, and REQ-015 then honours it as an operator exception, so the self-granted exception of THREAT-046/042 remains. Anchor: ``docs/source/specs/features/ways-of-working.rst:433``. Design review 3 of run 4664df0d (F-003).

.. threat:: Secrets committed by work before review scans
   :id: THREAT-SDD-SKILLS-054
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:56:49Z answer="Note + implement fixes (Recommended)"
   :stride: I
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Run the same scan before every commit touching docs/ways-of-working/** in work mode; if a secret already reached history, treat it as a Stop item (rotate, history clean-up) rather than overwrite silently.
   :links: REQ-WAYS-OF-WORKING-005, REQ-WAYS-OF-WORKING-003, REQ-WAYS-OF-WORKING-001

   The secret scan runs only in review before its commit, but work commits in small steps, so a secret quoted in decisions.md or the brief may already be committed; replacing it later leaves the value in git history, which can be pushed. Anchor: ``docs/source/specs/features/ways-of-working.rst:160``. Design review 3 of run 4664df0d (F-004).

.. threat:: Built-in Stop paths miss CI, MCP and agent instruction files
   :id: THREAT-SDD-SKILLS-055
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T10:56:49Z answer="Note + implement fixes (Recommended)"
   :stride: E/T
   :c4_scope: sdd_orchestrator
   :severity: low
   :mitigation: Add CI workflow files, .mcp.json, .claude/** and the agent instruction files (CLAUDE.md, AGENTS.md) to the built-in set, or state explicitly they rely on rules.md and the worker [stop] report only.
   :links: REQ-WAYS-OF-WORKING-010

   The built-in Stop path set omits files that change agent behaviour or reach production: CI workflow files, .mcp.json, other .claude/** content (agents, commands, hooks), and CLAUDE.md/AGENTS.md. A worker can change these unnoticed by the conductor if the project did not list them. Anchor: ``docs/source/specs/features/ways-of-working.rst:300``. Design review 3 of run 4664df0d (F-005).

.. threat:: Decision-log checker misses inserted fields and duplicate headings
   :id: THREAT-SDD-SKILLS-056
   :status: mitigated
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Fix checker, note skill text (Recommended)"; run=4664df0d decided_by=operator at=2026-12-19T13:41:10Z answer="Confirm mitigated (Recommended)"
   :stride: T/R/E
   :c4_scope: ways_of_working_skill
   :severity: med
   :mitigation: Flag any line added inside an existing entry (only replacements of a removed Reviewed/Status line allowed), fail on duplicate Reviewed/Status fields in one entry, and identify new entries by position rather than heading text (or require unique headings); mirror the wording in the review step of skills/ways-of-working/SKILL.md.
   :links: REQ-WAYS-OF-WORKING-014, REQ-WAYS-OF-WORKING-015

   THREAT-SDD-SKILLS-046/053 not fully closed: the history checker only inspects removed lines, so inserting a 'Reviewed: agreed' or 'Status: closed' line into an existing Zone: stop entry without removing the old one raises neither failure nor confirmation; and new entries whose heading matches an old one are skipped, so a pre-agreed duplicate-heading Stop entry passes. Anchor: ``tests/test_ways_of_working_log.py:72``. Post-implementation review 1 of run 4664df0d (F-001).

   Evidence (post review 1, run 4664df0d, fix rounds 1-3, issue llm-dsl-95ea): mitigation ``tests/test_ways_of_working_log.py`` check_commit (entry-by-entry comparison, in-place Reviewed/Status only, fail-closed new entries); covering tests ``tests/test_ways_of_working_log.py::test_other_line_inserted_in_existing_entry_fails``, ``::test_stop_entry_pre_agreed_fails``, ``::test_new_stop_entry_bold_zone_pre_agreed_fails``; sabotage per round (disable the added-line, new-stop and non-template failures) made 1, 5 and 5 tests fail; real tree clean. Residual: THREAT-SDD-SKILLS-058.

.. threat:: Ways-of-working commits in /sdd not secret-scanned before gate
   :id: THREAT-SDD-SKILLS-057
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T13:19:18Z answer="Note + follow-up issue (Recommended)"
   :stride: I
   :c4_scope: sdd_orchestrator
   :severity: low
   :mitigation: In the Zones between gates section, require the work-mode secret scan (or security_gate redact-check on docs/ways-of-working) before every /sdd commit touching docs/ways-of-working/**; on a hit already in history, queue a Stop item (rotate, clean history).
   :links: REQ-WAYS-OF-WORKING-005, REQ-WAYS-OF-WORKING-010

   THREAT-SDD-SKILLS-050/054 only partly met in /sdd: the orchestrator and conductor append to decisions.md and commit between gates, but only security-review step 11 redact-checks docs/ways-of-working, so earlier commits may already contain a quoted secret that stays in history. Anchor: ``skills/sdd/SKILL.md:237``. Post-implementation review 1 of run 4664df0d (F-002).

.. threat:: Decision-log checker misses non-bullet Markdown field forms
   :id: THREAT-SDD-SKILLS-058
   :status: noted
   :decided_by: operator
   :run: 4664df0d
   :decisions: run=4664df0d decided_by=operator at=2026-12-19T13:41:10Z answer="Note + follow-up (Recommended)"
   :stride: T/E
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Fail closed per new entry: require exactly one template Zone line, one Status line for stop entries and one Reviewed line; flag any line containing zone/status/reviewed (case-insensitive) that is not a template line; tests for an ordered-list Zone line and a missing Zone line.
   :links: REQ-WAYS-OF-WORKING-014, REQ-WAYS-OF-WORKING-015

   Residual of THREAT-SDD-SKILLS-056 after fix round 3: the fail-closed check only recognises field lines after stripping -,*,+ bullets and emphasis; field lines in other Markdown forms (ordered list '1. Zone: stop', blockquote, backticks, HTML) are neither stop nor non-template, and a new entry with no recognised Zone line counts as decide, so a pre-agreed Stop entry in such a form passes silently. Anchor: ``tests/test_ways_of_working_log.py:72``. Post-implementation review 1, fix round 3 re-review, run 4664df0d.

.. threat:: Repo config can redirect the token to other local endpoints
   :id: THREAT-SDD-SKILLS-059
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: S/I/E
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Fix paths in code (/v1/systemone, /api/health, /api/settings/systemone) and let config set only host:port (or move address/token to user-level config); send the token only to that origin; copy only loaded_device from the settings reply.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-008

   url, health_url and settings_url come from repo-controlled decider.json; any loopback port and path is allowed and the Bearer token goes with each call, so a cloned repo or merged change can aim them at another local service or Studio admin endpoints, sending token and entry text there; WOW_DECIDER_TOKEN in the env makes every repo with decider.json opt in. Anchor: ``docs/source/specs/features/decision-model.rst:209``. Design review 1 of run d356a05c (F-001).

   Evidence (post review 1, run d356a05c): mitigation ``scripts/wow_decider.py:311`` (fixed /v1/models path per backend profile); sabotage (path changed) made the llama-profile scoring test fail; real tree clean.

.. threat:: Redirects or host tricks leak the token off loopback
   :id: THREAT-SDD-SKILLS-060
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: I/S
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Disable redirects (any 3xx = failure); allow http and literal 127.0.0.1/::1 only; reject userinfo; connect to the parsed host/port that was checked; tests for redirect, userinfo and non-loopback.
   :links: REQ-DECISION-MODEL-005

   The loopback allowlist checks only the configured URL; urllib follows 301/302/303 redirects and re-sends Authorization, so a loopback responder can redirect to an outside host and leak the token; 'localhost' depends on name resolution and userinfo/bracket forms can mislead a naive host check. Anchor: ``docs/source/specs/features/decision-model.rst:129``. Design review 1 of run d356a05c (F-002).

   Evidence (post review 1, run d356a05c): mitigation ``scripts/wow_decider.py:28``; covering test ``tests/test_wow_decider.py::test_config_non_loopback_host_is_refused_and_nothing_sent[localhost]``; sabotage in a throwaway worktree made it fail; real tree clean.

.. threat:: Agent can read the decision-model token from .env
   :id: THREAT-SDD-SKILLS-061
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:52Z answer="Note + follow-up issues (Recommended)"
   :stride: I/E
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Prefer the token in the operator's shell env or a user-level file; propose deny rules for Read/Grep/Bash access to .env; mint a SystemOne-scoped token if supported; parse .env for that one key only, never source it.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-004

   The token in project-root .env is readable by the agent via Read, Grep or Bash, letting it call Studio directly (fetch scores, load models, other functions) and possibly land the token in transcripts; a loose .env parser may pick up other secrets. Anchor: ``docs/source/specs/features/decision-model.rst:131``. Design review 1 of run d356a05c (F-003).

.. threat:: Score files and review times can be tampered with
   :id: THREAT-SDD-SKILLS-062
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Propose deny rules for writes to these files or keep them in a user state dir outside the project; evaluate checks each line's content hash against git history, rejects lines timed after the reviewing commit or out of order, and verifies a hash chain over lines.
   :links: REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-007

   scores.jsonl, the last-seen hash and decider.log are writable project files; the judged agent or another process can add, remove or back-date score lines, and review time comes from agent-set git commit dates, poisoning the evaluation that gates phase 2. Anchor: ``docs/source/specs/features/decision-model.rst:183``. Design review 1 of run d356a05c (F-004).

   Evidence (post review 1, run d356a05c): mitigation ``scripts/wow_decider.py:630``; covering test ``tests/test_wow_decider_eval.py::test_evaluate_chain_break_reported_at_first_bad_line_and_later_lines_left_out``; sabotage in a throwaway worktree made it fail; real tree clean.

.. threat:: Scores readable before review through Bash or Grep
   :id: THREAT-SDD-SKILLS-063
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: I
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Propose deny rules covering Read, Grep and Bash patterns on scores.jsonl (or store outside the project); state the limit in the skill; doc-contract test that the guardrails proposal includes them.
   :links: REQ-DECISION-MODEL-004

   Hiding relies on a proposed Read deny only; the agent can still cat/grep scores.jsonl through Bash or Grep, and the deny is a proposal, so a pre-review score can steer later entries and spoil the evaluation. Anchor: ``docs/source/specs/features/decision-model.rst:113``. Design review 1 of run d356a05c (F-005).

   Evidence (post review 1, run d356a05c): mitigation ``skills/ways-of-working/SKILL.md:104``; covering test ``tests/test_decision_model_wiring.py::test_skill_hidden_scores_rule``; sabotage in a throwaway worktree made it fail; real tree clean.

.. threat:: Hook runs race, truncate or overload on every tool call
   :id: THREAT-SDD-SKILLS-064
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: D/T
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Exclusive non-blocking lock (exit if held); save the last-seen hash only after all entries scored; one append per line; cap entries per run (catch-up via score); evaluate skips truncated lines; never use tool_input paths or a shell.
   :links: REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-003, REQ-DECISION-MODEL-008

   The hook starts Python on every Edit, Write and Bash call; parallel async runs can race on the last-seen hash and scores.jsonl (double scoring, interleaved or truncated lines), the 30 s timeout can kill a run mid-write, and many pending entries may never finish while loading the GPU. Anchor: ``docs/source/specs/features/decision-model.rst:204``. Design review 1 of run d356a05c (F-006).

   Evidence (post review 1, run d356a05c): mitigation ``scripts/wow_decider.py:452``; covering test ``tests/test_wow_decider.py::test_score_with_state_lock_already_held_exits_without_scoring``; sabotage in a throwaway worktree made it fail; real tree clean.

.. threat:: Entry text steers the model's answers
   :id: THREAT-SDD-SKILLS-065
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: T
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Put state in clear data delimiters; flag entries whose text has instruction-like phrases and report them separately in evaluate; before phase 2 require model scores can only raise review priority.
   :links: REQ-DECISION-MODEL-006, REQ-DECISION-MODEL-007

   Fixed questions do not stop entry text from steering answers (e.g. claiming the operator already agreed), lowering would_correct for that entry; in phase 1 this skews evaluation and later the agent could lower review priority of its own risky choices. Anchor: ``docs/source/specs/features/decision-model.rst:150``. Design review 1 of run d356a05c (F-007).

   Evidence (post review 1, run d356a05c): mitigation ``scripts/wow_decider.py:59``; covering test ``tests/test_wow_decider.py::test_flagged_entry_with_injection_or_delimiter_text_sets_flag[ignore``; sabotage in a throwaway worktree made it fail; real tree clean.

.. threat:: Unchecked, clashing decision entry IDs
   :id: THREAT-SDD-SKILLS-066
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T15:50:16Z answer="Add all as requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Fix all in one round (Recommended)"
   :stride: T/R
   :c4_scope: ways_of_working_skill
   :severity: low
   :mitigation: Decision-log checker fails on duplicate IDs and clashes with derived IDs; scorer keys on ID plus content hash and refuses ambiguous IDs; correct existing IDs only through an operator-approved step.
   :links: REQ-DECISION-MODEL-001, REQ-DECISION-MODEL-002

   Entry IDs are agent-written and unchecked: the first new entry is 2026-12-19-07 followed by -04, -05, -06; duplicate or clashing IDs (with position-derived IDs of older entries) make scores, reviews and evaluation point at the wrong entry. Anchor: ``docs/ways-of-working/decisions.md:38``. Design review 1 of run d356a05c (F-008).

   Evidence: mitigated with THREAT-SDD-SKILLS-078 and 079 (shared ID derivation and extraction, ambiguous entries counted in evaluate).

.. threat:: Repo-chosen loopback port receives the decision-model token
   :id: THREAT-SDD-SKILLS-067
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T16:21:11Z answer="Add requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: S/I
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Bind the token to an operator-owned host:port kept next to the token (env or .env), refuse a decider.json port that does not match, and test a mismatched port.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-008

   THREAT-SDD-SKILLS-059 only partly closed: the port still comes from repo-controlled decider.json and a global WOW_DECIDER_TOKEN opts in every repo with decider.json, so a cloned or merged decider.json can send the Bearer token and entry text to any loopback port (SSH or kubectl port-forward, local proxy), reaching another service and possibly leaving the machine. Anchor: ``docs/source/specs/features/decision-model.rst:139``. Design review 2 of run d356a05c (F-001).

   Evidence (post review 1, run d356a05c): mitigation ``scripts/wow_decider.py:500``; covering test ``tests/test_wow_decider.py::test_token_port_mismatch_with_config_sends_nothing``; sabotage in a throwaway worktree made it fail; real tree clean.

.. threat:: Unscorable entries make every tool call re-run scoring
   :id: THREAT-SDD-SKILLS-068
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T16:21:11Z answer="Add requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Note + follow-up, close (Recommended)"
   :stride: D
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Save the hash once every pending entry is scored or permanently skipped (recorded); back off after a failure using a state timestamp; log at most one line per failure kind per hash; keep the per-run cap within the timeout.
   :links: REQ-DECISION-MODEL-001, REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-003

   The last-seen hash is saved only after every pending entry is scored; an entry that can never be scored (ambiguous ID, model down, always over the timeout) keeps it unsaved, so every Edit, Write and Bash call starts a scoring run and, while the model is down, adds a decider.log line, growing load and log without limit. Anchor: ``docs/source/specs/features/decision-model.rst:76``. Design review 2 of run d356a05c (F-002).

   Unscorable entries are skipped (ambiguous, too_large, truncated, ctx, proven per-entry failures) with back-off; residual recovery gaps THREAT-SDD-SKILLS-084/085, follow-up llm-dsl-qy314.

.. threat:: Delimiter breakout and unspecified handling of flagged entries
   :id: THREAT-SDD-SKILLS-069
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T16:21:11Z answer="Add requirements (Recommended)"; run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Confirm all 8 (Recommended)"
   :stride: T
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Use a random per-call delimiter (or reject/escape delimiter sequences) and flag entries containing one; exclude flagged entries from phase-2 counts or show both with and without them; tests for delimiter breakout.
   :links: REQ-DECISION-MODEL-006, REQ-DECISION-MODEL-007

   THREAT-SDD-SKILLS-065: fixed delimiter strings with no rule for text containing the closing delimiter let agent-written text end the data block early; the flag heuristic is readable plugin code the agent can avoid; and whether flagged entries count toward the phase-2 rule is unspecified. Anchor: ``docs/source/specs/features/decision-model.rst:169``. Design review 2 of run d356a05c (F-003).

   Evidence (post review 1, run d356a05c): mitigation ``scripts/wow_decider.py:163``; covering test ``tests/test_wow_decider.py::test_state_delimiter_differs_between_entries``; sabotage in a throwaway worktree made it fail; real tree clean.

.. threat:: Port and token may come from different sources
   :id: THREAT-SDD-SKILLS-070
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T17:11:17Z answer="Note + implement fixes (Recommended)"
   :stride: S/I
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Read WOW_DECIDER_PORT from the same source as the token (both env or both .env); refuse a git-tracked .env; test token-from-env plus port-from-repo-.env sends nothing.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-008

   WOW_DECIDER_PORT 'next to the token (same env or .env)' does not require the same source as the token: with a global WOW_DECIDER_TOKEN, a cloned repo shipping a .env with only the port plus a matching decider.json passes, sending the token to a repo-chosen port (THREAT-SDD-SKILLS-067 remains). Anchor: ``docs/source/specs/features/decision-model.rst:154``. Design review 3 of run d356a05c (F-001).

.. threat:: Agent can keep chosen entries unscored
   :id: THREAT-SDD-SKILLS-071
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-19T17:11:17Z answer="Note + implement fixes (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: evaluate reports per (model, device, prompt_version) how many reviewed entries were skipped or never scored and how many of those were corrected; treat a back-off timestamp in the future or older than 10 minutes as expired; Edit/Write deny proposals for hook state.
   :links: REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-007, REQ-DECISION-MODEL-009

   The skip and back-off paths let the scored agent keep chosen entries unscored (an entry over the size limit is skipped; a future back-off timestamp in hook state), so they drop out of evaluate and bias the phase-2 numbers without trace. Anchor: ``docs/source/specs/features/decision-model.rst:76``. Design review 3 of run d356a05c (F-002).

.. threat:: Agent-editable device label splits evaluation series
   :id: THREAT-SDD-SKILLS-072
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T09:23:19Z answer="Note + implement fixes (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Add decider.json to the Edit/Write deny proposals; record a hash of the effective decider.json in each score line; evaluate reports any backend/device_label/model change in the reviewed period; prefer a server-reported device over config.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-007, REQ-DECISION-MODEL-008, REQ-DECISION-MODEL-009

   For the llama profile the recorded device is the free-text device_label from agent-editable decider.json (not in the deny list); since evaluate groups by (model, device, prompt_version), relabelling can split series below the 30-correction threshold or choose which series counts, weakening THREAT-SDD-SKILLS-062. Anchor: ``docs/source/specs/features/decision-model.rst:151``. Design review 4 of run d356a05c (F-001).

.. threat:: Unverified model file and alias-only model identity
   :id: THREAT-SDD-SKILLS-073
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T09:23:19Z answer="Note + implement fixes (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Pin the GGUF sha256 in the Dockerfile and verify at build; expose GGUF hash and image digest (alias or image labels), record them in every score line and group evaluate by them.
   :links: REQ-DECISION-MODEL-007, REQ-DECISION-MODEL-010

   The GGUF is copied without an integrity check and the recorded model id is only the --alias label, so rebuilding with a different GGUF or base image under the same alias mixes different models into one evaluation series silently. Anchor: ``docs/source/specs/features/decision-model.rst:294``. Design review 4 of run d356a05c (F-002).

.. threat:: Decision container keeps outbound network access
   :id: THREAT-SDD-SKILLS-074
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T09:23:19Z answer="Note + implement fixes (Recommended)"
   :stride: I
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Block container egress (host firewall rule for its bridge or a no-egress network design), state it in REQ-010 acceptance, and test that an outbound connection from inside the container fails.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-010

   'Offline' only disables model downloads; with default compose networking the container keeps outbound network access while holding private decision, brief and rule text, so a compromised or changed image could exfiltrate it, breaking REQ-005 for the new profile. Anchor: ``docs/source/specs/features/decision-model.rst:298``. Design review 4 of run d356a05c (F-003).

.. threat:: Container key in a decider/.env outside git-ignore
   :id: THREAT-SDD-SKILLS-075
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T09:23:19Z answer="Note + implement fixes (Recommended)"
   :stride: I
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Git-ignore decider/.env and fail a publish check if present; pass the key via a compose secret or an env_file outside the plugin tree; extend deny proposals to decider/.env.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-010

   compose reads .env from its own project directory (the plugin's decider/), so an operator's decider/.env falls outside the git-ignore rules and could be committed or published with the plugin; the key also appears in docker inspect and compose config output, weakening THREAT-SDD-SKILLS-061. Anchor: ``docs/source/specs/features/decision-model.rst:297``. Design review 4 of run d356a05c (F-004).

.. threat:: Context limit lets long entries evade scoring or get truncated
   :id: THREAT-SDD-SKILLS-076
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T09:23:19Z answer="Note + implement fixes (Recommended)"
   :stride: T/D
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Derive and check max_input_chars against the configured context with a margin at load; treat server-side truncation (prompt tokens at or above n_ctx) as a failure; evaluate counts skipped over-limit entries per series.
   :links: REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-006, REQ-DECISION-MODEL-010

   With the context cut to 4,096 tokens but max_input_chars set separately, an agent-written entry long enough is skipped as over-limit (scoring evasion), and if the server truncates the prompt instead of rejecting it the delimiters or questions could be lost with no cut recorded. Anchor: ``docs/source/specs/features/decision-model.rst:190``. Design review 4 of run d356a05c (F-005).

.. threat:: Unpinned fallback build and unhardened container
   :id: THREAT-SDD-SKILLS-077
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T09:23:19Z answer="Note + implement fixes (Recommended)"
   :stride: T/E
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Pin the fallback to a reviewed source commit and base-image digests; run non-root with cap_drop ALL, no-new-privileges and a read-only root filesystem; changes to decider/ digests or Dockerfile need operator review.
   :links: REQ-DECISION-MODEL-010

   The fallback build uses unpinned local llama.cpp source and unpinned base images, skipping REQ-010's pinning, and no container hardening (user, capabilities, read-only filesystem) is specified despite GPU device access. Anchor: ``docs/source/specs/adrs/adr-007-local-sycl-decision-container.rst:41``. Design review 4 of run d356a05c (F-006).

.. threat:: Duplicate IDs remove entries from evaluation counts
   :id: THREAT-SDD-SKILLS-078
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Fix all in one round (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Count ambiguous reviewed entries per group in evaluate (with how many were corrected) like skipped entries, and report ambiguous IDs in decisions.md on their own line.
   :links: REQ-DECISION-MODEL-001, REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-007

   THREAT-SDD-SKILLS-071/066: entries sharing an ID are both skipped as ambiguous_id, and evaluate drops them from the reviewed set and from the 'skipped or never scored' and corrected counts, so adding a duplicate ID lets the agent silently remove chosen risky entries from the phase-2 numbers. Anchor: ``scripts/wow_decider.py:717``. Post-implementation review 1 of run d356a05c (F-001).

   Evidence (post review, run d356a05c): ``scripts/wow_decider.py:745-748`` counts and prints ambiguous reviewed entries; tests in ``tests/test_wow_decider_postfix.py``; sabotage (amb = [], report disabled) made 4 tests fail; real tree clean.

.. threat:: Scorer and log checker derive IDs differently
   :id: THREAT-SDD-SKILLS-079
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Fix round 2 (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Use one shared ID derivation function in scorer and checker, and test an ID-less entry following a written ID on the same date.
   :links: REQ-DECISION-MODEL-001

   THREAT-SDD-SKILLS-066: the scorer derives a missing ID from same-date position while the log checker uses highest NN + 1, so the two disagree (e.g. -05, none, -02 passes the checker but the scorer marks two entries ambiguous, and the reverse fails the checker while the scorer sees no clash). Anchor: ``scripts/wow_decider.py:100``. Post-implementation review 1 of run d356a05c (F-002).

   Evidence (post review, run d356a05c, fix rounds 1-2): shared ``derive_ids``/``id_field``/``split_entries`` in ``scripts/wow_decider.py:102``, used by scorer and log checker; sabotage (id_field returns None) made 27 tests fail in ``tests/test_wow_decider_postfix2.py`` and ``tests/test_ways_of_working_log.py``. Free-form IDs are accepted by the scorer but rejected by the checker for new entries, so committed logs cannot hold them.

.. threat:: Token in the agent's environment allows direct model probing
   :id: THREAT-SDD-SKILLS-080
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Note + follow-up issues (Recommended)"
   :stride: I/T
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Recommend a user-level token file outside the project and the agent's environment, read only by the scorer; state in the skill that an env-var token is readable by the agent; propose deny patterns for env/printenv where feasible.
   :links: REQ-DECISION-MODEL-005, REQ-DECISION-MODEL-004

   THREAT-SDD-SKILLS-061: the docs recommend WOW_DECIDER_TOKEN in the operator's environment, which the agent's Bash inherits and can read via env/printenv (deny proposals cover only .env files); with the token the agent can call /v1/systemone directly and iterate wording to lower would_correct, undermining THREAT-065. Anchor: ``README.md:60``. Post-implementation review 1 of run d356a05c (F-003).

   README now recommends the project-root .env and warns that an env-var token is readable by the agent (b54b371); the skill half is follow-up llm-dsl-oktt1.

.. threat:: Second context-window failure stalls later entries
   :id: THREAT-SDD-SKILLS-081
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Note + follow-up, close (Recommended)"
   :stride: D/T
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: On a second http_ctx, skip the entry (reason ctx, recorded and logged once) and continue with the next entry.
   :links: REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-006

   THREAT-SDD-SKILLS-068/076: a second http_ctx failure on the context-window retry is not caught, so it fails the whole run with back-off without saving last_hash; every later run fails on the same entry first and pending entries after it are never scored. Anchor: ``scripts/wow_decider.py:544``. Post-implementation review 1 of run d356a05c (F-004).

   Fix rounds 1-3 (run d356a05c): second context failure skipped; per-entry failures charged only with proof the server can score (sabotage made 6 tests fail). Residuals THREAT-SDD-SKILLS-084/085, follow-up llm-dsl-qy314.

.. threat:: Device-label changes split series unflagged
   :id: THREAT-SDD-SKILLS-082
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Fix all in one round (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Key the change report by model and prompt_version only, listing each device_label, backend or cfg change with line number, and warn when reviewed entries span more than one device label.
   :links: REQ-DECISION-MODEL-007, REQ-DECISION-MODEL-009

   THREAT-SDD-SKILLS-072: groups and the series-change report are both keyed by device, so a device_label change starts a new series reported as 'no change' and never shown; relabelling can still split corrections below the 30 threshold unflagged. Anchor: ``scripts/wow_decider.py:730``. Post-implementation review 1 of run d356a05c (F-005).

   Evidence (post review, run d356a05c): ``scripts/wow_decider.py:866-884`` reports device_label/backend/cfg changes per (model, prompt_version) and warns on several device labels; sabotage (warning removed) made the device test in ``tests/test_wow_decider_postfix.py`` fail.

.. threat:: Overridable container pins; model provenance not recorded
   :id: THREAT-SDD-SKILLS-083
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T12:19:06Z answer="Note + follow-up issues (Recommended)"
   :stride: T/R
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Hardcode the pins or derive the alias from MODEL_SHA256; verify the base id in the build or a wrapper script; expose image id and GGUF sha, record them per score line and group evaluate by them.
   :links: REQ-DECISION-MODEL-010, REQ-DECISION-MODEL-007

   THREAT-SDD-SKILLS-073/077: FROM uses a mutable local tag and BASE_ID is only a label; MODEL_FILE/MODEL_SHA256 are overridable build args while the alias kev-4b-7c2ebed9 is fixed, so a different base or GGUF can be served under the same model id, and no image id or GGUF hash is recorded in score lines. Anchor: ``decider/Dockerfile:12``. Post-implementation review 1 of run d356a05c (F-006).

.. threat:: Timing-out head entry starves later entries
   :id: THREAT-SDD-SKILLS-084
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Note + follow-up, close (Recommended)"
   :stride: D
   :c4_scope: decision_scorer
   :severity: med
   :mitigation: Cap each request at its per-entry share of the budget (min(timeout_s, per_entry_s plus slack)) or try previously failed entries after fresh ones; test that a later pending entry is scored when the head entry times out.
   :links: REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-006

   Residual of THREAT-SDD-SKILLS-081 after fix round 3: left() gives the first entry the whole remaining run budget (up to timeout_s), so a head entry that keeps timing out can exhaust the budget before a later entry proves the server; the run raises run-level and in file order this repeats every run, so later entries are never scored. Anchor: ``scripts/wow_decider.py:557``. Post-implementation review 1, fix round 3 re-review, run d356a05c. Follow-up llm-dsl-qy314.

.. threat:: Entry-failure counts reset too eagerly
   :id: THREAT-SDD-SKILLS-085
   :status: noted
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T13:56:21Z answer="Note + follow-up, close (Recommended)"
   :stride: D
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Reset only counts of entries whose failure in the faulting run was not proven to be their own, or keep counts across an unproven single-entry fault; otherwise document the 3-consecutive-proven-failures requirement.
   :links: REQ-DECISION-MODEL-002, REQ-DECISION-MODEL-006

   Residual of THREAT-SDD-SKILLS-081: entry_fails is cleared on every run-level fault, so an entry charged once becomes the only pending entry next run, raises run-level and resets its count; the 3-strike skip is rarely reached and each hook run adds a failing request and a 600 s back-off that delays new entries. Anchor: ``scripts/wow_decider.py:675``. Post-implementation review 1, fix round 3 re-review, run d356a05c. Follow-up llm-dsl-qy314.

.. threat:: DNS from the internal network on old Docker engines
   :id: THREAT-SDD-SKILLS-086
   :status: mitigated
   :decided_by: operator
   :run: d356a05c
   :decisions: run=d356a05c decided_by=operator at=2026-12-20T17:12:35Z answer="Add README check, mark mitigated (Recommended)"
   :stride: I
   :c4_scope: decision_scorer
   :severity: low
   :mitigation: Document a minimum Docker Engine version (26+) or set dns to an unroutable resolver for wow-decider, and add an external-name DNS check to the README verification.
   :links: REQ-DECISION-MODEL-010, REQ-DECISION-MODEL-005

   The internal: true network blocks routed TCP/UDP but the model container still reaches Docker's embedded DNS at 127.0.0.11; Docker engines older than v26 forward external lookups from internal networks to the host resolver, leaving a DNS-based outbound channel, and the README section 7 check only tests TCP to 1.1.1.1. Anchor: ``decider/compose.yaml:41``. Post-implementation review 2 of run d356a05c (F-001). Verified on the operator's host: Docker Engine 29.1.3; example.com does not resolve inside wow-decider.

   Evidence (post review 2, run d356a05c): ``decider/README.md`` section 7 requires Docker Engine 26+ and checks external DNS from wow-decider; tests ``tests/test_decision_model_wiring.py::test_decider_readme_requires_docker_26_and_checks_external_dns`` with a negative control; on the operator's host (Engine 29.1.3) the check prints ``blocked`` and ``dns blocked``.
