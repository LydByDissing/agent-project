# Decision log

Append-only. Only the Reviewed: and Status: fields of an entry change.

### 2026-12-19 Convert return-value tests
- Chose: rename each returning `test_x` in tests/test_validation.py to `check_x` (still returns bool), add `def test_x(): assert check_x()`, and have `main()` call `check_x`
- Instead of: asserting inside `test_x` and catching AssertionError in `main()`
- Why: keeps the standalone runner's PASS/FAIL summary and exit code unchanged; smallest change that satisfies the brief's "When in doubt"
- Confidence: medium
- To undo: revert the commit on chore/pytest-return-warnings (one file)
- Zone: decide
- Reviewed: agreed ("Agree")
- Brief: docs/ways-of-working/briefs/2026-12-19-pytest-return-warnings.md

### 2026-12-19 AC6 schema resilience fails for real
- Chose: queued as open question Q1; test left failing, not weakened
- Instead of: fixing src/dsl_parser.py or the harness fixture
- Why: outside the brief ("Not in scope: rewriting the validation PoC"); fixing it changes product code
- Confidence: high
- To undo: n/a (no change made)
- Zone: stop
- Status: closed
- Reviewed: agreed ("xfail + bd issue (Recommended)")
- Brief: docs/ways-of-working/briefs/2026-12-19-pytest-return-warnings.md

### 2026-12-19 Make return-value warnings an error
- Chose: queued as open question Q2
- Instead of: editing pytest.ini filterwarnings
- Why: pytest.ini is in the protected set (rules.md Zones: Stop)
- Confidence: high
- To undo: n/a (no change made)
- Zone: stop
- Status: closed
- Reviewed: agreed ("Approve (Recommended)")
- Brief: docs/ways-of-working/briefs/2026-12-19-pytest-return-warnings.md

### 2026-12-19 Release test allows patch bumps
- ID: 2026-12-19-07
- Chose: tests/test_ways_of_working_release.py checks "same major, version greater than main" instead of "minor greater than main"
- Instead of: a minor bump (2.6.0) for a bug fix
- Why: the minor-bump assertion was for the release that introduced ways-of-working (REQ-WAYS-OF-WORKING-008, merged); it would block every patch release; the general bump rule still holds
- Confidence: medium
- To undo: restore the two assertion lines
- Zone: decide
- Rule used: Bump the plugin version with every behaviour change
- Reviewed: pending
- Brief: fix/reviews-protected-escape (operator: "Separate fix first")

