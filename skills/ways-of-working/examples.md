<!-- [origin ref=llm-dsl-oelz req=REQ-WAYS-OF-WORKING-002 c4=sdd_skills/ways_of_working_skill]
  [intent]One good and one poor brief, with reasons, so the agent writes briefs the operator can approve in minutes.[/intent]
[/origin] -->

# Brief examples

## Good brief

```markdown
# Rate-limit the export endpoint

## Goal
Limit `/api/export` to 10 requests per minute per user.

## Why
Large exports slow the whole API. Support has had three incidents this month.

## Done when
- `pytest tests/api/test_export.py` passes, including a new 429 test.
- `ruff check .` and `mypy src` are clean.
- A load script run shows the 11th request in a minute gets 429.

## Not in scope
- Other endpoints. Changing the auth layer. New dependencies.

## When in doubt
Lean to the simpler in-process limiter over a shared store.

## Assumptions
- Per-user means the authenticated user id, not the IP.
- 429 body follows the existing error format in `src/api/errors.py`.

Budget: 4 hours or 60 steps, whichever comes first
Approved: 2026-12-19 by operator, sha256=<hash>, answer="yes, go"

## Open questions

## Handover
```

Why it is good:
- Goal is one sentence and checkable.
- Why names a real cost, so the agent can weigh trade-offs.
- Every Done-when item has a command or evidence.
- Not in scope names the Stop-zone items (auth, dependencies).
- When in doubt gives a lean for a real conflict.
- Assumptions turn small questions into reviewable lines.

## Poor brief

```markdown
# Improve the export

## Goal
Make exports better and more robust.

## Done when
- It works well.
- Code is clean.

## Notes
Use Redis if needed. Ask me if anything is unclear.
```

Why it is poor:
- Goal is vague. No one can tell when it is met.
- No Why, so the agent cannot weigh options.
- Done-when has no evidence, so "met" is a guess.
- No Not in scope or When in doubt. The agent will ask or overreach.
- "Use Redis" is a new dependency, a Stop item, hidden in a note.
- "Ask me if anything is unclear" invites the small questions this method
  removes.
- No Budget line, no Assumptions, no Open questions heading, no valid
  `Approved:` line. The structure check fails, so `work` refuses to start.
