# [origin ref=llm-dsl-fuuos req=REQ-DECISION-MODEL-001,REQ-DECISION-MODEL-002,REQ-DECISION-MODEL-005,REQ-DECISION-MODEL-006,REQ-DECISION-MODEL-007 c4=sdd_skills/decision_scorer]
#   [intent]Prove the post-review fixes: one shared ID derivation (highest NN + 1), ambiguous reviewed entries counted and named in evaluate, a second context failure skips the entry and the run goes on, series changes keyed by (model, prompt_version) with a device-label warning, README token advice.[/intent]
# [/origin]

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


wd = _load("wow_decider_postfix_under_test", ROOT / "scripts" / "wow_decider.py")
# Reuse the fake server, project builder and eval helpers of the existing suites by loading them as modules.
sys.path.insert(0, str(TESTS))
try:
    import test_wow_decider as base
    import test_wow_decider_eval as evt
    import test_ways_of_working_log as logchk
finally:
    sys.path.remove(str(TESTS))

fake = base.fake
make_fake = base.make_fake
run = base.run
run_io = base.run_io


# ------------------------------------------------------------ F-002 shared ID derivation

def ids(*items):
    return wd.derive_ids([{"date": d, "written": w} for d, w in items])


def test_derive_ids_idless_entry_gets_highest_used_nn_plus_one_not_the_count():
    assert ids(("2026-01-01", "2026-01-01-05"), ("2026-01-01", None)) == ["2026-01-01-05", "2026-01-01-06"]


def test_derive_ids_counts_derived_ids_too_and_keeps_dates_apart():
    assert ids(("2026-01-01", None), ("2026-01-02", None), ("2026-01-01", None)) == [
        "2026-01-01-01", "2026-01-02-01", "2026-01-01-02"]


def test_derive_ids_written_id_of_another_date_does_not_raise_this_dates_counter():
    # negative control: the highest NN is tracked per date
    assert ids(("2026-01-02", "2026-01-01-09"), ("2026-01-02", None)) == ["2026-01-01-09", "2026-01-02-01"]


def test_derive_ids_free_form_written_id_stands_and_does_not_move_the_counter():
    assert ids(("2026-01-01", "D1"), ("2026-01-01", None)) == ["D1", "2026-01-01-01"]


def test_parse_entries_uses_the_spec_rule_and_flags_duplicates_after_derivation():
    text = ("### 2026-01-01 a\n- ID: 2026-01-01-03\n- Reviewed: pending\n\n"
            "### 2026-01-01 b\n- Reviewed: pending\n\n"
            "### 2026-01-01 c\n- ID: 2026-01-01-04\n- Reviewed: pending\n")
    es = wd.parse_entries(text)
    assert [e["id"] for e in es] == ["2026-01-01-03", "2026-01-01-04", "2026-01-01-04"]
    assert [e["ambiguous"] for e in es] == [False, True, True]


def test_log_checker_uses_the_scorers_function(monkeypatch):
    entries = [(1, [(1, "### 2026-01-01 a"), (2, "- ID: 2026-01-01-05")]), (4, [(4, "### 2026-01-01 b")])]
    assert logchk._entry_ids(entries) == wd.derive_ids(
        [{"date": "2026-01-01", "written": "2026-01-01-05"}, {"date": "2026-01-01", "written": None}])
    assert logchk._entry_ids(entries) == ["2026-01-01-05", "2026-01-01-06"]
    monkeypatch.setattr(logchk._WD, "derive_ids", lambda items: ["SENTINEL"])
    assert logchk._entry_ids(entries) == ["SENTINEL"]


# ------------------------------------------------------------ F-001 ambiguous IDs in evaluate

def _dup_repo(tmp_path, dup=True):
    rows = [("u1", "low", "agreed")]
    if dup:
        rows += [("dup", "low", "agreed"), ("dup", "low", "corrected")]
    root, h = evt.build(tmp_path, rows)
    evt.write_scores(root, [evt.line("u1", h, 0, 0.5)])
    return root


def test_evaluate_counts_reviewed_ambiguous_entries_per_group_and_names_their_ids(tmp_path):
    out = evt.ev(_dup_repo(tmp_path)).split("\n")
    assert "ambiguous IDs in decisions.md: dup" in out
    assert "  reviewed entries with ambiguous IDs: 2, of which corrected: 1" in out
    assert "reviewed entries (agreed or corrected): 1; corrected: 0" in out  # they are not scored or counted as reviewed


def test_evaluate_without_ambiguous_ids_prints_neither_line(tmp_path):
    out = evt.ev(_dup_repo(tmp_path, dup=False))
    assert "ambiguous" not in out


def test_evaluate_ambiguity_includes_written_id_clashing_with_a_derived_one(tmp_path):
    # derived id of an ID-less entry equals a written id of a later one: both ambiguous, after derivation
    text = ("# Decisions\n\n### 2026-01-01 a\n- Confidence: low\n- Reviewed: agreed\n\n"
            "### 2026-01-01 b\n- ID: 2026-01-01-01\n- Confidence: low\n- Reviewed: agreed\n")
    root = evt.init_repo(tmp_path)
    evt.commit(root, text.replace("Reviewed: agreed", "Reviewed: pending"), evt.T0, "add")
    evt.commit(root, text, evt.REVIEW_AT, "review")
    assert "ambiguous IDs in decisions.md: 2026-01-01-01" in evt.ev(root)


