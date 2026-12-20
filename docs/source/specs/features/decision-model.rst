Decision Model — Second Opinion on Logged Decisions (Phase 1: Record Only)
==========================================================================

.. feat:: Decision Model — record-only scoring of logged decisions
   :id: FEAT-DECISION-MODEL
   :status: implemented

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

   The model is served by a local container that runs current llama.cpp
   with Intel's SYCL backend and has the decision model baked in (ADR-007).
   llama.cpp's server answers the same SystemOne decision API that Unsloth
   Studio exposes, so Studio stays usable as a second backend profile
   (ADR-006). The scorer records ``model`` and ``device`` for every score.

   Not in scope: answering questions for the operator, approving commands,
   deciding whether work is done, training or fine-tuning a model, and
   starting or downloading models.

Requirements
------------

.. req:: Decision entries carry an ID and the rule used
   :id: REQ-DECISION-MODEL-001
   :links: FEAT-DECISION-MODEL
   :status: implemented
   :rationale: Scores, reviews and evaluation must refer to one entry
       unambiguously, and the scorer sends only the rules that apply.
   :acceptance: Given the ways-of-working skill, every new decisions.md
       entry has ``- ID: <YYYY-MM-DD>-<NN>`` (NN counts entries of that date,
       from 01) and ``- Rule used: <rule heading from rules.md>|none``.
       ``Zone`` stays ``decide|stop`` and ``Confidence`` stays. Entries
       written before this change are never edited: the scorer derives their
       ID from date and position. A new ID is the highest NN already used
       for that date (written or derived) plus one. The decision-log checker
       accepts both forms and fails on a duplicate ID or one that clashes
       with a derived ID; the scorer keys scores on ID plus content hash and
       skips an ambiguous ID, logging it (THREAT-SDD-SKILLS-066).
   :non_goal: Does not rename zones or remove the agent's confidence.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall give each decision entry a stable ID and name the rule
   it applied, without rewriting existing entries.

