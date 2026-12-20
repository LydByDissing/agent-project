# [origin ref=llm-dsl-1gqio,llm-dsl-97g1j req=REQ-DECISION-MODEL-001,REQ-DECISION-MODEL-002,REQ-DECISION-MODEL-006 c4=sdd_skills/decision_scorer]
#   [intent]Prove fix round 2: one shared ID-line extraction used by scorer and log checker (invalid IDs flagged), and per-entry failures skipped after three repeats while run-level failures keep the back-off.[/intent]
# [/origin]

import json
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
try:
    import test_wow_decider as base
    import test_ways_of_working_log as logchk
finally:
    sys.path.remove(str(TESTS))

wd = base.wd
fake = base.fake
make_fake = base.make_fake
run = base.run
run_io = base.run_io


# ------------------------------------------------------------ 079 shared ID extraction

def _body(id_line):
    return f"### 2026-02-01 t\n{id_line}- Chose: x\n- Zone: decide\n- Reviewed: pending\n"


CASES = [
    ("- ID: 2026-02-01-03\n", "2026-02-01-03", True, True),
    ("- **ID:** 2026-02-01-03\n", "2026-02-01-03", True, False),
    ("* ID: 2026-02-01-03\n", "2026-02-01-03", True, False),
    ("- id: 2026-02-01-03\n", "2026-02-01-03", True, False),
    ("- ID: 2026-02-01-03b\n", "2026-02-01-03b", False, False),
    ("- ID: 2026-02-01-003\n", "2026-02-01-003", False, False),
    ("- ID: 2026-02-01-03\n- ID: 2026-02-01-09\n", "2026-02-01-03", True, True),
    ("- ID: D1\n- ID: 2026-02-01-09\n", "D1", False, False),
    ("- ID: 2026-02-01-3\n", "2026-02-01-3", False, False),
]


@pytest.mark.parametrize("line,written,valid,exact", CASES)
def test_scorer_reads_the_first_id_line_with_one_normalisation(line, written, valid, exact):
    e = wd.parse_entries(_body(line))[0]
    assert e["written"] == written
    assert wd.id_valid(e["written"]) is valid
    # free-form IDs without a date prefix stand as written (existing behaviour); dated-but-malformed are invalid
    freeform = not written.startswith("2026-")
    assert e["invalid_id"] is (not valid and not freeform) and e["ambiguous"] is e["invalid_id"]


def _commit(repo, text):
    p = repo / logchk.LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c"], cwd=repo, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


@pytest.mark.parametrize("line,written,valid,exact", CASES)
def test_checker_and_scorer_agree_on_every_id_form(tmp_path, line, written, valid, exact):
    text = "# D\n\n" + _body(line)
    es = wd.parse_entries(text)
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    _commit(repo, "# D\n\n")
    c = _commit(repo, text)
    failures, _ = logchk.check_commit(repo, c)
    id_fail = [f for f in failures if "ID line" in f]
    assert (not id_fail) is exact
    # the checker derives the same id as the scorer
    _, ents = logchk._entries(text)
    assert logchk._entry_ids(ents) == [e["id"] for e in es]


def test_checker_id_derivation_goes_through_the_shared_function(monkeypatch):
    # negative control: if the shared extraction changes, the checker follows
    _, ents = logchk._entries("### 2026-02-01 t\n- ID: 2026-02-01-03\n")
    assert logchk._entry_ids(ents) == ["2026-02-01-03"]
    monkeypatch.setattr(logchk._WD, "id_field", lambda lines: (lines[0], "2026-02-01-77"))
    assert logchk._entry_ids(ents) == ["2026-02-01-77"]


def test_scorer_skips_invalid_id_entry_logs_it_once_and_scores_the_next(tmp_path, fake, run):
    root = base.make_project(tmp_path, fake, [base.entry("2026-02-01-03b", "bad"), base.entry("OK1", "good")])
    _, out = run(root)
    assert out == "scored 1, skipped 1, failed 0\n"
    assert [s["id"] for s in base.scores(root)] == ["OK1"]
    st = json.loads((base.wow_of(root) / ".decider-state").read_text())
    assert [(s["id"], s["reason"]) for s in st["skipped"]] == [("2026-02-01-03b", "invalid_id")]
    run(root)
    assert [ln.split()[1] for ln in base.log_lines(root)] == ["invalid_id"]


