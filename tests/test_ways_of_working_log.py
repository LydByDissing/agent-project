# [origin ref=llm-dsl-gd64,llm-dsl-3h0c,llm-dsl-95ea,llm-dsl-3ctpf,llm-dsl-fuuos,llm-dsl-1gqio req=REQ-WAYS-OF-WORKING-008,REQ-WAYS-OF-WORKING-014,REQ-DECISION-MODEL-001 c4=sdd_skills/ways_of_working_skill]
#   [intent]Checker and tests that docs/ways-of-working/decisions.md history only grows; Reviewed/Status changes of Zone: stop entries are reported for operator confirmation.[/intent]
# [/origin]

import difflib
import importlib.util
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LOG = "docs/ways-of-working/decisions.md"
_spec = importlib.util.spec_from_file_location("wow_decider_for_log_check", ROOT / "scripts" / "wow_decider.py")
_WD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_WD)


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
    """(preamble_lines, [(start_line_1based, [(line_no, text)])]) per '### ' entry; blank lines dropped."""
    pre, out = [], []
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith("### "):
            out.append((i, []))
        if not line.strip():
            continue
        (out[-1][1] if out else pre).append((i, line))
    return pre, out


def _norm(line):
    """Markdown-stripped text: drop ** and _ emphasis and any -,*,+ bullet; surrounding space trimmed."""
    return re.sub(r"^[-*+]\s+", "", line.replace("*", "").replace("_", "").strip()).strip()


def _field(line):
    """(name, value) of a Reviewed:/Status: line, normalised for markdown, bullet and case; else None."""
    m = re.match(r"^(reviewed|status):\s*(.*?)\s*$", _norm(line), re.IGNORECASE)
    return (m.group(1).lower(), m.group(2)) if m else None


def _has(lines, field, value):
    return any(_field(t) and _field(t)[0] == field and _field(t)[1].lower() == value for _, t in lines)


def _is_stop(lines):
    return any(re.match(r"^zone:.*stop", _norm(t), re.IGNORECASE) for _, t in lines)


def _count(lines, name):
    return sum(1 for _, t in lines if _field(t) and _field(t)[0] == name)


_TEMPLATE_LINE = re.compile(
    r"^- (zone: (decide|stop)|status: (open|closed)|reviewed: (pending|(agreed|corrected)( \(.*\))?))$", re.IGNORECASE
)


def _non_template(lines):
    """Lines of an entry that look like Zone/Status/Reviewed fields but do not match the template form."""
    return [
        (no, t) for no, t in lines[1:]
        if re.match(r"^(zone|status|reviewed)", _norm(t), re.IGNORECASE) and not _TEMPLATE_LINE.match(t.strip())
    ]


def _compare_entry(c, old_start, old, new, failures, confirm):
    """Old entry must equal new entry line by line; only Reviewed/Status values may change in place."""
    heading = old[0][1]
    stop = _is_stop(old)
    ot, nt = [t for _, t in old], [t for _, t in new]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ot, nt, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        olds, news = old[i1:i2], new[j1:j2]
        for k in range(max(len(olds), len(news))):
            o = olds[k] if k < len(olds) else None
            n = news[k] if k < len(news) else None
            fo = _field(o[1]) if o else None
            fn = _field(n[1]) if n else None
            if o and n and fo and fn and fo[0] == fn[0]:
                if stop:
                    confirm.append(
                        f"{c}: {fo[0].capitalize()} of Zone: stop entry {heading!r} changed; operator must confirm"
                    )
            elif o:
                if fo and not n:
                    failures.append(f"{c}: {fo[0].capitalize()} line {o[0]} removed without replacement")
                else:
                    failures.append(f"{c}: removed/changed line {o[0]}: {o[1]!r}")
            elif fn:
                failures.append(f"{c}: {fn[0].capitalize()} line added to existing entry {heading!r} without replacing one")
            else:
                failures.append(f"{c}: line added inside existing entry {heading!r}")


def _entry_ids(entries):
    """Per entry the ID, derived by the scorer's own rule (scripts/wow_decider.derive_ids): the written
    '- ID: <date>-<NN>' line, else the highest NN used so far on the heading's date + 1."""
    items = []
    for _, lines in entries:
        idf = _WD.id_field([t for _, t in lines[1:]])
        written = idf[1] if idf else None
        d = re.match(r"^###\s+(\d{4}-\d{2}-\d{2})\b", lines[0][1])
        items.append({"date": d.group(1) if d else None, "written": written})
    return _WD.derive_ids(items)


