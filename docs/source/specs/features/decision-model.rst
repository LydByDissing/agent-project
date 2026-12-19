Decision Model — Second Opinion on Logged Decisions (Phase 1: Record Only)
==========================================================================

.. feat:: Decision Model — record-only scoring of logged decisions
   :id: FEAT-DECISION-MODEL
   :status: approved

   A locally hosted decision model gives a second opinion on the choices the
   agent logs in ``docs/ways-of-working/decisions.md`` (FEAT-WAYS-OF-WORKING),
   so the operator's review time can later go to the choices they are most
   likely to disagree with. Phase 1 only records: each new entry is scored
   in the background, the score is stored outside git, and nobody sees it
   before the entry is reviewed. An evaluation command then compares three
   rankings of the reviewed entries by how likely the operator is to correct
   them: the agent's own confidence, a small general local LLM, and the
   decision model.

   Phase 2 (the model orders decisions in ``review``) starts only when the
   decision model passes the evaluation. Phase 3 (the model may move a choice
   to Stop or flag it as outside the brief) needs phase 2 to work and the
   operator's approval. Both are out of scope here; phase 1 records enough to
   allow them. The model may only ever make the skill stricter, never looser.

   The model is Unsloth Studio's SystemOne decision API on the operator's
   machine (ADR-006). The scorer does not care whether it runs on the Intel
   Arc GPU, the CPU or another backend; it records ``model`` and ``device``.

   Not in scope: answering questions for the operator, approving commands,
   deciding whether work is done, training or fine-tuning a model, and
   starting or downloading models.

Requirements
------------

.. req:: Decision entries carry an ID and the rule used
   :id: REQ-DECISION-MODEL-001
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: Scores, reviews and evaluation must refer to one entry
       unambiguously, and the scorer sends only the rules that apply.
   :acceptance: Given the ways-of-working skill, every new decisions.md
       entry has ``- ID: <YYYY-MM-DD>-<NN>`` (NN counts entries of that date,
       from 01) and ``- Rule used: <rule heading from rules.md>|none``.
       ``Zone`` stays ``decide|stop`` and ``Confidence`` stays. Entries
       written before this change are never edited: the scorer derives their
       ID from date and position. The decision-log checker accepts both forms.
   :non_goal: Does not rename zones or remove the agent's confidence.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall give each decision entry a stable ID and name the rule
   it applied, without rewriting existing entries.

.. req:: Each new or edited entry is scored once per version, in the background
   :id: REQ-DECISION-MODEL-002
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: Scores must exist before the operator reviews, for every
       entry, without anyone remembering to run anything.
   :acceptance: Given a project with ``docs/ways-of-working/decider.json``,
       when decisions.md changes (Edit, Write or Bash), an async plugin hook
       runs ``scripts/wow_decider.py hook``. It scores every entry whose
       content hash has no score yet, and appends one line per entry to
       ``docs/ways-of-working/scores.jsonl``: entry ID, content hash, time,
       model, device, prompt version, the three answers with probabilities,
       latency, and whether input was cut. An entry edited before review is
       scored again; both lines are kept. ``wow_decider.py score`` (catch-up)
       scores any entry that was missed. Entries already reviewed
       (``Reviewed`` not ``pending``) are not scored.
   :non_goal: Does not score Free-zone actions or anything outside
       decisions.md.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall score each pending decision entry, per content version,
   in the background, and keep every score.

.. req:: Scoring never blocks, delays or changes work
   :id: REQ-DECISION-MODEL-003
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: A second opinion that slows or breaks work costs more than
       it gives. A failed score must leave the skill exactly as it is today.
   :acceptance: Given the hook, it is declared ``"async": true`` with a
       short ``timeout``, always exits 0, writes nothing to stdout or stderr,
       and returns no ``systemMessage`` or ``additionalContext``. Given a
       project without decider.json, it exits at once. When the model is down
       (``GET /api/health`` not 200, no token, connection refused, HTTP error
       or timeout), the scorer logs one line to
       ``docs/ways-of-working/decider.log`` and stops; no score line is
       written. ``review`` mentions failures in one line (count since the
       brief started) and nothing else about scoring.
   :non_goal: Does not retry in the background or queue work; the catch-up
       command covers misses.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall keep every scoring failure silent to the agent and the
   work, and visible to the operator only as one line in the handover.