def test_well_formed_exact_id_is_scored_negative_control(tmp_path, fake, run):
    root = base.make_project(tmp_path, fake, [base.entry("2026-02-01-03", "fine")])
    _, out = run(root)
    assert out == "scored 1, skipped 0, failed 0\n"


# ------------------------------------------------------------ 081 per-entry failures

@pytest.fixture
def bad_marker(monkeypatch):
    """Entries carrying BADMARK fail with the kind in `kinds[0]`; others are served normally."""
    kinds = ["conn"]
    orig = wd.Client.ask

    def ask(self, state, t=None):
        if "BADMARK" in state:
            raise wd.Fail(kinds[0])
        return orig(self, state, t)

    monkeypatch.setattr(wd.Client, "ask", ask)
    return kinds


def _state(root):
    return json.loads((base.wow_of(root) / ".decider-state").read_text())


def _add(root, *entries):
    p = base.wow_of(root) / "decisions.md"
    p.write_text(p.read_text() + "".join(entries))


def _skipped(root):
    return [(s["id"], s["reason"]) for s in _state(root).get("skipped", [])]


@pytest.mark.parametrize("kind", ["conn", "json", "http_400", "http_404", "http_422"])
def test_bad_entry_with_a_scoring_server_is_skipped_on_third_run_and_later_entries_scored(tmp_path, fake, run, bad_marker, kind):
    bad_marker[0] = kind
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("G1", "good")])
    outs = [run(root)[1]]
    assert list(_state(root)["entry_fails"].values()) == [1]
    for i in (2, 3):
        _add(root, base.entry(f"G{i}", "good"))
        outs.append(run(root)[1])
    assert outs == ["scored 1, skipped 0, failed 0\n"] * 2 + ["scored 1, skipped 1, failed 0\n"]
    assert [s["id"] for s in base.scores(root)] == ["G1", "G2", "G3"]
    st = _state(root)
    assert _skipped(root) == [("B1", kind)]
    assert "backoff_until" not in st
    assert [ln.split()[1] for ln in base.log_lines(root)].count(f"entry_{kind}") == 1
    _add(root, base.entry("G4", "good"))
    assert run(root)[1] == "scored 1, skipped 0, failed 0\n"


@pytest.mark.parametrize("kind", ["conn", "json", "http_400"])
def test_bad_entry_after_a_good_one_is_charged_in_the_same_run(tmp_path, fake, run, bad_marker, kind):
    bad_marker[0] = kind
    root = base.make_project(tmp_path, fake, [base.entry("G1", "good"), base.entry("B1", "bad", extra="BADMARK")])
    assert run(root)[1] == "scored 1, skipped 0, failed 0\n"
    assert list(_state(root)["entry_fails"].values()) == [1]


@pytest.mark.parametrize("kind", ["conn", "json", "http_400"])
def test_only_failing_entries_with_no_proof_are_run_level_and_never_counted(tmp_path, fake, run, bad_marker, kind):
    bad_marker[0] = kind
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK")])
    outs = [run(root)[1] for _ in range(6)]
    assert outs == ["scored 0, skipped 0, failed 1\n"] * 6
    st = _state(root)
    assert st.get("skipped", []) == [] and st["entry_fails"] == {} and st["backoff_until"] > 0


def test_two_failing_entries_in_a_row_are_run_level_not_charged(tmp_path, fake, run, bad_marker):
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("B2", "bad", extra="BADMARK"), base.entry("G1", "good")])
    outs = [run(root)[1] for _ in range(6)]
    assert outs == ["scored 0, skipped 0, failed 1\n"] * 6
    assert base.scores(root) == [] and _state(root).get("skipped", []) == [] and _state(root)["entry_fails"] == {}