# ------------------------------------------------------------ F-004 second context failure

@pytest.fixture
def ctx_marker(monkeypatch):
    """The server answers http_ctx for every state that carries CTXFAIL, even after the state was cut."""
    orig = base.wd.Client.ask

    def ask(self, state, t=None):
        if "CTXFAIL" in state:
            raise base.wd.Fail("http_ctx")
        return orig(self, state, t)

    monkeypatch.setattr(base.wd.Client, "ask", ask)


def test_second_ctx_failure_skips_entry_logs_once_and_continues(tmp_path, fake, run, ctx_marker):
    root = base.make_project(tmp_path, fake, [
        base.entry("B1", "big one", extra="CTXFAIL"), base.entry("B2", "big two", extra="CTXFAIL"),
        base.entry("S1", "small")])

    rc, out = run(root)

    assert (rc, out) == (0, "scored 1, skipped 2, failed 0\n")
    assert [s["id"] for s in base.scores(root)] == ["S1"]
    st = json.loads((base.wow_of(root) / ".decider-state").read_text())
    assert {(s["id"], s["reason"]) for s in st["skipped"]} == {("B1", "ctx"), ("B2", "ctx")}
    assert [ln.split()[1] for ln in base.log_lines(root)] == ["ctx"]
    assert "backoff_until" not in st  # not a run failure: no back-off


def test_ctx_skip_is_not_retried_on_the_next_run(tmp_path, fake, run, ctx_marker):
    root = base.make_project(tmp_path, fake, [base.entry("B1", "big", extra="CTXFAIL")])
    run(root)
    st1 = (base.wow_of(root) / ".decider-state").read_text()

    _, out = run(root)

    assert out == "scored 0, skipped 0, failed 0\n" and fake.asks() == []
    assert (base.wow_of(root) / ".decider-state").read_text() == st1


def test_first_ctx_failure_still_retries_with_a_smaller_state_and_scores(tmp_path, fake, run, monkeypatch):
    # negative control: one http_ctx is recovered by the retry, not skipped
    root = base.make_project(tmp_path, fake, [base.entry("R1", "retry")])
    calls = []
    orig = base.wd.Client.ask

    def ask(self, state, t=None):
        calls.append(len(state))
        if len(calls) == 1:
            raise base.wd.Fail("http_ctx")
        return orig(self, state, t)

    monkeypatch.setattr(base.wd.Client, "ask", ask)
    _, out = run(root)
    assert out == "scored 1, skipped 0, failed 0\n" and len(calls) == 2
    assert "retry_ctx" in base.scores(root)[0]["cut"]


# ------------------------------------------------------------ F-005 series by (model, prompt_version)

HEAD = "series changes by (model, prompt_version; first line, then each change of device_label, backend or cfg):"


def _series(tmp_path, specs):
    root, h = evt.build(tmp_path, [(f"e{k}", "low", "agreed") for k in range(len(specs))])
    evt.write_scores(root, [evt.line(f"e{k}", h, k, 0.5, **o) for k, o in enumerate(specs)])
    return evt.ev(root).split("\n")


def test_series_lists_device_label_backend_and_cfg_changes_with_line_numbers(tmp_path):
    out = _series(tmp_path, [{}, {"device": "cpu"}, {"device": "cpu", "backend": "studio"}, {"device": "cpu", "backend": "studio", "cfg": "c2"}])
    i = out.index(HEAD)
    assert out[i + 1:i + 5] == [
        "  m1 / v1: 3 change(s)",
        "    line 2: device_label xpu -> cpu",
        "    line 3: backend llama -> studio",
        "    line 4: cfg c1 -> c2"]


def test_series_without_changes_says_no_change_and_models_are_separate_series(tmp_path):
    out = _series(tmp_path, [{}, {"model": "m2", "device": "cpu", "cfg": "c9"}, {}])
    i = out.index(HEAD)
    assert out[i + 1:i + 3] == ["  m1 / v1: no change", "  m2 / v1: no change"]


def test_device_change_without_a_label_is_shown_as_none(tmp_path):
    out = _series(tmp_path, [{}, {"device": None}])
    assert "    line 2: device_label xpu -> (none)" in out


def test_evaluate_warns_when_valid_scores_span_two_device_labels(tmp_path):
    out = _series(tmp_path, [{}, {"device": "cpu"}])
    assert any(x.startswith("warning: valid scores of reviewed entries span 2 device labels (cpu, xpu)") for x in out)


def test_evaluate_does_not_warn_for_a_single_device_label(tmp_path):
    # negative control
    out = _series(tmp_path, [{}, {"cfg": "c2"}])
    assert not any(x.startswith("warning:") for x in out)


# ------------------------------------------------------------ F-003 README

def test_readme_recommends_project_env_over_shell_and_warns_about_agent_environment():
    txt = " ".join((ROOT / "README.md").read_text().split())
    assert "project-root `.env` (git-ignored, read only by the scorer and compose)" in txt
    assert "Prefer that over exporting them in your shell" in txt
    assert "a token in the agent's environment is readable by the agent (`env`, `printenv`)" in txt
    assert "in the operator's environment or together" not in txt
