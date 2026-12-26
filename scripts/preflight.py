# [origin ref=run-956e3267 req=REQ-NEW-PROJECTS-002,REQ-NEW-PROJECTS-003,REQ-NEW-PROJECTS-007 c4=sdd_skills/sdd_orchestrator]
#   [intent]Checks what a /sdd run needs before the interview, lists what setup would add, adds it on request, and answers small questions about the project (default branch, open epic).[/intent]
#   [inv]Without --add no project file is changed; the default branch is remembered in .git/config.[/inv]
# [/origin]
"""Check that a project is ready for /sdd.

    preflight.py                    list problems; changes nothing
    preflight.py --add              add what the list marks as "add"
    preflight.py --default-branch   print the default branch
    preflight.py --epic FEAT-XXX    print the id of the open epic, or nothing
    preflight.py --label EPIC KEY   print the value of the epic's KEY= label

Lines start with "ok", "add" (setup can add it), "fix" (the operator must) or
"warn". Exit code: 0 ready, 3 something to add, 4 something to fix.
"""

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
BD_MIN = (0, 49)


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    exe = shutil.which(cmd[0])
    if not exe:
        return 127, ""
    r = subprocess.run([exe, *cmd[1:]], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout.strip()


def site():
    spec = importlib.util.spec_from_file_location("bootstrap_sphinx", PLUGIN / "skills" / "docs" / "scripts" / "bootstrap_sphinx.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BRANCH_KEY = "sdd.defaultBranch"


def is_branch(repo: Path, name: str) -> bool:
    return bool(name) and run(["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{name}"], repo)[0] == 0


def default_branch(repo: Path) -> str:
    rc, out = run(["git", "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"], repo)
    if rc == 0 and out.startswith("origin/"):
        name = out.removeprefix("origin/")
        if is_branch(repo, name):
            return name
        return out  # no local copy: the remote-tracking name resolves
    told = [run(["git", "config", "--get", key], repo)[1] for key in (BRANCH_KEY, "init.defaultBranch")]
    for name in (told[0], "main", "master", told[1]):
        if is_branch(repo, name):
            return name
    heads = run(["git", "for-each-ref", "--format=%(refname:short)", "refs/heads"], repo)[1].split()
    heads = [h for h in heads if not h.startswith("feat/")]  # /sdd creates those
    return heads[0] if len(heads) == 1 else ""


def remember_branch(repo: Path, name: str) -> None:
    """Keep the answer in .git/config: once a feature branch exists it can no longer be worked out."""
    if is_branch(repo, name) and run(["git", "config", "--get", BRANCH_KEY], repo)[1] != name:
        run(["git", "config", BRANCH_KEY, name], repo)


def bd_json(repo: Path, *args: str):
    rc, out = run(["bd", *args, "--json"], repo)
    if rc != 0:
        raise RuntimeError(f"bd {args[0]} failed with exit code {rc}")
    data = json.loads(out or "[]")
    return data["data"] if isinstance(data, dict) and "data" in data else data


def open_epic(repo: Path, feat: str) -> str:
    rows = bd_json(repo, "list", "--label", f"feat={feat}", "--type", "epic") or []
    rows = [r for r in rows if r.get("status") != "closed"]
    if len(rows) > 1:
        raise RuntimeError(f"more than one open epic for {feat}: {', '.join(r['id'] for r in rows)}")
    return rows[0]["id"] if rows else ""


def epic_label(repo: Path, epic: str, key: str) -> str:
    """Value of one label. Notes can hold the same text, so only the label list counts."""
    rows = bd_json(repo, "show", epic)
    row = (rows[0] if rows else {}) if isinstance(rows, list) else rows
    vals = [x.split("=", 1)[1] for x in row.get("labels") or [] if x.startswith(f"{key}=")]
    if len(vals) != 1:
        raise RuntimeError(f"epic {epic} has {len(vals)} {key}= labels, expected 1")
    return vals[0]


def bd_init(repo: Path) -> None:
    text = run(["bd", "init", "--help"], repo)[1]
    flags = [f for f in ("--quiet", "--non-interactive", "--skip-hooks", "--skip-agents") if f in text]
    prefix = re.sub(r"[^a-z0-9]+", "-", repo.name.lower()).strip("-") or "sdd"
    rc, out = run(["bd", "init", "--prefix", prefix, *flags], repo)
    if rc != 0:
        raise RuntimeError(f"bd init failed with exit code {rc}: {out[-300:]}")


def check(repo: Path) -> list[tuple[str, str]]:
    res: list[tuple[str, str]] = []
    if run(["git", "rev-parse", "--git-dir"], repo)[0] != 0:
        return [("fix", "not a git repository: run git init and make a first commit")]
    if run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], repo)[0] != 0:
        res.append(("fix", "no commit yet: make a first commit, the run needs a commit to start from"))
    else:
        br = default_branch(repo)
        res.append(("ok", f"default branch {br}") if br else ("fix", f"default branch unknown: run git config {BRANCH_KEY} <name of the branch>"))
    rc, out = run(["bd", "--version"], repo)
    ver = re.search(r"(\d+)\.(\d+)", out)
    if rc == 127:
        res.append(("fix", "bd (beads) is not installed: https://github.com/gastownhall/beads"))
    elif not ver or (int(ver[1]), int(ver[2])) < BD_MIN:
        res.append(("fix", f"bd {BD_MIN[0]}.{BD_MIN[1]} or newer is needed, found: {out or 'unknown'}"))
    elif not (repo / ".beads").is_dir():
        res.append(("add", ".beads/: issue tracker for this project (bd init, which may also add AGENTS.md and .gitattributes)"))
    else:
        try:
            bd_json(repo, "list", "--limit", "1")
            res.append(("ok", f"bd {ver[0]}"))
        except (RuntimeError, ValueError) as e:
            res.append(("fix", f"bd cannot read .beads/ in this project ({e}): run bd doctor"))
    res += [("fix", m) for m in site().problems(repo)]
    res += [("add", m) for m in site().missing(repo)]
    res += [("warn", n) for n in site().notes(repo)]
    if not run(["git", "remote"], repo)[1]:
        res.append(("warn", "no git remote: the run ends with a finished branch and no pull request"))
    elif not shutil.which("gh"):
        res.append(("warn", "gh is not installed: open the pull request by hand"))
    if not shutil.which("java"):
        res.append(("warn", "java is not installed: diagrams are written but not rendered"))
    return res


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="preflight")
    p.add_argument("--repo", default=".")
    p.add_argument("--add", action="store_true")
    p.add_argument("--default-branch", action="store_true")
    p.add_argument("--epic")
    p.add_argument("--label", nargs=2, metavar=("EPIC", "KEY"))
    a = p.parse_args(argv)
    repo = Path(a.repo).resolve()
    try:
        if a.default_branch:
            br = default_branch(repo)
            remember_branch(repo, br)
            print(br)
            return 0 if br else 1
        if a.epic:
            print(open_epic(repo, a.epic))
            return 0
        if a.label:
            print(epic_label(repo, *a.label))
            return 0
        res = check(repo)
        if a.add and not any(k == "fix" for k, _ in res):
            if any(k == "add" and m.startswith(".beads/") for k, m in res):
                bd_init(repo)
            site().add(repo)
            res = check(repo)
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as e:
        print(f"preflight: {e}", file=sys.stderr)
        return 4
    for k, m in res:
        print(f"{k:<4} {m}")
    kinds = {k for k, _ in res}
    return 4 if "fix" in kinds else 3 if "add" in kinds else 0


if __name__ == "__main__":
    sys.exit(main())