def test_run_wide_timeout_never_skips_any_entry_over_six_runs(tmp_path, fake, run):
    fake.ask_sleep = 1.5
    root = base.make_project(tmp_path, fake, [base.entry("S1", "a"), base.entry("S2", "b")], cfg={"timeout_s": 0.3})
    outs = [run(root)[1] for _ in range(6)]
    assert outs == ["scored 0, skipped 0, failed 1\n"] * 6
    st = _state(root)
    assert st.get("skipped", []) == [] and st["entry_fails"] == {} and base.scores(root) == []
    fake.ask_sleep = 0
    assert run(root)[1] == "scored 2, skipped 0, failed 0\n"


def test_run_level_failure_resets_all_entry_failure_counts(tmp_path, fake, run, bad_marker):
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("G1", "good")])
    run(root)
    _add(root, base.entry("G2", "good"))
    run(root)
    assert list(_state(root)["entry_fails"].values()) == [2]
    fake.mode = "500"
    _add(root, base.entry("G3", "good"))
    assert run(root)[1] == "scored 0, skipped 0, failed 1\n"
    assert _state(root)["entry_fails"] == {}
    fake.mode = "ok"
    _add(root, base.entry("G4", "good"))
    run(root)
    assert list(_state(root)["entry_fails"].values()) == [1] and _skipped(root) == []


def test_without_the_reset_two_failures_plus_one_would_skip_negative_control(tmp_path, fake, run, bad_marker):
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("G1", "good")])
    for i in (2, 3):
        run(root)
        _add(root, base.entry(f"G{i}", "good"))
    assert _skipped(root) == []
    run(root)
    assert _skipped(root) == [("B1", "conn")]


def _skip_b1(root, fake, run):
    for i in (2, 3, 4):
        run(root)
        _add(root, base.entry(f"G{i}", "good"))
    assert _skipped(root) == [("B1", "conn")]


def test_entry_skip_records_the_score_line_identity(tmp_path, fake, run, bad_marker):
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("G1", "good")])
    _skip_b1(root, fake, run)
    rec = _state(root)["skipped"][0]
    last = base.scores(root)[-1]
    assert (rec["cfg"], rec["model"], rec["device"]) == (last["cfg"], "kev", last["device"])


def _alter(root, fake, change):
    if change == "cfg":
        c = json.loads((base.wow_of(root) / "decider.json").read_text())
        c["prompt_version"] = "pv2"
        (base.wow_of(root) / "decider.json").write_text(json.dumps(c))
    elif change == "model":
        fake.alias = "other-alias"
    elif change == "device":
        fake.devices = ["cpu"]


@pytest.mark.parametrize("change", ["cfg", "model", "device"])
def test_entry_skip_is_retried_when_cfg_model_or_device_changes(tmp_path, fake, run, bad_marker, change):
    fake.llama = change == "model"
    cfg = base.LLAMA if change == "model" else None
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("G1", "good")], cfg=cfg)
    _skip_b1(root, fake, run)
    _alter(root, fake, change)
    run(root)
    assert _skipped(root) == []
    assert list(_state(root)["entry_fails"].values()) == [1]


@pytest.mark.parametrize("change", ["none", "unrelated_cfg_key"])
def test_entry_skip_stays_when_identity_is_unchanged_negative_control(tmp_path, fake, run, bad_marker, change):
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("G1", "good")])
    _skip_b1(root, fake, run)
    if change == "unrelated_cfg_key":
        c = json.loads((base.wow_of(root) / "decider.json").read_text())
        c["timeout_s"] = 4
        (base.wow_of(root) / "decider.json").write_text(json.dumps(c))
    run(root)
    assert _skipped(root) == [("B1", "conn")]
    assert _state(root)["entry_fails"] == {}


def test_non_entry_skips_are_not_retried_on_identity_change(tmp_path, fake, run):
    root = base.make_project(tmp_path, fake, [base.entry("2026-02-01-03b", "bad"), base.entry("G1", "good")])
    run(root)
    _alter(root, fake, "cfg")
    run(root)
    assert _skipped(root) == [("2026-02-01-03b", "invalid_id")]


