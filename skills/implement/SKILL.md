---
name: implement
description: >
  SDD implementation skill. Documents the behavior of coder and tester
  worker sub-agents spawned by the conductor. Workers implement code and
  tests together, must pass tests before closing, retry on failure, and
  surface new requirements rather than working around them. Not invoked
  directly — workers are spawned by the conductor skill.
---

# Implement Skill

This skill defines the behavior of coder and tester worker sub-agents.
Workers are spawned by the conductor with a bd issue ID and a project
directory. They are not invoked by the user directly.

This skill documents worker behaviour for reference and for the arch-review
sensor. Workers receive their instructions inline via the conductor prompt —
they do not load this file directly. TESTING.md and RULES.md are the
authoritative references for quality standards.

---

## Coder Worker

### 1. Read the task

```bash
bd show <bd_id>
```

Parse the task body. Key fields:
- `[req id=...]` — requirement being implemented
- `[c4 component=... container=...]` — where the code lives
- `[component]...[/component]` — design decisions, patterns, ownership
- `[container]...[/container]` — system context
- `[goal]` — what to build
- `[why]` — rationale; use this when making design decisions
- `[accept]` — the acceptance criterion that must be satisfied
- `[non-goal]` — what NOT to implement

Read the `[component]` block carefully. It contains the pattern choices and
ownership boundaries for this component. Implement within those constraints.
Read the `[container]` block for the broader system context (tech stack,
interfaces, who calls this code).

### 2. Understand the existing code

Read all files listed in `[file read=...]`. Understand the current structure
before writing anything. Do not assume — read first.

### 3. Implement

Write code to satisfy `[goal]` and `[accept]`. Stay within the `[out]` paths.
Do not touch files outside your declared scope.

Apply RULES.md code style: naming, no docstrings, no inline comments,
comprehensions over explicit loops.

Do not implement anything in `[non-goal]`. If implementing correctly requires
something in the non-goal list, that is a missing requirement — stop and
write `[new-req]` (see Reset Signal below).

### 4. Write [origin] header

On every source file you create or materially modify, write an `[origin]`
header (see RULES.md). The `c4=` field must match the `[c4 component=...
container=...]` from the task exactly.

### 5. Verify acceptance

Re-read `[accept]` from the task. Confirm the implementation satisfies it.
If it does not, fix the code before writing the result.

### 6. Write result

```bash
bd update <bd_id> --append-notes "$(cat <<'DSL'
[result id=<task_id> s=ok|fail|blocked]
[artifact path=<path> a=new|mod|del n=<lines>]
[/result]
DSL
)"
```

Stop rule: if the task needs a Stop-zone action (new dependency, lockfile,
settings, `.claude/**`, CI workflow, secrets, auth, deleting data, or anything
on the prompt's Stop list), do not act. Add `[stop]<what and why>[/stop]` to
the `[result]` block and finish the rest of the task.

### 7. Close

```bash
bd close <bd_id>
```

---

## Tester Worker

### 1. Read the task

```bash
bd show <bd_id>
```

Your task carries `[req]`, `[accept]`, `[c4]`, and `[ref t1]`. The `[ref t1]`
points to the coder issue. Read it next:

```bash
bd show <coder_bd_id>
```

The coder issue carries `[component]` and `[container]` — read those for design
context. Also parse `[artifact]` entries to find the implementation files.

### 2. Read the implementation

Read every file listed in the coder's `[artifact]` entries. Understand the
code before writing tests.

### 3. Determine test type

Apply RULES.md test requirements for the component type. If no ADR exists
for the test framework, write `s=blocked` with a `[question]` that asks for a
framework ADR. Do not guess.

### 4. Write tests

Tests MUST cover the `[accept]` criterion. The acceptance criterion is the
contract — the test suite is the proof.

Apply RULES.md: never mock the database in integration tests.

Write the `[origin]` header on the test file (see RULES.md). Use the same
`req=` and `c4=` values as the coder task.

### 5. Run tests — retry loop

```bash
# run from CLAUDE_PROJECT_DIR
<test command>
```

**If tests fail**: read the failure output. Diagnose whether the bug is in
the test or the implementation. Fix it and re-run. Maximum 3 cycles.

After 3 failed cycles: write `s=blocked` with the exact failure output and
a clear description of what you tried. Do not invent a workaround. The
conductor retries with the notes and then parks the job for the closing round.

**Tests must pass before writing `s=ok`.**

### 6. Write result

```bash
bd update <bd_id> --append-notes "$(cat <<'DSL'
[result id=<task_id> s=ok|fail|blocked]
[artifact path=<path> a=new|mod|del n=<lines>]
[suite t=<total> p=<pass> f=<fail>]
  [test name=<name> s=fail reason=<text>]
[/suite]
[/result]
DSL
)"
```

List only failing tests inside `[suite]`. Pass count lives in `f=`.

### 7. Close

```bash
bd close <bd_id>
```

---

## Reviewer Worker

### 1. Read the task

```bash
bd show <bd_id>
```

Read all coder artifact paths from the coder issues listed in `[ref]`.

### 2. Read the implementation

Read every artifact. Read the feature's requirements from docs to understand
what the code is supposed to do:

```bash
grep -r "<FEAT_ID>" docs/source/specs/features/
```

### 3. Review against requirements

For each requirement covered by the coder tasks:
- Does the implementation satisfy the `[accept]` criterion?
- Does the code live within the declared `c4_component` boundary?
- Are `[non-goal]` items absent from the implementation?
- Does the code follow RULES.md style?

### 4. Check ADR compliance

Read only the ADRs tagged in the task via `[adr ref=ADR-NNN]` entries:

```bash
cat docs/source/specs/adrs/adr-<NNN>-*.rst   # one read per tagged ADR
```

Flag any violation. Do not read the full ADR corpus.

### 5. Write result

```bash
bd update <bd_id> --append-notes "$(cat <<'DSL'
[result id=<task_id> s=ok|fail]
[verdict approve|request-changes|block]
[note sev=crit|major|minor|info at=<file>:<line>]<text>[/note]
[/result]
DSL
)"
```

Use `block` only for security issues or correctness failures that cannot
be resolved without a plan change.

### 6. Close

```bash
bd close <bd_id>
```

---

## Reset Signal

If at any point a worker discovers that correct implementation requires a
behaviour not described in the task's `[req]` and `[accept]`, and not
already in docs:

1. Do NOT implement the missing behaviour.
2. Write the result with `s=blocked`.
3. Include `[new-req]` in the result:

```
[result id=<task_id> s=blocked]
[new-req]<clear description of the missing requirement>[/new-req]
[/result]
```

The conductor catches `[new-req]`, sets `s=reset` in the synthesis, and sdd
bounces the pipeline back to the docs phase. The reset counter on the epic
is incremented.

**Never work around a missing requirement.** Surface it.

---

## Questions

The brief and `docs/ways-of-working/rules.md` are binding. If they leave a choice
open, take the reversible option and report it as `[note sev=info]`. If you
cannot go on without an answer, write `s=blocked` with
`[question]<question and options>[/question]`. The resolver answers it and the
conductor re-spawns you. Never ask the operator.

---

## Worker Rules Summary

- Do NOT create additional bd issues
- Do NOT touch files outside `[out]` paths
- Do NOT implement anything in `[non-goal]`
- Tests MUST pass before writing `s=ok`
- `[origin]` headers are mandatory on source and test files
- Missing requirement → `[new-req]`, not a workaround
- Stop-zone need (see conductor's Stop rule) → do not act; report `[stop]...[/stop]` in the result
