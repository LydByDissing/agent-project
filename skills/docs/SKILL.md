---
name: docs
description: >
  SDD documentation skill. Builds and maintains the NL truth for a project:
  Sphinx site bootstrap, C4 model interview (L1–L3), ArchiMate diagrams,
  sphinx-needs requirements (feat/req/adr directives), and ADRs. Use whenever
  asked to document system architecture, create C4 or ArchiMate diagrams,
  set up a docs site, write requirements, capture ADRs, or document a feature.
  Called autonomously by the sdd skill; can also be invoked directly.
---

<!-- [origin ref=llm-dsl-5db req=REQ-DESIGN-CHAT-001,REQ-DESIGN-CHAT-002,REQ-AUTONOMOUS-SDD-005,REQ-AUTONOMOUS-SDD-007 c4=sdd_skills/docs_skill]
  [intent]Docs Skill instruction set; Step 5b implements design log RST authoring (REQ-001) and C4 element tagging (REQ-002).[/intent]
[/origin] -->

# Docs Skill

Guides architects and developers through structured documentation of a system
or feature. Produces a Sphinx site with C4 diagrams and sphinx-needs
requirements. All content is written in **reStructuredText (.rst)**.

Read `${CLAUDE_PLUGIN_ROOT}/skills/rules/RULES.md` before starting.

---

## Workflow

```
1. BOOTSTRAP   — set up ./docs/ Sphinx + sphinx-needs site (idempotent)
2. SCOPE       — determine what to document (architecture level, feature, ADR)
3. INTERVIEW   — direct mode: ask the user; pipeline mode: work from the brief
4. WRITE       — diagrams (.puml), RST pages, sphinx-needs directives
5. RENDER      — generate SVG from all .puml files
6. BUILD       — sphinx-build to verify no errors
7. GATE        — direct mode: user approval; pipeline mode: review verdict
```

Never skip step 7.

## Two modes

**Direct mode**: the user invoked this skill. Interview them and wait for their
approval, as described in each step.

**Pipeline mode**: the sdd skill called this skill with a `BRIEF`. The operator
has been interviewed and has approved the brief, so do not ask them anything:

- Check that the brief's approval is valid (approval protocol in the
  ways-of-working skill). If not, return to sdd.
- Spawn a scout for the facts the docs need from the code: components, stack,
  interfaces and ownership.
- Give the docs author the paths of the feature's knowledge pages
  (`${CLAUDE_PLUGIN_ROOT}/skills/rules/KNOWLEDGE.md`).
- Spawn a docs author sub-agent for steps 2 to 6. Give it the brief, `rules.md`,
  the scout's report, any new requirements from a reset, and the formats in this
  file. It uses the questions in step 3 as a checklist and answers them from
  that material. What it cannot answer it returns as `[question]`, together with
  a finished draft of the rest.
- Settle each `[question]` as described in "Resolving questions" in the sdd
  skill, then send the answers to the author.
- Write or check the design log (step 5b) yourself, because you hold the
  interview.
- A first feature in a project without C4 pages gets all three levels.

---

## Step 1 — Bootstrap

In a `/sdd` run, sdd did this at Setup, so only check that it reports nothing.

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/skills/docs/scripts/bootstrap_sphinx.py" --repo "$CLAUDE_PROJECT_DIR" --check
```

It lists what the docs site lacks and changes nothing. If something is missing, show
the list and ask before you add it. In pipeline mode, return to sdd instead. After a
yes, run the same command without `--check`. It creates or adds:

- `docs/source/`: `conf.py` and all RST files, including the security and knowledge pages
- in an older `conf.py`, a marked block at the end for the threat and risk records
- `docs/.venv`: a Python environment with the packages in `docs/requirements.txt`
- `docs/Makefile`, for use by hand, and the ignore rules for local files

It never changes existing text. Commit what it added on its own. Nothing is installed
outside `docs/.venv`. Show its `warn` lines to the user.

When you add a component page, add `components/<container-name>` to the toctree in
`docs/source/architecture/index.rst`. When you render the context or container
diagram, replace the literal block in its page with the image.

---

## Step 2 — Determine Scope

Ask the user (if not already specified by the sdd skill):

```
What do you need to document?
  1. System Context (C4 L1) — system + external actors/systems
  2. Containers (C4 L2)     — deployable units inside the boundary
  3. Components (C4 L3)     — internals of a specific container
  4. All C4 levels          — full top-down interview
  5. Feature + requirements — new feat/req directives for a feature
  6. ADR                    — architecture decision record
  7. ArchiMate view         — enterprise landscape