.. req:: Each new or edited entry is scored once per version, in the background
   :id: REQ-DECISION-MODEL-002
   :links: FEAT-DECISION-MODEL
   :status: implemented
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
       (``Reviewed`` not ``pending``) are not scored. A run takes an exclusive
       non-blocking lock and exits if it is held, works within a time budget
       of ``base_s`` plus ``per_entry_s`` per pending entry, capped at
       ``max_run_s`` (below the hook's timeout), and starts no new entry once
       the budget is spent,
       writes each line with a single append, and saves the last-seen hash
       once every pending entry is scored or recorded as skipped (ambiguous
       ID, over the size limit after cutting) (THREAT-SDD-SKILLS-064, 068).
       After a failure it backs off for 10 minutes (state timestamp; the
       catch-up command ignores the back-off), and it logs at most one line
       per failure kind per decisions.md hash.
   :non_goal: Does not score Free-zone actions or anything outside
       decisions.md.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall score each pending decision entry, per content version,
   in the background, and keep every score.

.. req:: Scoring never blocks, delays or changes work
   :id: REQ-DECISION-MODEL-003
   :links: FEAT-DECISION-MODEL
   :status: implemented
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
   :status: implemented
   :rationale: A score seen before review would steer the agent or the
       operator and spoil the evaluation.
   :acceptance: Given the skill, ``work`` and ``review`` never read
       scores.jsonl, and the skill says so. The scorer never prints answers;
       its only output is the log line on failure and a count summary for
       the catch-up command. The evaluation command uses only entries whose
       ``Reviewed`` is ``agreed`` or ``corrected``. In phase 1, ``review``
       lists decisions in the order they were made. The guardrails
       Enforcement proposal adds ``deny`` rules for ``Read``, ``Grep`` and
       Bash commands that read or write scores.jsonl, decider.log, the hook
       state and ``.env``; the skill says these rules are partial, because
       Bash rules match command text only (THREAT-SDD-SKILLS-061, 063).
   :non_goal: Does not encrypt scores; the operator may read them.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall keep scores out of sight of the agent and the operator
   until the entry they score has been reviewed.

.. req:: No data leaves the machine
   :id: REQ-DECISION-MODEL-005
   :links: FEAT-DECISION-MODEL
   :status: implemented
   :rationale: Decision entries, briefs and rules may describe private
       work. The operator requires that nothing reaches an outside service
       because of this feature.
   :acceptance: Given decider.json, it sets only ``backend``, ``host`` and
       ``port``; the paths are fixed in code per backend profile
       (THREAT-SDD-SKILLS-059): ``llama`` uses ``POST /v1/systemone`` and
       ``GET /health``, and takes the model id and the ``decisions`` output
       modality from ``GET /v1/models``; ``studio`` uses ``POST
       /v1/systemone``, ``GET /api/health`` and only ``loaded_device`` from
       ``GET /api/settings/systemone``. For ``llama`` the device recorded is
       ``device_label`` from decider.json. The host must be the literal ``127.0.0.1`` or
       ``::1``; the scheme is ``http``; userinfo is rejected; redirects are
       never followed (any 3xx is a failure); the connection goes to exactly
       the checked host and port (THREAT-SDD-SKILLS-060). Any other value is
       logged and nothing is sent. It ignores proxy environment variables. The
       token is read from the environment variable ``WOW_DECIDER_TOKEN`` or
       from ``.env`` in the project root, parsing only that one key and never
       sourcing the file (THREAT-SDD-SKILLS-061). The token is bound to an
       operator-owned port: ``WOW_DECIDER_PORT`` sits next to the token (same
       env or ``.env``), and the scorer sends nothing when decider.json's port
       differs from it or it is missing (THREAT-SDD-SKILLS-067). The token is
       never logged or written,
       and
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
   :status: implemented
   :rationale: The entry text is written by the agent and may be wrong or
       hostile; it must not change what is asked. The model's input window is
       small. The agent's confidence must not leak into the second opinion.
   :acceptance: Given an entry, the payload ``state`` holds, between
       delimiters derived from a hash of the payload itself (so an entry
       cannot contain its own delimiter, and repeated runs send identical
       input), as data: the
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
       Entries whose entry, brief or rule text contains instruction-like
       phrases (addressed to the model, claiming approval, or asking for an
       answer), or any text containing a delimiter-like sequence, are marked
       ``flagged`` in the score line. ``evaluate`` reports the phase-2 numbers
       both with and without flagged entries, and the phase-2 rule must hold
       for both (THREAT-SDD-SKILLS-065, 069).
   :non_goal: Does not tune prompts per model.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall ask the same three questions for every entry and treat
   all entry, brief and rule text as data.

.. req:: One command compares three rankings
   :id: REQ-DECISION-MODEL-007
   :links: FEAT-DECISION-MODEL
   :status: implemented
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
   :status: implemented
   :rationale: The plugin is shared; projects without a decision model must
       be unaffected. The model will likely change, so its address and
       settings live in one place.
   :acceptance: Given ``hooks/hooks.json``, it adds one PostToolUse entry
       with matcher ``Edit|Write|Bash`` running
       ``python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wow_decider.py" hook`` with
       ``"async": true`` and ``"timeout": 300``; the scorer's own budget
       (REQ-002) decides how long a run takes. The hook acts only when
       ``$CLAUDE_PROJECT_DIR/docs/ways-of-working/decider.json`` exists and the
       hash of decisions.md differs from the last one it saw. decider.json
       holds ``backend`` (``llama`` or ``studio``), ``host``, ``port``,
       ``model`` (``default`` uses the model the server has loaded),
       ``device_label``, ``timeout_s``, ``base_s``, ``per_entry_s``,
       ``max_run_s``, ``max_input_chars`` and ``prompt_version`` (no URLs
       or paths). The plugin
       version is bumped by a minor version.
   :non_goal: Does not change Claude Code settings or permissions.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall score only in projects that opted in, configured from
   one file.

.. req:: Scores and review times cannot be quietly changed
   :id: REQ-DECISION-MODEL-009
   :links: FEAT-DECISION-MODEL
   :status: implemented
   :rationale: The scored agent can write project files and set commit
       dates. If it could add, remove or back-date score lines, the evaluation
       that decides phase 2 would be worthless (THREAT-SDD-SKILLS-062).
   :acceptance: Given scores.jsonl, each line carries ``prev`` (the sha256
       of the previous line, or ``genesis``) and ``evaluate`` verifies the
       chain and reports a break with its line number, using only lines
       before it. A score counts only if its entry content hash matches a
       version of the entry committed before the commit that changed the
       entry's ``Reviewed`` field, the score's time is earlier than that
       review commit, and score times are non-decreasing; other lines
       are reported and left out. The guardrails proposal denies ``Edit`` and
       ``Write`` of the score files.
   :non_goal: Does not sign scores; a determined local attacker can
       rewrite the whole chain, which ``evaluate`` cannot detect.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall detect removed, inserted, reordered or back-dated score
   lines and leave them out of the evaluation.

.. req:: A local container serves the decision model on the GPU
   :id: REQ-DECISION-MODEL-010
   :links: FEAT-DECISION-MODEL
   :status: implemented
   :rationale: Unsloth Studio can only run GGUF decision models through
       llama.cpp on Vulkan or the CPU on this machine. Vulkan lost the GPU
       device repeatedly and took 20 to 40 s per entry; the CPU path crashed
       the machine. llama.cpp's SYCL backend is Intel's native path and its
       server already answers the SystemOne decision API.
   :acceptance: Given ``decider/`` in the plugin: a ``Dockerfile`` that
       starts ``FROM`` the operator's SYCL image, built from current
       llama.cpp with Intel's recipe (``.devops/intel.Dockerfile``,
       ``GGML_SYCL_F16=ON``) and pinned by image id, and copies in the
       decision GGUF from the operator's existing download, checked against
       its sha256 (never fetched by the build); and a ``compose.yaml``
       following Intel's guide: ``init``, only the GPU's render node and card
       device, ``ONEAPI_DEVICE_SELECTOR=level_zero:0``,
       ``ZES_ENABLE_SYSMAN=1``, published only on ``127.0.0.1:9931``,
       ``LLAMA_API_KEY`` from the operator's ``WOW_DECIDER_TOKEN`` (ASCII),
       no outbound network (the model container is only on an
       ``internal: true`` Docker network; a pinned, hardened ``nginx`` proxy
       is the only container that publishes ``127.0.0.1:9931``), offline,
       restart unless stopped, and
       ``llama-server`` with ``--alias``, ``-ngl 99 --split-mode none
       --main-gpu 0``, ``--parallel 1``, flash attention, and context, batch
       and ubatch all equal (default 4,096: a decision model reads the whole
       payload in one ubatch). ``GET /v1/models``
       lists the model with a ``decisions`` output modality. On the dry-run
       fixture, two full runs give identical answers, every entry is scored
       with no 503 or device loss, and the median time per entry is under
       10 s. The operator builds and starts the container; nothing in the
       plugin starts it.
   :non_goal: Does not manage GPU memory for other programs, and does not
       replace Unsloth Studio for anything else.
   :c4_component: decision_scorer
   :c4_container: sdd_skills

   The system shall provide a pinned, offline, loopback-only container that
   serves the decision model through llama.cpp SYCL on the operator's GPU.

