# Agent Instructions

This project uses **bd** (beads) for issue tracking. Run `bd onboard` to get started.

## Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --status in_progress  # Claim work
bd close <id>         # Complete work
bd export -o .beads/issues.jsonl     # Refresh the committed issue export
```

`bd sync` no longer exists. The bd database is local (Dolt, no remote
configured). `.beads/issues.jsonl` is an export for review in git, not a
sync mechanism.

## Ways of working

Project guardrails live in `docs/ways-of-working/`:

- `rules.md`: zones (Free / Decide and log / Stop) and approved rules.
  `/sdd` and `/agent-project:ways-of-working` refuse to start work unless
  its `Approved:` line matches the file's hash.
- `decisions.md`: append-only log of choices made for the operator.
- `briefs/`: one brief per block of work, with open questions and handovers.

In short: committing, pushing a feature branch and opening a PR are Free.
Pushing, force-pushing or merging to `main`, tagging and marketplace
publishing are Stop: queue them for the operator. `main` is branch-protected.

## Landing the Plane (Session Completion)

**When ending a work session**, complete ALL steps below. Work is NOT complete
until the feature branch is pushed.

1. **File issues for remaining work**: every open item is a bd issue or an
   open question in the current brief.
2. **Run quality gates** (if code changed): `python3 -m pytest tests/ -q`,
   quote the counts.
3. **Update issue status**: close finished work, update in-progress items.
4. **Push the feature branch**:
   ```bash
   bd export -o .beads/issues.jsonl
   git add .beads/issues.jsonl .beads/interactions.jsonl && git commit -m "beads: export"
   git pull --rebase
   git push            # the feature branch, never main
   git status          # MUST show "up to date with origin"
   ```
5. **Open or update the PR**: merging is the operator's call.
6. **Clean up**: remove worktrees you created. Do not `git stash` while bd
   is writing `.beads/interactions.jsonl` (test runs do).
7. **Hand off**: use the `review` handover format from the ways-of-working
   skill.

**CRITICAL RULES:**
- Work is NOT complete until the feature branch is pushed.
- NEVER push or merge to `main`; open a PR instead.
- If a push fails, resolve and retry until it succeeds.