### 2026-12-19 Decision model backend wiring
- ID: 2026-12-19-04
- Chose: Unsloth Studio SystemOne over loopback HTTP with a token from WOW_DECIDER_TOKEN or a git-ignored .env; config in docs/ways-of-working/decider.json (ADR-006)
- Instead of: an mcp_tool hook through Claude Code's MCP connection
- Why: mcp_tool hooks only template arguments from the hook input and are not documented as async, so they cannot build the payload in the background; operator offered the .env fallback
- Confidence: high
- To undo: replace ADR-006 and the client in scripts/wow_decider.py
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 Hook also matches Bash
- ID: 2026-12-19-05
- Chose: PostToolUse matcher Edit|Write|Bash; the script acts only when decisions.md's hash changed
- Instead of: Edit|Write only
- Why: entries are often appended with Bash (cat >>), which Edit|Write does not see
- Confidence: medium
- To undo: narrow the matcher in hooks/hooks.json
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 reviews.rst post record breaks the docs build
- ID: 2026-12-19-06
- Chose: queued for the operator; no edit to docs/source/security/reviews.rst or the gate script
- Instead of: escaping the stars in the committed record (changes what the gate parses; append-only) or relaxing conf.py
- Why: protected set (rules.md Zones: Stop); the security-review skill prescribes `docs/source/security/**=accepted`, which RST reads as unterminated bold, and conf.py makes warnings under security/** fatal
- Confidence: high
- To undo: n/a (no change made)
- Zone: stop
- Status: closed
- Rule used: none
- Reviewed: agreed ("Separate fix first (Recommended)")
- Brief: llm-dsl-cwpg1

### 2026-12-19 Prompt v2 for small context windows
- ID: 2026-12-19-08
- Chose: prompt_version pv2 — one-word question criteria, a compact zone summary (built-in zones + the project's Stop lines only) that can be cut after the brief, and one retry with a 40% smaller payload on a 422 context-window error (cut recorded as retry_ctx)
- Instead of: pv1 with long criteria and the full Zones section, which never fits laya-english's window
- Why: laya-english rejected every pv1 payload; operator chose the laya path first
- Confidence: medium
- To undo: revert scripts/wow_decider.py to pv1 questions and zone text; prompt_version keeps the series apart
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 Failure kinds carry the HTTP status
- ID: 2026-12-19-09
- Chose: log http_<code> and http_ctx (status only, never the response body)
- Instead of: a single "http" kind
- Why: intermittent 20 s failures (503 while loading or busy) could not be told apart
- Confidence: high
- To undo: map all HTTP errors back to "http"
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 main() merges its env argument over the process environment
- ID: 2026-12-19-10
- Chose: env = {**os.environ, **env} in wow_decider.main, passed through to load_token
- Instead of: ignoring the env argument for the token (defect found by t2) or replacing the environment entirely
- Why: fixes the defect while token and port still come from one source (the environment)
- Confidence: high
- To undo: one line in main()
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 Payload delimiter derived from the payload
- ID: 2026-12-19-11
- Chose: delimiter = first 16 hex chars of sha256 over the entry, zones, rule and brief parts
- Instead of: a random token per call (THREAT-069 mitigation as first built)
- Why: random delimiters made repeated runs give different answers (brief requires identical answers); an entry cannot contain a hash of its own text, so breakout stays infeasible
- Confidence: high
- To undo: restore secrets.token_hex(8) in wow_decider.locked
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 Device re-read after the first answer
- ID: 2026-12-19-12
- Chose: when /api/settings/systemone reports no loaded_device before the first ask (model still loading), read it again after the answer
- Instead of: recording device None, which would start a separate comparison series
- Why: the dry run recorded device None for 8 of 10 kev-4b scores
- Confidence: high
- To undo: remove two lines in wow_decider.locked
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 Wait out "model loading" 503s
- ID: 2026-12-19-13
- Chose: on 503 with error_type model_loading, wait 5 s and retry within timeout_s; other 503s still fail the run
- Instead of: failing the run on the first 503
- Why: Studio unloads an idle decision model, so the first call of a run usually finds it loading
- Confidence: medium
- To undo: remove the retry loop in Client.ask
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-19 Scorer uses the model loaded in Studio's Decisions settings
- ID: 2026-12-19-14
- Chose: decider.json "model": "default", so requests use whatever the operator loaded in Studio's Decisions settings; the score line records the model and device that actually answered
- Instead of: naming a model per request, which made Studio load and unload models on the fly (503 churn, a stuck laya-multilingual load)
- Why: the operator reports loading through Decisions settings works reliably; the scorer must never trigger model loads (Stop)
- Confidence: high
- To undo: set "model" back to a model name in decider.json
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-20 Decision container follows the operator's Intel SYCL recipe
- ID: 2026-12-20-01
- Chose: build llama.cpp (current upstream, which serves /v1/systemone) with the operator's proven Intel guide recipe (intel.Dockerfile, GGML_SYCL_F16=ON, tag llama-cpp-sycl:decisions) and run it like intel-llama-cpp/start-chat.sh: only renderD128 and the B50's card device, -ngl 99, single GPU, ubatch 256, plus --init, the API key and 127.0.0.1:9931
- Instead of: the prebuilt ghcr.io/ggml-org/llama.cpp:server-intel image started with Studio's flags (all of /dev/dri, -ngl -1, 4096 ubatch, no --init), which hung the driver on stop
- Why: the operator ran llama.cpp SYCL reliably before only by following the Intel guide; Unsloth Studio is only needed for the API, which llama-server now serves itself
- Confidence: medium
- To undo: point decider/ back at the prebuilt image (ADR-007 text)
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-20 Truncated entries are skipped, not retried
- ID: 2026-12-20-02
- Chose: when the server reports input tokens at or above its context, record the entry as skipped (reason truncated) and log it; the run continues with the next entry
- Instead of: failing the run with back-off, which would retry the same entry forever and block the entries behind it
- Why: THREAT-SDD-SKILLS-076 needs truncation never to produce a score; evaluate counts skipped entries per series (THREAT-071), so the skip stays visible
- Confidence: medium
- To undo: raise Fail("truncated") instead of skip in wow_decider.locked
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-20 Egress verify command uses bash with a loopback control
- ID: 2026-12-20-03
- Chose: decider/README.md verify command runs under bash and first checks loopback, printing "CHECK BROKEN" if the check itself cannot work
- Instead of: `docker exec ... sh -c 'exec 3<>/dev/tcp/...'`
- Why: in the image sh is dash, which has no /dev/tcp, so the old command printed "blocked" while egress was open (found on the hardened container)
- Confidence: high
- To undo: revert the README block and the two wiring tests
- Zone: decide
- Rule used: Tests prove they can fail
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-20 GPU kernel cache kept on the sycl-cache volume
- ID: 2026-12-20-04
- Chose: XDG_CACHE_HOME=/tmp/sycl-cache in decider/compose.yaml, so Intel's neo_compiler_cache survives restarts
- Instead of: SYCL_CACHE_DIR alone, which left the cache in HOME=/tmp (tmpfs); warm starts took 169 s
- Why: measured warm restart 22 s after the change (cold 161 s)
- Confidence: high
- To undo: remove the XDG_CACHE_HOME line
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: llm-dsl-cwpg1

### 2026-12-20 Egress blocked by Docker networks, not iptables
- ID: 2026-12-20-05
- Chose: model container only on an internal: true network with no published port; a pinned, hardened nginx stream proxy (uid 101, read-only, no capabilities) on the internal and an edge network publishes 127.0.0.1:9931
- Instead of: a documented operator iptables/ip6tables DOCKER-USER rule (not persistent, IPv4/IPv6 separate, unchecked)
- Why: operator: "Use docker network and exposed ports instead. Can be handled fully by docker compose"; verified: model container gets "Network is unreachable", API answers through the proxy, 11/11 scored
- Confidence: high
- To undo: revert decider/compose.yaml and proxy.conf, restore README section 7
- Zone: decide
- Rule used: Vendor guide and known-good setup first
- Reviewed: agreed ("The iptables stuff is the wrong way around this. Use docker network and exposed ports instead. Can be handled fully by docker compose")
- Brief: llm-dsl-cwpg1

### 2026-12-26 The closing round always confirms the security record
- ID: 2026-12-26-01
- Chose: a finished /sdd run always ends with at least one operator question: accepting the security record (docs/source/security/**)
- Instead of: exempting append-only security docs from the protected set, which would allow a run with no closing question
- Why: the post gate requires it, and the brief says never to trade away the security record
- Confidence: medium
- To undo: exempt append-only additions in security_gate_lib.py and change REQ-AUTONOMOUS-SDD-009
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-autonomous-sdd.md

### 2026-12-26 Threats added as resolved need an operator decision
- ID: 2026-12-26-02
- Chose: the append-only check rejects any threat added as noted, accepted or mitigated without an operator decision, also when it supersedes another
- Instead of: leaving the gap, where only a change of an existing status was checked
- Why: REQ-AUTONOMOUS-SDD-008; an unattended agent could otherwise accept a risk by adding it as accepted
- Confidence: high
- To undo: remove the 'added as' check in append_only_errs
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-autonomous-sdd.md

### 2026-12-26 Phase order kept, interview and closing round fitted in
- ID: 2026-12-26-03
- Chose: the interview runs before phase=docs and the closing round inside phase=security-review
- Instead of: new interview and closing phases with their own labels
- Why: the gate script and the phase tests keep working unchanged
- Confidence: high
- To undo: add the two phases to the state machine in skills/sdd/SKILL.md
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-autonomous-sdd.md

### 2026-12-26 Resolver and phase reviewer run on opus
- ID: 2026-12-26-04
- Chose: opus for both judging agents, sonnet for scouts, verifiers and the docs author
- Instead of: sonnet everywhere
- Why: they stand in for the operator, so a wrong answer is expensive
- Confidence: medium
- To undo: change model: in agents/resolver.md and agents/phase-reviewer.md, and the RULES.md table
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-autonomous-sdd.md

### 2026-12-26 Older gate bugs fixed along the way
- ID: 2026-12-26-05
- Chose: plan uses the epic's run id and finds components on container pages; the design gate works without a skills/ folder
- Instead of: separate issues for later
- Why: without them an unattended run stops at plan or fails the design gate
- Confidence: high
- To undo: revert the matching hunks in skills/plan/SKILL.md and tree_hash_at
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-autonomous-sdd.md

### 2026-12-26 Markup check for knowledge pages
- ID: 2026-12-26-06
- Chose: a grep that rejects directives, roles, links and HTML in a topic page before each commit
- Instead of: trusting agents to write plain sentences
- Why: web text could otherwise carry raw HTML or file includes into the docs build; the spec did not name this risk
- Confidence: high
- To undo: remove the grep from skills/rules/KNOWLEDGE.md and its tests
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-knowledge-bank.md

### 2026-12-26 One shared procedure file
- ID: 2026-12-26-07
- Chose: skills/rules/KNOWLEDGE.md, referred to by sdd, conductor, plan and docs
- Instead of: repeating the steps in each skill, or a new user-visible skill
- Why: one place to change, same pattern as CODEGRAPH.md
- Confidence: high
- To undo: move the text into the skills
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-knowledge-bank.md

### 2026-12-26 Resolver flags a debate, a new resolver decides
- ID: 2026-12-26-08
- Chose: the first resolver sets debate=true and the answer is not acted on
- Instead of: the conductor judging which questions are hard
- Why: the resolver knows its own confidence; a new one is not anchored on its first answer
- Confidence: medium
- To undo: drop the debate field in agents/resolver.md and the Debate section in KNOWLEDGE.md
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-knowledge-bank.md

### 2026-12-26 Researcher and advocates run on sonnet
- ID: 2026-12-26-09
- Chose: sonnet for searching and arguing, opus for deciding
- Instead of: opus for all
- Why: they gather and argue, and the opus resolver checks the claims
- Confidence: medium
- To undo: change model: in the two agent files and the RULES.md table
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-knowledge-bank.md

### 2026-12-26 Start the code index server through git on Windows and Linux
- ID: 2026-12-26-10
- Chose: mcp-servers.json starts `git`, which runs the launcher with its own bash
- Instead of: `bash` directly, or leaving it off on Windows
- Why: Windows may find the bash of WSL first, which does not see the Python on Windows; tried from a normal folder and from a repo
- Confidence: medium
- To undo: put `bash` and the launcher path back in mcp-servers.json
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-new-projects.md

### 2026-12-26 Old settings are shown, not changed
- ID: 2026-12-26-11
- Chose: a too low sphinx-needs line and an untouched example decision are shown as warnings
- Instead of: changing them during setup
- Why: the operator approved adding missing parts, not changing existing text
- Confidence: high
- To undo: let bootstrap_sphinx.py edit them
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-new-projects.md

### 2026-12-26 Header lines on line 1 also for sdd, docs and conductor
- ID: 2026-12-26-12
- Chose: the header first, the origin comment after it
- Instead of: leaving three skills without a readable header
- Why: Claude Code reads the header only on line 1; as a result Claude can now also suggest or start these skills itself
- Confidence: medium
- To undo: add `disable-model-invocation: true` to the header of skills/sdd/SKILL.md
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-new-projects.md

### 2026-12-26 Shell scripts keep Linux line endings
- ID: 2026-12-26-13
- Chose: a rule for *.sh in this repo's .gitattributes
- Instead of: no rule
- Why: helps when a Windows checkout is used from WSL or a container; Git's own bash accepts both
- Confidence: high
- To undo: remove the two lines from .gitattributes
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-new-projects.md

### 2026-12-26 The default branch is remembered in git config
- ID: 2026-12-26-14
- Chose: preflight stores it as sdd.defaultBranch in the project's .git/config
- Instead of: working it out again on every call
- Why: once a feature branch exists it cannot be worked out when the branch is not called main or master and there is no remote
- Confidence: high
- To undo: git config --unset sdd.defaultBranch, and drop remember_branch in scripts/preflight.py
- Zone: decide
- Decided by: main
- Rule used: none
- Reviewed: pending
- Brief: docs/ways-of-working/briefs/2026-12-26-new-projects.md
