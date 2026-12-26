# agent-project

A Claude Code plugin for **Spec-Driven Development (SDD)** — an autonomous
multi-agent pipeline that takes a feature from specification to reviewed,
tested code without the user having to manage the steps.

## How it works

You describe a feature. `/sdd` interviews you until it understands the intent,
writes a one-page brief, and asks you to approve it. After that, agents write the
specification, plan, implement, test and review, and settle the questions that
come up. You are asked once more at the end, for what only you can decide.

```
docs → security-design → plan → implement → arch-review → security-review → done

guardrails ──► interview ──[you approve the brief]──► docs ──► … ──► security-review
 (once per project)                                    ▲                  │
                                                       │        [one closing round]       
        new requirement discovered (any phase) ────────┘                  ▼
                                                                done ──► pull request
```

| You | Agents |
|---|---|
| approve the project's rules once | work within those rules |
| answer the interview and approve the brief | write requirements, C4 model, ADRs, plan, code and tests |
| settle parked items and accept the security record in the closing round | answer all other questions, and log each answer |
| accept or note security risks | fix security findings |
| review and merge the PR | check each other's work, never their own |

- **Questions after the brief** go to a read-only resolver agent. It decides from
  the brief, the rules, the docs and the code. Its answers are in the design log
  on the docs site and in `docs/ways-of-working/decisions.md`, always marked as
  the agent's.
- **Topics are researched first.** Before the interview, the closing round and work
  that needs it, agents look in the project's knowledge bank, then the docs, the
  code and the web. Each topic has one sourced page under `docs/source/knowledge/`.
  The agent that searches the web cannot read your repo.
- **Hard questions are debated**: two agents argue opposing options, and then the
  resolver decides.
- **Stop items** (new dependencies, auth, secrets, deleting data, anything
  outside the brief) are never decided by an agent. They are parked while the
  rest of the work goes on.
- **The main agent reads docs, not code.** Sub-agents read, write and verify the
  code.

If any phase discovers a requirement that isn't in the specification, the
pipeline resets to `docs` rather than working around the gap. Specs stay
complete.

## Skills

| Skill | Invoked by | Purpose |
|---|---|---|
| `sdd` | user | Entry point. Interviews you, creates a bd epic, drives the pipeline to a PR |
| `docs` | sdd or user | C4 interview, sphinx-needs requirements, ADRs, Sphinx site |
| `plan` | sdd | Preflight checks, decompose into tasks, plan review, create bd issues |
| `conductor` | sdd | Wave-based worker spawner, dependency ordering, synthesis |
| `implement` | conductor | Coder, tester, and reviewer worker behavior |
| `arch-review` | sdd | Test quality sensors, REQ coverage, C4 boundary, ADR compliance |
| `security-review` | sdd | Threat analysis of the design and of the code, operator decisions, review records |
| `ways-of-working` | user or sdd | Guardrails, briefed autonomous work, review handover and learning from corrections, in five modes |

`skills/rules/RULES.md`, `skills/rules/TESTING.md`, `skills/rules/KNOWLEDGE.md` and
`skills/rules/CODEGRAPH.md` are shared references read by the agent skills —
not user-invokable.

Five agents without write tools live in `agents/`: `resolver` (answers questions in your
place), `phase-reviewer` (gives the verdict on docs, plan and architecture),
`security-analyst`, `topic-researcher` (searches the web and has no access to the repo)
and `advocate` (argues one side of a hard question).

## Ways of working

`/agent-project:ways-of-working` has five modes: `guardrails` (agree zones and
rules with the operator), `start` (write and approve a brief), `work` (act
within the brief and log decisions), `review` (handover with log integrity
check) and `learn` (turn corrections into rules). Per-project state lives in
`docs/ways-of-working/`: `rules.md` (approved guardrails), `decisions.md`
(append-only decision log) and `briefs/`. `/sdd` requires approved guardrails
before it starts the pipeline.

## Decision model (phase 1)

An optional, record-only scorer rates each entry of `docs/ways-of-working/decisions.md`
with a local model. It never changes what agents do and agents never read the scores.

- Opt in with `docs/ways-of-working/decider.json` (backend, host, port, model,
  time budget). Without the file the hook does nothing. The bearer token and
  port (`WOW_DECIDER_TOKEN`, `WOW_DECIDER_PORT`) belong together in the
  project-root `.env` (git-ignored, read only by the scorer and compose), never
  in git. Prefer that over exporting them in your shell: a token in the agent's
  environment is readable by the agent (`env`, `printenv`). The token
  must be ASCII. The container gets it as `LLAMA_API_KEY` through
  `docker compose --env-file <project .env>`.
- Two backends: `studio` (Unsloth Studio, uses the model loaded there) and
  `llama` (the local llama.cpp SYCL container in `decider/`, Intel Arc, loopback
  only; you build and start it, see `decider/README.md`).
- A `PostToolUse` hook (`scripts/wow_decider.py hook`, async, 300 s) scores new
  entries within a time budget that grows with the number of entries.
- Commands: `bash scripts/py.sh scripts/wow_decider.py score` and `... evaluate`.
- Output: `scores.jsonl`, `decider.log`, `.decider-state` next to the log. Review
  reports only one line, `Scoring failures: N`.

## Security review

