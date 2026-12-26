<!-- [origin ref=llm-dsl-oelz,llm-dsl-6csit req=REQ-DECISION-MODEL-001,REQ-WAYS-OF-WORKING-002,REQ-WAYS-OF-WORKING-004,REQ-WAYS-OF-WORKING-005,REQ-WAYS-OF-WORKING-006,REQ-WAYS-OF-WORKING-012 c4=sdd_skills/ways_of_working_skill]
  [intent]Fixed formats for the brief, decision entry, rule, rules.md skeleton and review handover used by the ways-of-working skill.[/intent]
[/origin] -->

# Templates

Name secrets and customer data by location (`file:line`, type), never by value.

## Brief

`docs/ways-of-working/briefs/<date>-<slug>.md`, 60 content lines at most. The
`Approved:` line is the last line above `## Open questions`.

```markdown
# <title>

## Goal
<one or two sentences>

## Why
<what this is for, who benefits>

## Done when
- <checkable item, with the command or evidence that shows it>

## Not in scope
- <item>

## When in doubt
<which way to lean when two good options conflict>

## Assumptions
- <what you would otherwise have asked, and the answer you assume>

Budget: 4 hours or 60 steps, whichever comes first
Approved: <date> by operator, sha256=<hash>, answer="<verbatim>"

## Open questions
- <Stop-zone needs, appended during work>

## Handover
<appended by review>
```

## Decision entry

Append to `docs/ways-of-working/decisions.md`. Never rewrite an entry; only the
`Reviewed:` and `Status:` fields change.

```markdown
### <date> <short title>
- ID: <YYYY-MM-DD>-<NN>
- Rule used: <rule heading>|none
- Chose: <what>
- Instead of: <alternative>
- Why: <reason>
- Confidence: high|medium|low
- To undo: <exact steps>
- Zone: decide|stop
- Decided by: main|resolver     (in `/sdd` runs; never the operator)
- Status: open|closed          (Zone: stop entries only; new entries start open)
- Reviewed: pending|agreed|corrected (...)
- Brief: <path or epic id>
```

`ID` is the entry's date plus `NN`: the highest `NN` already used that date
(written or derived for older entries without an ID) + 1. Never reuse an ID.
`Rule used` names the `rules.md` rule heading you applied, or `none`.

A new `Zone: stop` entry always starts `Status: open` and `Reviewed: pending`.
An exception is a later change of an existing pending entry to
`Reviewed: agreed ("<verbatim>")`, written right after the operator's own
turn and listed at the next gate. Never create an entry already agreed.

## Rule

```markdown
### <short imperative name>
- Rule: <what to do>
- ✅ <near-miss that is allowed>
- ❌ <near-miss that is not>
- Why: <reason>
- Ask me when: <condition that needs the operator>
```

## rules.md skeleton

```markdown
# Rules

## Zones
- Free: <project additions>
- Decide and log: <project additions>
- Stop: <paths, commands, systems; built-in defaults still apply>

## Rules
<rules in the rule format; guesses marked (guess) until approved>

## Enforcement
- settings.json: <approved diff summary>
- Branch protection: <approved or none>
- Not enforceable by settings: <named items, incl. settings self-protection>
Approved: <date> by operator, sha256=<hash>, answer="<verbatim>"
```

The `Approved:` line is the last line of the file.

## Review handover

Appended under `## Handover`. 600 words at most. Integrity failures first.

```markdown
### Handover <date>
Log integrity: <ok | failures listed here, first>
1. Done
   - <Done-when item>: <evidence, e.g. test output>
2. Open questions
   - <question>. Options: <a>, <b>. Recommend: <x>.
3. Decisions made for you (least certain first)
   - <title> (confidence low): <chose> over <instead of>. To undo: <how>.
4. Not done
   - <item>: <why>
```
