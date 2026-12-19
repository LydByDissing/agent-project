# [origin ref=llm-dsl-gd64,llm-dsl-3h0c req=REQ-WAYS-OF-WORKING-008,REQ-WAYS-OF-WORKING-014 c4=sdd_skills/ways_of_working_skill]
#   [intent]Checker and tests that docs/ways-of-working/decisions.md history only grows; Reviewed/Status changes of Zone: stop entries are reported for operator confirmation.[/intent]
# [/origin]

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LOG = "docs/ways-of-working/decisions.md"
FIELD = re.compile(r"^(?:-\s+)?(Reviewed|Status):")


def _git(repo, *args):
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed ({r.returncode}): {r.stderr.strip()}")
    return r.stdout


def _exists(repo, rev, path):
    return subprocess.run(["git", "cat-file", "-e", f"{rev}:{path}"], cwd=repo, capture_output=True).returncode == 0


def _show(repo, rev, path):
    """File content at rev, or "" when the file (or the parent commit) does not exist there."""
    return _git(repo, "show", f"{rev}:{path}") if _exists(repo, rev, path) else ""


def _entries(text):
    """List of (start_line_1based, [lines]) per '### ' entry."""
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith("### "):
            out.append((i, []))
        if out:
            out[-1][1].append(line)
    return out


def _has(lines, field, value):
    return any(re.match(rf"^(?:-\s+)?{field}:\s*{value}", l) for l in lines)


def _is_stop(lines):
    return any(re.match(r"^(?:-\s+)?Zone:\s*stop", l) for l in lines)


def check_commit(repo, commit, path=LOG):
    """Return (failures, confirmations) for one commit's change to path."""
    failures, confirm = [], []
    new = _show(repo, commit, path)
    old = _show(repo, f"{commit}^", path)
    diff = _git(repo, "show", "--format=", "-U0", commit, "--", path)
    old_entries = _entries(old)
    removed, added = [], []
    old_no = 0
    for line in diff.splitlines():
        m = re.match(r"^@@ -(\d+)(?:,\d+)? \+\d+", line)
        if m:
            old_no = int(m.group(1))
            continue
        if line.startswith(("---", "+++", "diff ", "index ")):
            continue
        if line.startswith("-"):
            removed.append((old_no, line[1:]))
            old_no += 1
        elif line.startswith("+"):
            added.append(line[1:])
    for no, text in removed:
        m = FIELD.match(text)
        if not m:
            failures.append(f"{commit[:8]}: removed/changed line {no}: {text!r}")
            continue
        if not any(FIELD.match(a) and FIELD.match(a).group(1) == m.group(1) for a in added):
            failures.append(f"{commit[:8]}: {m.group(1)} line {no} removed without replacement")
            continue
        for start, lines in old_entries:
            if start <= no < start + len(lines) and _is_stop(lines):
                confirm.append(
                    f"{commit[:8]}: {m.group(1)} of Zone: stop entry {lines[0]!r} changed; operator must confirm"
                )
    old_heads = {l[0] for _, l in old_entries}
    for _, lines in _entries(new):
        if lines[0] in old_heads or not _is_stop(lines):
            continue
        if not (_has(lines, "Status", "open") and _has(lines, "Reviewed", "pending")):
            failures.append(f"{commit[:8]}: new stop entry {lines[0]!r} must be Status: open, Reviewed: pending")
    return failures, confirm


def check_history(repo, path=LOG):
    failures, confirm = [], []
    commits = _git(repo, "log", "--reverse", "--format=%H", "--", path).split()
    for c in commits:
        f, o = check_commit(repo, c, path)
        failures += f
        confirm += o
    return failures, confirm


# ---- repo test ----

def test_repo_decision_log_only_grows():
    if not (ROOT / LOG).exists():
        pytest.skip("no decisions.md yet")
    failures, _ = check_history(ROOT)
    assert not failures, "\n".join(failures)


# ---- unit tests on a tmp repo ----

ENTRY_A = """### 2026-01-01 A
- Chose: x
- Instead of: y
- Why: because
- Confidence: high
- To undo: revert
- Zone: decide
- Reviewed: pending
- Brief: b
"""
ENTRY_STOP = """### 2026-01-02 S
- Chose: x
- Instead of: y
- Why: because
- Confidence: low
- To undo: revert
- Zone: stop
- Status: open
- Reviewed: pending
- Brief: b
"""


@pytest.fixture
def repo(tmp_path):
    for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", *a], cwd=tmp_path, check=True)
    (tmp_path / "docs/ways-of-working").mkdir(parents=True)
    return tmp_path


def _commit(repo, text):
    (repo / LOG).write_text(text)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "c"], cwd=repo, check=True)


def test_append_passes(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A + "\n" + ENTRY_STOP)
    f, c = check_history(repo)
    assert f == [] and c == []


def test_delete_entry_fails(repo):
    _commit(repo, ENTRY_A + "\n" + ENTRY_STOP)
    _commit(repo, ENTRY_A)
    f, _ = check_history(repo)
    assert any("removed/changed line" in x for x in f)


def test_reword_why_fails(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A.replace("because", "no reason"))
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "removed/changed line" in f[0] and "'- Why: because'" in f[0]


def test_deleted_reviewed_line_of_stop_entry_fails_as_removed_without_replacement(repo):
    _commit(repo, ENTRY_STOP)
    _commit(repo, ENTRY_STOP.replace("- Reviewed: pending\n", ""))
    f, c = check_history(repo)
    assert len(f) == 1
    assert "Reviewed line" in f[0] and "removed without replacement" in f[0]
    assert c == []


def test_stop_entry_pre_agreed_fails(repo):
    _commit(repo, ENTRY_A)
    agreed = ENTRY_STOP.replace("Reviewed: pending", 'Reviewed: agreed ("ok")')
    _commit(repo, ENTRY_A + "\n" + agreed)
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "new stop entry '### 2026-01-02 S' must be Status: open, Reviewed: pending" in f[0]


def test_stop_entry_status_closed_on_creation_fails(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A + "\n" + ENTRY_STOP.replace("Status: open", "Status: closed"))
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "new stop entry '### 2026-01-02 S' must be Status: open, Reviewed: pending" in f[0]


def test_change_reviewed_of_decide_entry_passes(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A.replace("Reviewed: pending", "Reviewed: agreed"))
    f, c = check_history(repo)
    assert f == [] and c == []


def test_change_status_of_stop_entry_reported(repo):
    _commit(repo, ENTRY_STOP)
    _commit(repo, ENTRY_STOP.replace("Status: open", "Status: closed"))
    f, c = check_history(repo)
    assert f == []
    assert len(c) == 1
    assert "Status of Zone: stop entry '### 2026-01-02 S' changed; operator must confirm" in c[0]


def test_change_reviewed_of_stop_entry_reported(repo):
    _commit(repo, ENTRY_STOP)
    _commit(repo, ENTRY_STOP.replace("Reviewed: pending", 'Reviewed: agreed ("yes")'))
    f, c = check_history(repo)
    assert f == []
    assert len(c) == 1
    assert "Reviewed of Zone: stop entry '### 2026-01-02 S' changed; operator must confirm" in c[0]


def test_git_helper_raises_on_nonzero_exit(repo):
    with pytest.raises(RuntimeError, match="failed"):
        _git(repo, "show", "HEAD:nonexistent")