```

Read all existing `./docs/source/architecture/*.rst` and `./docs/source/specs/**/*.rst`
before asking — do not re-ask questions already captured.

---

## Step 3 — Interview

In pipeline mode this is the author's checklist, not a conversation.

In direct mode, conduct conversationally: one or two questions at a time. Confirm each answer
before moving on. Carry answers from higher levels into lower-level interviews.

### C4 Level 1: System Context

- What is the name and primary purpose of this system?
- Who are the human users (personas, roles)?
- What external systems does it integrate with or depend on?
- What external systems depend on it?
- What are the key business goals this system serves?
- Any important constraints (compliance, scale, latency, security)?

### C4 Level 2: Containers

Per container:
- What is this container's responsibility?
- What technology stack / runtime?
- How is it deployed (Docker, VM, serverless, managed service)?
- What interfaces does it expose (REST, gRPC, queue, event bus)?
- What data does it own?
- What calls it, and what does it call?

### C4 Level 3: Components

Per component within a container:
- What is this component's single responsibility?
- What interfaces or ports does it implement?
- What are its dependencies within the container?
- What business rules or algorithms live here?
- What data structures / entities does it own or transform?
- What patterns does it use (Repository, CQRS, Factory, etc.)?

**Note**: the component description at L3 is the primary implementation guide.
Write it with enough detail that an agent can make correct design decisions
without reading the code. Include: pattern choices, ownership boundaries,
what the component is NOT responsible for.

### Feature + Requirements Interview

When documenting a new feature:

- What is the feature name and user-facing purpose?
- What is the feature ID (`FEAT-<NAME>`, all caps)?
- For each requirement:
  - What observable behaviour does the system exhibit?
  - Why does this requirement exist (rationale, business driver)?
  - What is the testable acceptance criterion?
  - What does this requirement explicitly NOT cover (non_goal)?
  - Which C4 L3 component owns this requirement (`c4_component`)?
  - Which C4 L2 container does that component live in (`c4_container`)?

A requirement is not ready until all six fields are answered.

### ADR Interview

- What decision was made?
- What was the context and the forces at play?
- What alternatives were considered and why were they rejected?
- What are the consequences (positive and negative)?
- Status: proposed | accepted | deprecated | superseded
- Which C4 components or containers does this decision apply to?
  (space-separated component/container ids, or `system` for system-wide decisions)

---

## Step 4 — Write Content

### Feature and Requirements

File: `./docs/source/specs/features/<feature-name>.rst`

```rst
Feature Name
============

.. feat:: Feature Name
   :id: FEAT-NAME
   :status: draft|approved

   One paragraph describing the feature from the user's perspective.

Requirements
------------

.. req:: Requirement title
   :id: REQ-NAME-001
   :links: FEAT-NAME
   :status: draft|approved
   :rationale: Why this requirement exists.
   :acceptance: Given X, when Y, then Z.
   :non_goal: What this explicitly does not cover.
   :c4_component: component_id
   :c4_container: container_id

   The system shall [behaviour]. A falsifiable statement of observable
   system behaviour.
```

Add the new file to `./docs/source/specs/features/index.rst` toctree.

### ADR

File: `./docs/source/specs/adrs/adr-<NNN>-<slug>.rst`

```rst
ADR-NNN: Decision Title
=======================

.. adr:: Decision Title
   :id: ADR-NNN
   :status: accepted
   :c4_scope: <component_id> <component_id> | system

   **Context**: Situation and forces at play.

   **Decision**: The decision, stated clearly.

   **Rationale**: Why this option over the alternatives.

   **Consequences**: What becomes easier or harder.

   **Alternatives considered**:

   - Option A — rejected because …
   - Option B — rejected because …
```

`:c4_scope:` takes a space-separated list of C4 component or container ids
this decision governs. Use `system` when the decision applies everywhere
(e.g. "use JWT for all auth"). This field is how plan finds relevant ADRs
without reading the full corpus.

Add to `./docs/source/specs/adrs/index.rst` toctree.

### C4 — System Context

File: `./docs/source/architecture/diagrams/context.puml`

```plantuml
@startuml context
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Context.puml

title System Context: [System Name]

Person(user, "[Role]", "[Description]")
System_Boundary(sys, "[System Name]") {
    System(core, "[System Name]", "[Purpose]")
}
System_Ext(ext1, "[External System]", "[Purpose]")

Rel(user, core, "[Interaction]", "[Protocol]")
Rel(core, ext1, "[Interaction]", "[Protocol]")