A security analyst agent (opus, read-only tools) reviews the pipeline twice:
`security-design` after the docs pass review, and `security-review` after
arch-review. Agents turn design findings into requirements and fix code findings.
Only you can accept a risk, note a finding, confirm a mitigation or accept a
change to a protected path. Those decisions are collected in the closing round,
and the gate script refuses to finish the run without them. Threats,
accepted risks and review records live in `docs/source/security/` and are
append-only; `scripts/security_gate.py check` verifies them before the run can
move to `plan`, move to `done` or be closed. Paths changed after the design
review that sit in the protected set (see `skills/rules/RULES.md`) need an
explicit operator decision.

## Code intelligence

The plugin ships a [CodeGraph](https://github.com/codegraph-ai/CodeGraph) MCP
server that starts with every Claude Code session and indexes the project the
session was opened in — symbols, imports, and call chains, served as
`codegraph_*` tools. Agents use it to answer structural questions (callers,
blast radius, related tests, design drift) from resolved graph edges rather
than text matches. A SessionStart hook tells the session what the graph holds
and which tool answers which question.

Install once, globally:

```bash
npm install -g @astudioplus/codegraph-mcp
```

Without it the plugin still works: the MCP server serves zero tools and agents
fall back to Grep/Read. Per-project settings — index scope, excludes, tool
profile, on/off — live in `<project>/.claude/codegraph.json`; see
`skills/rules/CODEGRAPH.md` for the full key list.

## Learn while agents work

While the conductor runs a wave, a local learning app can show short, sourced
lessons on the topics the running jobs touch. The lessons live in `learn/` in
your project (`<domain>/<topic>/<NN>-<slug>.md`, sources required, diagrams
pre-rendered to SVG). The plan phase writes or refreshes them for the topics it
tags on each job, up to your interest depth. Learner state (interest and
mastery) lives in `~/.sdd/learner.json`, not in the repo.

```bash
node learn-app/server.js --project .    # serves http://127.0.0.1:4747
```

| Setting | Effect |
|---|---|
| `SDD_LEARN=off` | Do not start the app or open a browser |
| `SDD_LEARN_PORT` | Port for the app (default `4747`) |
| `SDD_LEARN_HOME` | Directory for `learner.json` (default `~/.sdd`) |

`learn/` is separate from `docs/`. `docs/` is the specification that the
pipeline is built from. `learn/` is teaching material for the operator. Nothing
under `docs/` references `learn/`. Requires `node` and the `claude` CLI on
`PATH`. Validate the library with `node learn-app/cli.js validate --project .`.

## State

State lives in **bd (beads)**, the project's issue tracker. A bd epic
represents one SDD run. Issues inside it are the agent work items, each
carrying a compact DSL brief derived from the specification. Docs are the
human-readable truth; bd issues are the agent-facing digests of that truth.

## Specification format

Specifications live in `docs/specs/` as reStructuredText, tracked with
[sphinx-needs](https://sphinx-needs.com). Three directive types:

```rst
.. feat:: User Authentication
   :id: FEAT-AUTH
   :status: approved

   Users must be able to log in with email and password.

.. req:: Password login returns JWT
   :id: REQ-AUTH-001
   :links: FEAT-AUTH
   :rationale: Stateless tokens allow horizontal scaling without session state.
   :acceptance: Valid credentials return a signed JWT within 500ms.
   :non_goal: OAuth, SSO, password reset.
   :c4_component: auth_service
   :c4_container: backend

   The system shall authenticate users via email/password and issue a signed JWT.

.. adr:: Use JWT over server-side sessions
   :id: ADR-003
   :status: accepted

   **Decision**: Issue JWTs on login; no server-side session store.
   **Rationale**: Stateless; scales horizontally without sticky sessions.
```

Requirements link to C4 components. Planning cannot start until all
requirements for a feature are mapped to a C4 component — the component
description is the design document that guides implementation.

## Architecture docs

Architecture lives in `docs/architecture/`, following the
[C4 model](https://c4model.com):

- `context.rst` — L1: system and external actors
- `containers.rst` — L2: deployable units and their relationships
- `components/<name>.rst` — L3: internals of each container

The L3 component descriptions are the implementation guide. They carry
pattern choices, ownership boundaries, and what each component does not do.
Plan reads them to produce fully-contextual bd task briefs.

## Getting started

Needs Python 3.11 or newer, [bd](https://github.com/gastownhall/beads) 0.49 or newer
and a git repository with at least one commit. On Windows, also Git for Windows. `gh`
is needed for pull requests and Java for rendering diagrams.

```
/sdd FEAT-AUTH
```

The first run in a project checks what is missing: the docs site, the issue tracker and
the ignore rules. It shows the list, asks once, and adds it in a commit of its own. A
site made by an older version is completed the same way. Existing text is not changed.

To check a project without starting a run, from a clone of this repo:

```bash
bash scripts/py.sh scripts/preflight.py --repo <project>
```

If the plugin finds the wrong Python, set `SDD_PYTHON` to the path of the right one.

## Project layout

```
skills/
├── sdd/          SKILL.md        — pipeline entry point
├── docs/         SKILL.md        — documentation + specification skill
│                 scripts/        — bootstrap_sphinx.py, generate_diagrams.py
│                 references/     — C4 and ArchiMate element reference
├── plan/         SKILL.md        — planning and bd issue creation
├── conductor/    SKILL.md        — wave-based worker orchestration
├── implement/    SKILL.md        — coder, tester, reviewer worker behavior
├── arch-review/  SKILL.md        — architecture and test quality review
├── security-review/ SKILL.md     — security-design and post-implementation review
│                 scripts/        — lint_tests.py (static test sensor)
└── rules/        RULES.md        — DSL format, code style, model selection
                  TESTING.md      — test quality guide and anti-patterns
```

## License

Apache-2.0
