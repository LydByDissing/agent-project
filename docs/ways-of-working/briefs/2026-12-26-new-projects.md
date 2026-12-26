# /sdd works in new projects and on Windows (3.2.0)

## Goal
`/sdd` can be started in an empty project and get through its docs, plan and security checks, on Linux, macOS and Windows.

## Why
In a fresh project the plugin's own docs site cannot hold threat records, and several steps assume files or settings that nothing creates. On Windows the plugin does not start Python, and the design security check always fails.

## Done when
- [ ] A new docs site holds threat and risk records, has the security and knowledge pages, and builds without warnings. The example ADR no longer applies to every feature.
- [ ] In a project with an older docs site or missing setup, `/sdd` lists everything it would add and asks once. After a yes it adds only what is missing, never overwrites text, and commits it on its own.
- [ ] `sdd`, `docs` and `conductor` show up with their descriptions, and a test keeps every skill header on line 1.
- [ ] Hooks, scripts and the commands in the skills find Python on all three systems.
- [ ] The design security check and the approval checks give the same result with Windows and Linux line endings. Existing Linux records stay valid.
- [ ] Skills find the plugin's own files from any project, take the project's real default branch, and work with `bd` 0.49 and newer.
- [ ] A fresh throwaway project on this machine goes through setup, docs build, threat records and both security checks with the real scripts. An automated test repeats it.
- [ ] The full suite is run and its counts are quoted. Version is 3.2.0.

## Not in scope
- A full live `/sdd` run where agents build a feature.
- Upgrading or installing `bd`, Python, Java or `gh`. `/sdd` says what is missing.
- The Learn App and decision model themselves on Windows, beyond not failing with errors.
- The "gate script unverified" notice that shows in other projects.
- Merging, tagging or publishing.

## When in doubt
Prefer adding a missing piece over changing an existing one, one code path for all systems over separate ones, and a clear message over a silent fallback. Never make the security check accept more than it does today, apart from line endings.

## Assumptions
- Windows support means native Windows with Git for Windows, which provides the shell.
- Line endings are ignored when files are fingerprinted, so a change that only swaps line endings is not noticed.
- `docs/ways-of-working/rules.md` joins the default protected files, as it already is in this repo.
- If the CodeGraph server cannot be started on Windows without a new dependency, it stays off there with a clear message.
- The run is tracked in a separate `bd` database outside the repo, because the repo's own cannot be read by the `bd` version here.
- You allowed one dependency change, in your answer: "Yes, both places (Recommended)": the minimum sphinx-needs version goes to 7.0 in the template and in `docs/requirements.txt`.
- Feature: FEAT-NEW-PROJECTS
- Base: 20fd3d673f1aa3f35635040b6f3b5866f2f6f5df
- Approval covers the draft spec and ADR-010, and the edits they describe to `skills/**`, `agents/**`, `hooks/**`, `mcp-servers.json`, `.claude-plugin/plugin.json`, `scripts/security_gate.py`, `scripts/security_gate_lib.py`, their tests and `docs/requirements.txt`. It also covers pushing the feature branch and opening the PR.

Budget: 8 hours or 3 resets, whichever comes first
Approved: 2026-12-26 by operator, sha256=09dca1d74c2dab64a4b6952172748a256aa61a37865e0563ce395213290cba84, answer="approve the brief and spec, start building"

## Open questions

## Handover
### Handover 2026-12-26
Log integrity: ok (decisions.md only grew).

1. Done
   - Setup check before the interview, one question, one commit: `scripts/preflight.py`, `skills/sdd` Setup. Tests in `tests/test_new_projects.py`.
   - Complete docs site for new projects, and an upgrade for older ones that only adds: `skills/docs/scripts/bootstrap_sphinx.py`.
   - Runs on Windows: launcher `scripts/py.sh` for hooks, skills and the code index server; file locks; hashes that ignore line endings.
   - Skill headers on line 1, plugin files named by full path, default branch detected.
   - Proof: an empty throwaway project on Windows went through setup with the real package download and real bd 0.49.6, a docs build with warnings as errors, a threat record, the design check, a post check that refused an open threat, and a post check that passed. This was before the review fixes. A test repeats it without the download, with both kinds of line endings, and passes on the final version.
   - Full suite on Windows at 261ec2f: 1300 passed, 32 failed, 4 errors (3 test files not importable, 1 Learn app test), 1 skipped, 1 xfailed. Untouched main: 57 failed, 6 errors. Four of the 32 were new and are fixed in ec272eb. After that, the 13 test files that read the changed files were run again: nothing fails there that does not also fail on main.
   - Version 3.2.0.
2. Open questions
   - Q1: Claude can now start `/sdd`, docs and conductor by itself, because it can read their headers. Is that wanted for `/sdd`? To stop it, add `disable-model-invocation: true` to the header in `skills/sdd/SKILL.md`.
     Answer (operator, 2026-12-26): "yes, claude are allowed to trigger the plugin".
   - Q2: `docs/source/conf.py` in this repo looks for `security/` in warnings, which misses Windows paths, so security warnings do not fail the build on Windows. The file was not in the approved list. May it be fixed?
     Answer (operator, 2026-12-26): "please fix the conf.py error". Fixed, with the same check as in the site template.
3. Decisions made for you (least certain first)
   - decisions.md 2026-12-26-10 (medium): the code index server is started through git.
   - 2026-12-26-12 (medium): the header change behind Q1.
   - 11, 13, 14 (high).
4. Not done
   - A live `/sdd` run, and any run on Linux or macOS. An independent agent walked it on paper twice. Its verified findings were fixed; the second round of fixes has tests but was not reviewed again.
   - Security reviews, the bd epic and export, and marking the requirements implemented. The bd version on this machine cannot open this repo's database.
   - Old records: a tree hash recorded on Linux in a repo that stores some files with Windows line endings can fail on a Windows checkout. The gate then asks for a new review.
   - The Learn app on Windows leaves a `.lock` file in `.sdd/`, and some of its tests still fail there.
5. Also fixed
   - Arch-review found no finished jobs, because `bd list` hides closed issues.
   - The phase and run id were read from anywhere in the epic, also from notes.