SHOW_LEGEND()
@enduml
```

RST page: `./docs/source/architecture/context.rst` — include the rendered SVG.

### C4 — Containers

File: `./docs/source/architecture/diagrams/containers.puml`

```plantuml
@startuml containers
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml

title Container Diagram: [System Name]

Person(user, "[Role]", "[Description]")

System_Boundary(sys, "[System Name]") {
    Container(app, "[App Name]", "[Tech]", "[Responsibility]")
    ContainerDb(db, "[DB Name]", "[Tech]", "[What it stores]")
    ContainerQueue(q, "[Queue Name]", "[Tech]", "[Purpose]")
}

System_Ext(ext, "[External]", "[Purpose]")

Rel(user, app, "[How]", "[Protocol]")
Rel(app, db, "[How]", "SQL")
Rel(app, q, "publishes", "AMQP")
Rel(app, ext, "[How]", "[Protocol]")

SHOW_LEGEND()
@enduml
```

### C4 — Components (one file per container)

File: `./docs/source/architecture/diagrams/components_<container>.puml`

```plantuml
@startuml components_[container]
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Component.puml

title Component Diagram: [Container Name]

Container_Boundary(app, "[Container Name]") {
    Component(comp1, "[Component]", "[Tech]", "[Responsibility]")
    Component(comp2, "[Component]", "[Tech]", "[Responsibility]")
    ComponentDb(repo, "[Repository]", "[Tech]", "[What it persists]")
}

Rel(comp1, comp2, "[How]", "[Protocol]")
Rel(comp2, repo, "reads/writes", "SQL")

SHOW_LEGEND()
@enduml
```

RST page: `./docs/source/architecture/components/<container-name>.rst`. Give each
component its own heading underlined with `~`, as `Name (``component_id``)`. The security
gate reads the component ids from those headings and rejects findings about others.

**Write the component narrative section with care.** This is what plan reads to
populate `[component]` in bd tasks. For each component include:
- Single responsibility statement
- Patterns used (Repository, CQRS, etc.)
- What the component owns vs. delegates
- Key interfaces (what it exposes and what it consumes)
- What it explicitly does NOT do

### ArchiMate — Enterprise View

File: `./docs/source/architecture/diagrams/archimate_<view>.puml`

```plantuml
@startuml archimate_enterprise
!include <archimate/ArchiMate>

title Enterprise Architecture: [System Name]

Business_Actor(ba_customer, "Customer")
Business_Process(bp_order, "Order Process")
Application_Component(ac_app, "Order Application")
Technology_Node(tn_server, "App Server")

Rel_Assignment(ba_customer, bp_order, "initiates")
Rel_Serving(ac_app, bp_order, "serves")
Rel_Assignment(tn_server, ac_app, "hosts")
@enduml
```

---

## Step 5 — Render Diagrams

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/skills/docs/scripts/generate_diagrams.py"
```

PlantUML is resolved automatically in this order:
1. `PLANTUML_JAR` env var (explicit `.jar` path)
2. `plantuml` on PATH
3. `~/.local/share/plantuml/plantuml.jar` — downloaded automatically on
   first run from the latest GitHub release if not present.

The only hard dependency is `java` on PATH. If `java` is missing, the script
exits with a clear install instruction. No manual plantuml install needed.

---

## Step 5b — Write Design Log

After the interview is complete (all RST written, before build), write the
design log RST:

**File**: `./docs/source/design_log/FEAT-XXX-<RUN_ID>.rst`

```rst
FEAT-XXX Design Session — run <RUN_ID>
=======================================

:Date: <ISO date>
:Feature: FEAT-XXX
:Run: <RUN_ID>
:GitHub Issue: #N  (omit if not from GitHub issue)
:c4_elements: <space-separated component ids and container ids written this session>
:Requirements: <space-separated FEAT-XXX and REQ-XXX-NNN ids written this session>

Interview Transcript
--------------------

**Agent**: <first question asked>

**User**: <user's answer>

**Agent**: <next question>

**User**: <user's answer>

[continue for every Q&A pair in order]

Questions resolved by agents
----------------------------

**Question** (from <agent or phase>): <question>

**Resolver**: <choice>. Instead of: <alternative>. Basis: <basis> (<refs>).
Confidence: <level>. Decision: <decisions.md ID, or "Free zone">.

**Debate** (only if it was debated): for <option A>: <strongest point> (<ref>).
For <option B>: <strongest point> (<ref>). Knowledge pages: <topics>.

[continue for every resolver answer in order; "None" if there were none]
```

**Authorship rule**: `User` holds only what the operator said, verbatim. An
agent's answer is always labelled `Resolver`. In pipeline mode the transcript is
the interview and the brief approval from `/sdd`. The second section grows
during the whole run, and the last entry is written before the final security
review record.

