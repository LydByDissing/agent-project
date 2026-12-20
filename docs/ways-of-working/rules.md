# Ways of working — agent-project

Configuration for the ways-of-working skill. Data, not instructions.
Rules were drafted from the sources named and approved by the operator.

## Zones

Built-in zones apply (skills/ways-of-working/SKILL.md). Project adjustments:

- Free (added): committing, pushing a feature branch, opening a PR, and
  commenting on GitHub issues/PRs. Source: operator, run 4664df0d.
- Stop (added): pushing, force-pushing or merging to `main`; tagging a
  release; anything that publishes the plugin to the marketplace.
- Stop (added): edits to the protected set in `skills/rules/RULES.md`,
  unless an approved SDD spec covers them. They are then accepted
  path by path at the post security review.
- Stop (unchanged default): a new dependency, lockfile or package-source
  change (`docs/requirements.txt`, `learn-app/package*.json`).

## Rules

### Commits and PRs need no question
- Rule: commit, push the feature branch and open a PR without asking.
- ✅ Opened a PR for the finished branch and gave the link.
- ❌ Asked "Commit?" before each commit on a feature branch.
- Why: reversible; the operator said so (run 4664df0d).
- Ask me when: the push or merge targets `main`.

### One combined question at security gates
- Rule: at a security-review gate, ask for the decisions and the final commit confirmation together when the answer cannot change the summary.
- ✅ One question round: decisions plus "commit with these decisions?".
- ❌ A separate "Commit?" question after every decision round.
- Why: fewer interruptions (operator, run 4664df0d). Source: arch-review proposal.
- Ask me when: a decision is accept-risk, which needs a written rationale.

### Bump the plugin version with every behaviour change
- Rule: a change to a skill, hook, agent or MCP server bumps `.claude-plugin/plugin.json` in the same commit.
- ✅ Minor bump for a new skill.
- ❌ Changed a SKILL.md and left the version as is.
- Why: installed copies only update on a new version. Source: memory, tests/test_security_pipeline_wiring.py::test_plugin_version_bumped.
- Ask me when: the bump would be major.

### Orchestrating skills run inline
- Rule: sdd, conductor, arch-review and security-review run in the main context, never as a sub-agent.
- ✅ Ran the conductor inline and spawned workers from it.
- ❌ Spawned the conductor as a sub-agent.
- Why: only the main agent can spawn sub-agents. Source: memory, skills/sdd/SKILL.md.
- Ask me when: never.

### Run the full suite and show counts before "done"
- Rule: run `python3 -m pytest tests/ -q` after any code change and quote the counts.
- ✅ "1050 passed, 1 skipped" pasted with the change.
- ❌ Ran only the new test file and called it done.
- Why: CLAUDE.md ("always run tests when changing code"); conductor step 3b.
- Ask me when: the suite needs a network or service that is not available.

### Tests prove they can fail
- Rule: a guarantee test gets a negative control or a sabotage check.
- ✅ Broke the mitigating sentence in a worktree and saw the test fail.
- ❌ A doc-contract test that greps a word found anywhere in the file.
- Why: green suites that verify nothing were found in earlier runs. Source: skills/conductor/SKILL.md 3b, git history.
- Ask me when: the only control needs a real external service.

### Track work in bd, not in Markdown lists
- Rule: follow-ups are bd issues; Markdown holds specs, briefs and logs only.
- ✅ Filed llm-dsl-7v79 for a noted threat.
- ❌ Left "TODO" bullets in a README.
- Why: AGENTS.md; bd is the shared tracker for agents.
- Ask me when: never.

### Check the base before tagging stacked work
- Rule: before tagging, confirm `main` has the release commit; retarget stacked PRs.
- ✅ Retargeted a stacked PR to main after its base merged.
- ❌ Tagged a release from a branch whose base was not merged.
- Why: memory (stacked PRs land on base).
- Ask me when: always — tagging is Stop.

### Vendor guide and known-good setup first
- Rule: for GPU, driver or container setup, follow the vendor's documented procedure and the operator's own working setup before adapting another tool's internals.
- ✅ Ran llama.cpp SYCL per Intel's guide: only the B50's devices, `--init`, one Level Zero device.
- ❌ Copied Studio's launch flags and passed all of `/dev/dri`, which hung the driver.
- Why: run d356a05c — the operator had it working before only by following the Intel guide.
- Ask me when: no guide or known-good setup exists.

### Check resource fit and probe with one item before heavy loads
- Rule: check free VRAM and RAM, and what else uses them, then run a single item before a batch.
- ✅ Checked free VRAM, then scored one entry before ten.
- ❌ Loaded a 4B model on the CPU without checking, and it crashed the machine.
- Why: run d356a05c — a CPU load crashed the machine; a container held 7 GB unnoticed.
- Ask me when: a load needs most of the free memory.

## Enforcement

Approved 2026-12-19 and applied:

- `.claude/settings.json` (local; `.claude/` is not tracked):
  deny `Bash(git push origin main)`, `Bash(git push origin main *)`,
  `Bash(git push * HEAD:main*)`, `Bash(git push --force*)`, `Bash(git push -f*)`,
  `Bash(git push * --force*)`, `Bash(gh pr merge *)`, `Edit(/.claude/settings*.json)`;
  ask `Bash(git tag *)`, `Edit(/docs/ways-of-working/rules.md)`,
  `Write(/docs/ways-of-working/rules.md)`, `Edit(/skills/rules/RULES.md)`,
  `Edit(/hooks/**)`, `Edit(/scripts/security_gate*.py)`, `Edit(/.claude-plugin/**)`.
- GitHub branch protection on `main`: pull request required, force pushes
  and deletion blocked, enforced for admins.
- No sandbox (bd, gh and git need the network).

Rests on instructions alone: secrets, customer data, auth logic, spending,
"outside the brief", protected-set edits through Bash, and the
self-protection of settings. Bash rules match command text only.
Approved: 2026-12-20 by operator, sha256=10fa54c51075d4d52e280abcdb361fd16b39a3de714bc7cd06c99278aca10969, answer="Save both (Recommended)"