def check_commit(repo, commit, path=LOG):
    """Return (failures, confirmations) for one commit's change to path."""
    failures, confirm = [], []
    c = commit[:8]
    old_pre, old_entries = _entries(_show(repo, f"{commit}^", path))
    new_pre, new_entries = _entries(_show(repo, commit, path))
    n_old = len(old_entries)
    if old_pre or old_entries:
        _compare_entry(c, 0, [(0, "<preamble>")] + old_pre, [(0, "<preamble>")] + new_pre, failures, confirm)
    for i, (start, old) in enumerate(old_entries):
        if i >= len(new_entries):
            failures += [f"{c}: removed/changed line {no}: {t!r}" for no, t in old]
            continue
        _compare_entry(c, start, old, new_entries[i][1], failures, confirm)
    for i, (_, lines) in enumerate(new_entries):
        if i >= n_old:
            for no, t in _non_template(lines):
                failures.append(f"{c}: non-template field line {no} in entry {lines[0][1]!r}: {t!r}")
            for name in ("reviewed", "status"):
                if _count(lines, name) > 1:
                    failures.append(f"{c}: duplicate {name.capitalize()} field in entry {lines[0][1]!r}")
            if _is_stop(lines) and not (
                _count(lines, "status") == 1 and _count(lines, "reviewed") == 1
                and _has(lines, "status", "open") and _has(lines, "reviewed", "pending")
            ):
                failures.append(f"{c}: new stop entry {lines[0][1]!r} must be Status: open, Reviewed: pending")
    for i, (_, lines) in enumerate(new_entries):
        if i >= n_old:
            idf = _WD.id_field([t for _, t in lines[1:]])
            if idf and not (_WD.id_valid(idf[1]) and idf[0].strip() == f"- ID: {idf[1]}"):
                failures.append(f"{c}: ID line {idf[0]!r} in entry {lines[0][1]!r} is not exactly '- ID: YYYY-MM-DD-NN'")
    ids = _entry_ids(new_entries)
    for i, eid in enumerate(ids):
        if eid is not None and i >= n_old and eid in ids[:i]:
            failures.append(f"{c}: duplicate ID {eid} in entry {new_entries[i][1][0][1]!r}")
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



def test_reviewed_line_inserted_in_existing_stop_entry_fails(repo):
    _commit(repo, ENTRY_STOP)
    _commit(repo, ENTRY_STOP.replace("- Reviewed: pending\n", '- Reviewed: pending\n- Reviewed: agreed ("ok")\n'))
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "Reviewed line added to existing entry '### 2026-01-02 S' without replacing one" in f[0]


def test_status_line_inserted_in_existing_stop_entry_fails(repo):
    _commit(repo, ENTRY_STOP)
    _commit(repo, ENTRY_STOP.replace("- Status: open\n", "- Status: open\n- Status: closed\n"))
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "Status line added to existing entry '### 2026-01-02 S' without replacing one" in f[0]


def test_other_line_inserted_in_existing_entry_fails(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A + "- Note: sneaky\n")
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "line added inside existing entry '### 2026-01-01 A'" in f[0]


def test_duplicate_reviewed_field_in_new_entry_fails(repo):
    _commit(repo, ENTRY_A)
    dup = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-03 D") + "- Reviewed: agreed\n"
    _commit(repo, ENTRY_A + "\n" + dup)
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "duplicate Reviewed field in entry '### 2026-01-03 D'" in f[0]


def test_new_pre_agreed_stop_entry_with_old_heading_fails(repo):
    _commit(repo, ENTRY_STOP)
    agreed = ENTRY_STOP.replace("Reviewed: pending", 'Reviewed: agreed ("ok")')
    _commit(repo, ENTRY_STOP + "\n" + agreed)
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "new stop entry '### 2026-01-02 S' must be Status: open, Reviewed: pending" in f[0]


def test_heading_inserted_inside_last_stop_entry_fails(repo):
    _commit(repo, ENTRY_STOP)
    sneaky = ENTRY_STOP.replace(
        "- Status: open\n- Reviewed: pending\n",
        "- Status: closed\n- Reviewed: agreed (\"ok\")\n### 2026-01-02 S\n- Status: open\n- Reviewed: pending\n",
    )
    _commit(repo, sneaky)
    f, _ = check_history(repo)
    assert f
    assert any("removed/changed line" in x for x in f)


def test_entry_inserted_between_existing_entries_fails(repo):
    _commit(repo, ENTRY_A + "\n" + ENTRY_STOP)
    mid = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-01 M")
    _commit(repo, ENTRY_A + "\n" + mid + "\n" + ENTRY_STOP)
    f, _ = check_history(repo)
    assert f
    assert any("removed/changed line" in x or "line added inside existing entry" in x for x in f)


def test_new_stop_entry_capitalised_zone_pre_agreed_fails(repo):
    _commit(repo, ENTRY_A)
    agreed = ENTRY_STOP.replace("Zone: stop", "Zone: Stop").replace("Reviewed: pending", 'Reviewed: agreed ("ok")')
    _commit(repo, ENTRY_A + "\n" + agreed)
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "new stop entry '### 2026-01-02 S' must be Status: open, Reviewed: pending" in f[0]


def test_new_stop_entry_reviewed_pending_prefix_fails(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A + "\n" + ENTRY_STOP.replace("Reviewed: pending", "Reviewed: pending-ish"))
    f, _ = check_history(repo)
    assert len(f) == 2
    assert "non-template field line" in f[0] and "'- Reviewed: pending-ish'" in f[0]
    assert "new stop entry '### 2026-01-02 S' must be Status: open, Reviewed: pending" in f[1]