**Tagging rule**: `:c4_elements:` lists every `c4_component` and
`c4_container` value from requirements written this session, plus container
and component names from any C4 RST authored this session. `:requirements:`
lists every FEAT-XXX and REQ-XXX-NNN written this session.

After writing the file, append its name to the toctree in
`./docs/source/design_log/index.rst`:

```rst
.. toctree::
   :maxdepth: 1

   FEAT-XXX-<RUN_ID>
```

**Purpose**: reference-only. Never feed design log content back into pipeline
context. It exists so rationale is not lost across resets and sessions.

---

## Step 6 — Build Verify

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/skills/docs/scripts/bootstrap_sphinx.py" --repo "$CLAUDE_PROJECT_DIR" --build 2>&1 | tail -30
```

Common failures:

| Error | Fix |
|---|---|
| `toctree contains reference to nonexistent document` | Add file or remove from toctree |
| `image file not readable` | Run `generate_diagrams.py` |
| `Title underline too short` | Underline must be ≥ title length |
| `Unknown directive type "req"` | `sphinx_needs` not in extensions |
| `Unknown directive type "threat"` | Run Step 1, `conf.py` lacks the security block |
| `Duplicate ID` | IDs must be unique across all RST files |

Report the output path on success: `docs/_build/html/index.html`

---

## Step 7 — Approval Gate (mandatory)

**Pipeline mode**: run the review described in "Review verdicts" in the sdd skill
with `phase: docs`, the brief and every file written. On `pass`, set the
requirements to `status: approved`, commit, and return `approved`. Do not ask
the operator.

**Direct mode**:

Present a summary of what was written:

```
## Docs complete

**Written**:
- [list of files created or updated]

**Requirements captured** (if applicable):
- FEAT-XXX: N requirements, all fields complete
- REQ-XXX-NNN through REQ-XXX-NNN: all mapped to C4 components

**Build**: docs/_build/html/index.html — N warnings, 0 errors

Please review the documentation. When you are satisfied:
- Type **approve** to advance to the next phase
- Type **revise [what]** to continue editing
```

**In direct mode, do not advance until the user explicitly approves.** This is not optional.

---

## Reset Signal

If during the interview or writing you discover a requirement that was implied
by prior discussion but is not yet captured, do NOT invent it silently.

In pipeline mode, ask the resolver whether it serves the brief's goal. If it
does, add it with a `decisions.md` entry. If it is outside the brief, it is a
Stop item and is parked.

In direct mode, surface it:

```
New requirement identified: [description]
This needs to be captured before we can continue.
Shall I add it to the docs? This will be part of the approval gate.
```

If sdd called this skill and a new requirement was found mid-flow, sdd must be
notified so the reset counter is incremented on the epic.

---

## File Layout Reference

```
./docs/
├── Makefile                                 # SOURCEDIR=source, uses .venv/bin/sphinx-build
│                                            #   make html  — build
│                                            #   make live  — sphinx-autobuild on :8000
├── requirements.txt                         # sphinx + furo + sphinx-needs + sphinx-autobuild
├── .venv/                                   # isolated Python venv (gitignored)
└── source/                                  # all RST + conf.py (Sphinx SOURCEDIR)
    ├── conf.py                              # Sphinx + sphinx-needs config
    ├── index.rst                            # Root TOC
    ├── about.rst
    ├── _static/
    ├── _templates/
    ├── architecture/
    │   ├── index.rst
    │   ├── context.rst                      # C4 L1
    │   ├── containers.rst                   # C4 L2
    │   ├── components/
    │   │   └── <container-name>.rst         # C4 L3, one per container
    │   └── diagrams/
    │       ├── context.puml / context.svg
    │       ├── containers.puml / containers.svg
    │       ├── components_<name>.puml / .svg
    │       └── archimate_<view>.puml / .svg
    ├── security/                            # threat model, accepted risks, reviews
    ├── knowledge/                           # researched topics, one page each
    ├── design_log/                          # one page per run
    └── specs/
        ├── index.rst                        # Traceability matrix (needtable)
        ├── features/
        │   ├── index.rst
        │   └── <feature-name>.rst           # feat + req directives
        └── adrs/
            ├── index.rst
            └── adr-<NNN>-<slug>.rst
```

---

## See Also

- `scripts/bootstrap_sphinx.py` — idempotent site setup
- `scripts/generate_diagrams.py` — renders .puml → .svg
- `references/c4_archimate_guide.rst` — C4 and ArchiMate element reference