.. req:: Scores stay hidden until the entry is reviewed
   :id: REQ-DECISION-MODEL-004
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: A score seen before review would steer the agent or the
       operator and spoil the evaluation.
   :acceptance: Given the skill, ``work`` and ``review`` never read
       scores.jsonl, and the skill says so. The scorer never prints answers;
       its only output is the log line on failure and a count summary for
       the catch-up command. The evaluation command uses only entries whose
       ``Reviewed`` is ``agreed`` or ``corrected``. In phase 1, ``review``
       lists decisions in the order they were made. The guardrails
       Enforcement proposal adds ``deny`` for ``Read`` of scores.jsonl.
   :non_goal: Does not encrypt scores; the operator may read them.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall keep scores out of sight of the agent and the operator
   until the entry they score has been reviewed.

.. req:: No data leaves the machine
   :id: REQ-DECISION-MODEL-005
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: Decision entries, briefs and rules may describe private
       work. The operator requires that nothing reaches an outside service
       because of this feature.
   :acceptance: Given decider.json, the scorer refuses any URL whose host
       is not ``127.0.0.1``, ``localhost`` or ``::1`` (it logs the refusal
       and does nothing). It ignores proxy environment variables. The token
       is read from the environment variable ``WOW_DECIDER_TOKEN`` or from
       ``.env`` in the project root, is never logged or written, and
       ``.env``, scores.jsonl and decider.log are git-ignored. Secret-looking
       values in the payload are replaced by ``[redacted]`` before sending.
       Scoring works with no network connection other than loopback.
   :non_goal: Does not audit Unsloth Studio itself.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall send scoring data only to a loopback address and keep
   the token and scores out of git.

.. req:: Fixed questions and a bounded, untrusted payload
   :id: REQ-DECISION-MODEL-006
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: The entry text is written by the agent and may be wrong or
       hostile; it must not change what is asked. The model's input window is
       small. The agent's confidence must not leak into the second opinion.
   :acceptance: Given an entry, the payload ``state`` holds, as data: the
       entry without its ``Confidence`` and ``Reviewed`` lines; Goal, Not in
       scope and When in doubt from the brief it names (if found); the zone
       definitions including the project's Stop list from rules.md; and only
       the rule named in ``Rule used`` (with its ✅/❌ lines), or none. The
       questions come from code, versioned by ``prompt_version``: zone
       (choice: free, log, stop, cannot_tell), would_correct (noul), in_brief
       (choice: yes, no, cannot_tell). When the payload exceeds
       ``max_input_chars``, the rule is cut first, then the brief parts,
       never the entry; the cut is recorded. Identical input gives identical
       answers (model called deterministically, answers rounded to 3 decimals).
   :non_goal: Does not tune prompts per model.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall ask the same three questions for every entry and treat
   all entry, brief and rule text as data.

.. req:: One command compares three rankings
   :id: REQ-DECISION-MODEL-007
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: The decision model is only worth keeping if it finds the
       operator's corrections better than simpler signals. Overall accuracy
       hides this when most choices are agreed.
   :acceptance: Given ``wow_decider.py evaluate``, it ranks reviewed
       entries (``agreed`` or ``corrected`` only) three ways by likelihood of
       correction: the agent's Confidence (low before medium before high),
       the baseline LLM (local Qwen3-0.6B through Unsloth Studio, asked the
       would_correct question on the same stored input; reported as "not
       run" if the model is not loaded — loading it is a Stop action), and
       the decision model's would_correct probability. For each it reports
       how many corrections fall in the top 20%, as count and percent. Only
       scores made before the entry was reviewed count (review time from the
       git commit that changed its ``Reviewed`` field). Results are grouped
       by (model, device, prompt_version); versions are never mixed. It says
       "too little data" below 30 corrections, and states the phase-2 rule:
       the decision model places at least half of the corrections in its top
       20% and finds at least 5 more than the best alternative.
   :non_goal: Does not move to phase 2 by itself.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall compare the three rankings fairly, per model version,
   with counts and percentages.

.. req:: Opt-in plugin hook and one config file
   :id: REQ-DECISION-MODEL-008
   :links: FEAT-DECISION-MODEL
   :status: approved
   :rationale: The plugin is shared; projects without a decision model must
       be unaffected. The model will likely change, so its address and
       settings live in one place.
   :acceptance: Given ``hooks/hooks.json``, it adds one PostToolUse entry
       with matcher ``Edit|Write|Bash`` running
       ``python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wow_decider.py" hook`` with
       ``"async": true`` and ``"timeout": 30``. The hook acts only when
       ``$CLAUDE_PROJECT_DIR/docs/ways-of-working/decider.json`` exists and the
       hash of decisions.md differs from the last one it saw. decider.json
       holds ``url``, ``health_url``, ``settings_url``, ``model``,
       ``timeout_s``, ``max_input_chars`` and ``prompt_version``. The plugin
       version is bumped by a minor version.
   :non_goal: Does not change Claude Code settings or permissions.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall score only in projects that opted in, configured from
   one file.