def test_star_bullet_and_lowercase_field_insert_fails(repo):
    _commit(repo, ENTRY_STOP)
    _commit(repo, ENTRY_STOP.replace("- Reviewed: pending\n", '- Reviewed: pending\n* reviewed: agreed ("ok")\n'))
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "Reviewed line added to existing entry '### 2026-01-02 S' without replacing one" in f[0]


def test_in_place_change_with_lowercase_field_and_no_bullet_reported(repo):
    _commit(repo, ENTRY_STOP)
    _commit(repo, ENTRY_STOP.replace("- Status: open", "status: closed"))
    f, c = check_history(repo)
    assert f == []
    assert len(c) == 1 and "Status of Zone: stop entry" in c[0]


def _nt_msg(f, text):
    return any("non-template field line" in x and repr(text) in x for x in f)


def test_new_stop_entry_bold_zone_pre_agreed_fails(repo):
    _commit(repo, ENTRY_A)
    sneaky = ENTRY_STOP.replace("- Zone: stop", "- **Zone:** stop").replace("Reviewed: pending", 'Reviewed: agreed ("ok")')
    _commit(repo, ENTRY_A + "\n" + sneaky)
    f, _ = check_history(repo)
    assert _nt_msg(f, "- **Zone:** stop")
    assert any("new stop entry '### 2026-01-02 S' must be Status: open, Reviewed: pending" in x for x in f)


def test_new_stop_entry_zone_with_suffix_fails(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A + "\n" + ENTRY_STOP.replace("Zone: stop", "Zone: stop (security)"))
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "non-template field line" in f[0] and "'- Zone: stop (security)'" in f[0]


def test_new_stop_entry_plus_bullet_zone_fails(repo):
    _commit(repo, ENTRY_A)
    _commit(repo, ENTRY_A + "\n" + ENTRY_STOP.replace("- Zone: stop", "+ Zone: stop"))
    f, _ = check_history(repo)
    assert len(f) == 1
    assert "non-template field line" in f[0] and "'+ Zone: stop'" in f[0]


def test_bold_reviewed_duplicate_in_new_entry_fails(repo):
    _commit(repo, ENTRY_A)
    dup = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-03 D") + "- **Reviewed:** agreed\n"
    _commit(repo, ENTRY_A + "\n" + dup)
    f, _ = check_history(repo)
    assert _nt_msg(f, "- **Reviewed:** agreed")
    assert "duplicate Reviewed field in entry '### 2026-01-03 D'" in "\n".join(f)


def test_duplicate_written_id_in_new_entry_fails(repo):
    a = ENTRY_A.replace("- Chose", "- ID: 2026-01-01-01\n- Chose")
    _commit(repo, a)
    dup = a.replace("### 2026-01-01 A", "### 2026-01-01 B")
    _commit(repo, a + "\n" + dup)
    f, _ = check_history(repo)
    assert len(f) == 1 and "duplicate ID 2026-01-01-01 in entry '### 2026-01-01 B'" in f[0]


def test_written_id_equal_to_derived_id_fails(repo):
    _commit(repo, ENTRY_A)  # no ID: derived 2026-01-01-01
    b = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-01 B").replace("- Chose", "- ID: 2026-01-01-01\n- Chose")
    _commit(repo, ENTRY_A + "\n" + b)
    f, _ = check_history(repo)
    assert len(f) == 1 and "duplicate ID 2026-01-01-01" in f[0]


def test_distinct_written_ids_pass(repo):
    a = ENTRY_A.replace("- Chose", "- ID: 2026-01-01-01\n- Chose")
    b = a.replace("### 2026-01-01 A", "### 2026-01-01 B").replace("-01\n", "-02\n")
    _commit(repo, a)
    _commit(repo, a + "\n" + b)
    f, _ = check_history(repo)
    assert f == []


def test_new_entry_with_id_one_above_the_highest_used_for_the_date_passes(repo):
    a = ENTRY_A  # no ID: derived 2026-01-01-01
    b = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-01 B").replace("- Chose", "- ID: 2026-01-01-03\n- Chose")
    c = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-01 C").replace("- Chose", "- ID: 2026-01-01-04\n- Chose")
    _commit(repo, a + "\n" + b)
    _commit(repo, a + "\n" + b + "\n" + c)
    f, _ = check_history(repo)
    assert f == []


def test_new_entry_without_id_after_a_written_id_derives_highest_plus_one_and_clashes_with_a_later_same_id(repo):
    b = ENTRY_A.replace("- Chose", "- ID: 2026-01-01-05\n- Chose")
    _commit(repo, b)
    derived = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-01 B")  # derives ...-06
    clash = ENTRY_A.replace("### 2026-01-01 A", "### 2026-01-01 C").replace("- Chose", "- ID: 2026-01-01-06\n- Chose")
    _commit(repo, b + "\n" + derived)
    _commit(repo, b + "\n" + derived + "\n" + clash)
    f, _ = check_history(repo)
    assert len(f) == 1 and "duplicate ID 2026-01-01-06 in entry '### 2026-01-01 C'" in f[0]