def test_transient_single_failure_is_retried_not_skipped_negative_control(tmp_path, fake, run, monkeypatch):
    root = base.make_project(tmp_path, fake, [base.entry("T1", "transient")])
    orig = wd.Client.ask
    calls = []

    def ask(self, state, t=None):
        calls.append(1)
        if len(calls) == 1:
            raise wd.Fail("conn")
        return orig(self, state, t)

    monkeypatch.setattr(wd.Client, "ask", ask)
    assert run(root)[1] == "scored 0, skipped 0, failed 1\n"
    assert run(root)[1] == "scored 1, skipped 0, failed 0\n"
    assert [s["id"] for s in base.scores(root)] == ["T1"]
    st = _state(root)
    assert st["skipped"] == [] and st["entry_fails"] == {}


def test_failure_counter_does_not_accumulate_across_a_success(tmp_path, fake, run, monkeypatch):
    root = base.make_project(tmp_path, fake, [base.entry("T1", "x")])
    orig = wd.Client.ask
    seq = ["conn", "conn", None]

    def ask(self, state, t=None):
        k = seq.pop(0) if seq else None
        if k:
            raise wd.Fail(k)
        return orig(self, state, t)

    monkeypatch.setattr(wd.Client, "ask", ask)
    run(root), run(root)
    assert run(root)[1] == "scored 1, skipped 0, failed 0\n"


def test_malformed_model_output_counts_as_entry_failure(tmp_path, fake, run, monkeypatch):
    root = base.make_project(tmp_path, fake, [base.entry("M1", "m", extra="BADMARK"), base.entry("G1", "good")])
    orig = wd.Client.ask

    def ask(self, state, t=None):
        r = orig(self, state, t)
        return {"answers": {}} if "BADMARK" in state else r

    monkeypatch.setattr(wd.Client, "ask", ask)
    outs = [run(root)[1]]
    for i in (2, 3):
        _add(root, base.entry(f"G{i}", "good"))
        outs.append(run(root)[1])
    assert outs[2] == "scored 1, skipped 1, failed 0\n"
    assert _state(root)["skipped"][0]["reason"] == "json"


@pytest.mark.parametrize("kind", ["http_401", "http_403", "http_500", "http_503"])
def test_run_level_http_failures_never_skip_the_entry(tmp_path, fake, run, bad_marker, kind):
    bad_marker[0] = kind
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad", extra="BADMARK"), base.entry("G1", "good")])
    outs = [run(root)[1] for _ in range(5)]
    assert outs == ["scored 0, skipped 0, failed 1\n"] * 5
    st = _state(root)
    assert st.get("skipped", []) == [] and st.get("entry_fails", {}) == {}
    assert st["backoff_until"] > 0 and base.scores(root) == []


def test_401_from_the_real_server_stays_run_level(tmp_path, fake, run, monkeypatch):
    root = base.make_project(tmp_path, fake, [base.entry("B1", "bad")])
    orig = wd.Client.call

    def call(self, path, body=None, auth=True, timeout=None):
        if path == "/v1/systemone":
            raise wd.Fail("http_401")
        return orig(self, path, body, auth, timeout)

    monkeypatch.setattr(wd.Client, "call", call)
    for _ in range(4):
        assert run(root)[1] == "scored 0, skipped 0, failed 1\n"
    assert _state(root).get("skipped", []) == []


def test_conn_before_any_answer_stays_run_level(tmp_path, fake, run):
    root = base.make_project(tmp_path, fake, cfg={"port": base.closed_port()})
    outs = [run(root)[1] for _ in range(4)]
    assert outs == ["scored 0, skipped 0, failed 1\n"] * 4
    assert _state(root).get("skipped", []) == []


def test_no_token_stays_run_level(tmp_path, fake, run):
    root = base.make_project(tmp_path, fake)
    outs = [run(root, token=None)[1] for _ in range(4)]
    assert outs == ["scored 0, skipped 0, failed 1\n"] * 4
    assert _state(root).get("skipped", []) == []
