# [origin ref=llm-dsl-tcind,llm-dsl-3ctpf req=REQ-DECISION-MODEL-007,REQ-DECISION-MODEL-009 c4=sdd_skills/decision_scorer]
#   [intent]Prove `wow_decider.py evaluate` is a fair, tamper-evident comparison: only agreed/corrected entries, only scores hash-chained, committed before the review commit and non-back-dated, groups never mixed, hand-computed top-20% hits, flagged views, loud about skipped/unscored entries and series changes, and honest ("too little data", "not run") when it cannot conclude.[/intent]
# [/origin]

import importlib.util
import json
import math
import os
import subprocess
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("wow_decider_eval_under_test", ROOT / "scripts" / "wow_decider.py")
wd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wd)

TOKEN = "fake-token-Zq81xK55mmAB"
NOW = 1_800_000_000.0
T0 = 1_700_000_000
REVIEW_AT = T0 + 1000
BASELINE = "Qwen/Qwen3-0.6B"
NOT_RUN = "not run (baseline model not served here; loading it is a Stop action)"
DEC = "docs/ways-of-working/decisions.md"
WOW = "docs/ways-of-working"


@pytest.fixture(autouse=True)
def _no_real_server(monkeypatch):
    monkeypatch.delenv("WOW_DECIDER_TOKEN", raising=False)
    monkeypatch.delenv("WOW_DECIDER_PORT", raising=False)


# ---------------------------------------------------------------- helpers

def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git(root, *args, when=None):
    env = {**os.environ}
    if when is not None:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"@{when} +0000"
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                   cwd=root, env=env, check=True, capture_output=True)


def text_of(entries):
    out = ["# Decisions", ""]
    for eid, conf, rev, *rest in entries:
        body = rest[0] if rest else "body"
        out += [f"### 2026-01-01 title-{eid}", f"- ID: {eid}", f"- Confidence: {conf}", f"- Reviewed: {rev}", f"- Body: {body}", ""]
    return "\n".join(out)


def hashes(text):
    return {e["id"]: e["hash"] for e in wd.parse_entries(text)}


def commit(root, text, when, msg="c"):
    p = root / DEC
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    git(root, "add", DEC)
    git(root, "commit", "-q", "-m", msg, when=when)


def init_repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    (root / WOW).mkdir(parents=True, exist_ok=True)
    set_port(root, 9)
    return root


def set_port(root, port):
    (root / WOW / "decider.json").write_text(json.dumps({
        "host": "127.0.0.1", "port": port, "model": "default", "max_input_chars": 4000,
        "prompt_version": "v1", "timeout_s": 5}))


def build(tmp_path, entries):
    """entries: (id, conf, reviewed). Commit 1 (T0): all pending. Commit 2 (REVIEW_AT): reviewed statuses."""
    root = init_repo(tmp_path)
    commit(root, text_of([(i, c, "pending") for i, c, _ in entries]), T0, "add")
    reviewed = text_of(entries)
    commit(root, reviewed, REVIEW_AT, "review")
    return root, hashes(reviewed)


def line(eid, h, k, p, **over):
    base = {"backend": "llama", "cfg": "c1", "id": eid, "entry_hash": h[eid] if isinstance(h, dict) else h,
            "time": iso(T0 + 10 + k), "model": "m1", "device": "xpu", "prompt_version": "v1",
            "answers": {"would_correct": {"p": p}}, "input_tokens": 10, "latency_ms": 5, "cut": [],
            "flagged": False, "state": f"state-{eid}"}
    base.update(over)
    return base


def write_scores(root, lines):
    prev = "genesis"
    raws = []
    for ln in lines:
        d = dict(ln)
        d.setdefault("prev", prev)
        raw = json.dumps(d, sort_keys=True).encode()
        raws.append(raw)
        prev = wd.sha(raw)
    (root / WOW / "scores.jsonl").write_bytes(b"\n".join(raws) + b"\n")


def ev(root, env=None):
    return wd.evaluate(root, env)


class FakeLlm:
    def __init__(self):
        self.requests = []
        self.models = [BASELINE]
        self.chat_status = 200
        self.probs = {}
        self.texts = {}
        self.text = None
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                ...

            def reply(self, code, obj):
                b = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                fake.requests.append(("GET", self.path, None, self.headers.get("Authorization")))
                self.reply(200, {"data": [{"id": m} for m in fake.models]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
                fake.requests.append(("POST", self.path, body, self.headers.get("Authorization")))
                if fake.chat_status != 200:
                    return self.reply(fake.chat_status, {"error": "boom"})
                content = body["messages"][0]["content"]
                state = content.split("\n\n", 1)[1]  # exact stored state, after the question
                p = fake.probs.get(state, 0.0)
                reply = fake.texts.get(state, fake.text if fake.text is not None else str(p))
                self.reply(200, {"choices": [{"message": {"content": reply}}]})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def env(self):
        return {"WOW_DECIDER_TOKEN": TOKEN, "WOW_DECIDER_PORT": str(self.port)}

    def chats(self):
        return [r for r in self.requests if r[0] == "POST"]


@pytest.fixture
def fake():
    f = FakeLlm()
    yield f
    f.srv.shutdown()
    f.srv.server_close()


def big(tmp_path, C, dm_hits, agent_hits, flagged=0, n=100, base_top=None):
    """n entries; first C corrected. Decision-model top 20 holds dm_hits corrections, agent 'low' set holds agent_hits.
    The first `flagged` corrected entries (all decision-model hits) are flagged."""
    ids = [f"i{k:03d}" for k in range(n)]
    cor, agr = ids[:C], ids[C:]
    dm_top = set(cor[:dm_hits] + agr[:20 - dm_hits])
    ag_top = set(cor[len(cor) - agent_hits:] + agr[len(agr) - (20 - agent_hits):]) if agent_hits else set(agr[-20:])
    entries = [(i, "low" if i in ag_top else "high", "corrected" if i in cor else "agreed") for i in ids]
    root, h = build(tmp_path, entries)
    fl = set(cor[:flagged])
    lines = []
    for k, i in enumerate(ids):
        p = 0.9 if i in dm_top else (0.05 if i in cor else 0.1)
        lines.append(line(i, h, k, p, flagged=i in fl))
    write_scores(root, lines)
    return root, ids, cor


# ------------------------------------------------- 1. only agreed/corrected

def test_evaluate_counts_only_agreed_and_corrected_entries_ignoring_pending_and_uncommitted(tmp_path):
    entries = [("a1", "low", "agreed"), ("c1", "low", "corrected"), ("p1", "low", "pending")]
    root, h = build(tmp_path, entries)
    # uncommitted working-tree entry that looks reviewed
    (root / DEC).write_text(text_of(entries + [("u1", "low", "corrected")]))
    h2 = hashes((root / DEC).read_text())
    write_scores(root, [line("a1", h, 0, 0.2), line("c1", h, 1, 0.8), line("p1", h, 2, 0.777), line("u1", h2, 3, 0.9)])
    out = ev(root)
    assert "reviewed entries (agreed or corrected): 2; corrected: 1" in out.split("\n")
    assert "score lines read: 4; valid: 2" in out.split("\n")
    assert "0.777" not in out and "state-p1" not in out


def test_evaluate_never_prints_individual_scores_or_states(tmp_path):
    root, h = build(tmp_path, [("a1", "low", "agreed"), ("c1", "low", "corrected")])
    write_scores(root, [line("a1", h, 0, 0.4321), line("c1", h, 1, 0.8765)])
    out = ev(root)
    assert "0.4321" not in out and "0.8765" not in out and "state-" not in out


def test_evaluate_run_twice_gives_identical_output(tmp_path):
    root, h = build(tmp_path, [("a1", "low", "agreed"), ("c1", "high", "corrected")])
    write_scores(root, [line("a1", h, 0, 0.4), line("c1", h, 1, 0.8)])
    assert ev(root) == ev(root)


def test_main_evaluate_prints_report_and_returns_zero(tmp_path, capsys):
    root, h = build(tmp_path, [("a1", "low", "agreed"), ("c1", "high", "corrected")])
    write_scores(root, [line("a1", h, 0, 0.4), line("c1", h, 1, 0.8)])
    rc = wd.main(["evaluate"], NOW, {"CLAUDE_PROJECT_DIR": str(root)})
    out = capsys.readouterr().out
    assert rc == 0
    assert "reviewed entries (agreed or corrected): 2; corrected: 1" in out.split("\n")


def test_evaluate_without_git_history_reports_nothing_evaluated(tmp_path):
    root = tmp_path / "plain"
    (root / WOW).mkdir(parents=True)
    (root / DEC).write_text(text_of([("a1", "low", "agreed")]))
    assert ev(root) == "evaluate: cannot read git history or decisions.md; nothing evaluated"


# ----------------------------------------------- 2. review time and versions

def test_evaluate_score_at_or_after_review_commit_is_left_out(tmp_path):
    root, h = build(tmp_path, [("a1", "low", "agreed"), ("c1", "low", "corrected"), ("c2", "low", "corrected")])
    write_scores(root, [
        line("a1", h, 0, 0.2),
        line("c1", h, 1, 0.8, time=iso(REVIEW_AT)),       # equal to review time: not strictly before
        line("c2", h, 2, 0.9, time=iso(REVIEW_AT + 60)),  # after
    ])
    out = ev(root).split("\n")
    assert "score lines read: 3; valid: 1" in out
    assert "  left out: 2 line(s): scored at or after review commit" in out


def test_evaluate_score_just_before_review_commit_is_kept(tmp_path):
    # negative control for the review-time guarantee
    root, h = build(tmp_path, [("a1", "low", "agreed"), ("c1", "low", "corrected")])
    write_scores(root, [line("a1", h, 0, 0.2), line("c1", h, 1, 0.8, time=iso(REVIEW_AT - 1))])
    out = ev(root).split("\n")
    assert "score lines read: 2; valid: 2" in out
    assert not any("left out" in x for x in out)


def test_evaluate_score_for_unknown_entry_version_is_left_out(tmp_path):
    root, h = build(tmp_path, [("a1", "low", "agreed"), ("c1", "low", "corrected")])
    write_scores(root, [line("a1", h, 0, 0.2), line("c1", "0" * 64, 1, 0.8)])
    out = ev(root).split("\n")
    assert "score lines read: 2; valid: 1" in out
    assert "  left out: 1 line(s): entry content not a version committed before review" in out


def test_evaluate_score_for_version_committed_after_review_is_left_out(tmp_path):
    entries = [("a1", "low", "agreed"), ("c1", "low", "corrected")]
    root, h = build(tmp_path, entries)
    edited = text_of([("a1", "low", "agreed"), ("c1", "low", "corrected", "edited later")])
    commit(root, edited, REVIEW_AT + 500, "edit after review")
    h_late = hashes(edited)
    assert h_late["c1"] != h["c1"]
    write_scores(root, [line("a1", h, 0, 0.2), line("c1", h_late, 1, 0.8)])
    out = ev(root).split("\n")
    assert "  left out: 1 line(s): entry content not a version committed before review" in out
    assert "score lines read: 2; valid: 1" in out


def test_evaluate_score_for_uncommitted_working_tree_version_is_left_out(tmp_path):
    root, h = build(tmp_path, [("a1", "low", "agreed"), ("c1", "low", "corrected")])
    edited = text_of([("a1", "low", "agreed"), ("c1", "low", "corrected", "uncommitted edit")])
    (root / DEC).write_text(edited)
    write_scores(root, [line("a1", h, 0, 0.2), line("c1", hashes(edited), 1, 0.8)])
    out = ev(root).split("\n")
    assert "  left out: 1 line(s): entry content not a version committed before review" in out


def test_evaluate_score_for_earlier_committed_version_of_entry_is_kept(tmp_path):
    # version committed before the review commit counts, even if the entry later changed
    root = init_repo(tmp_path)
    v1 = text_of([("c1", "low", "pending", "v1"), ("a1", "low", "pending")])
    v2 = text_of([("c1", "low", "pending", "v2"), ("a1", "low", "pending")])
    rv = text_of([("c1", "low", "corrected", "v2"), ("a1", "low", "agreed")])
    commit(root, v1, T0)
    commit(root, v2, T0 + 100)
    commit(root, rv, REVIEW_AT)
    write_scores(root, [line("c1", hashes(v1), 0, 0.8), line("a1", hashes(v1), 1, 0.2)])
    out = ev(root).split("\n")
    assert "score lines read: 2; valid: 2" in out


def test_evaluate_review_time_is_first_change_from_pending_not_a_later_edit(tmp_path):
    root = init_repo(tmp_path)
    pend = text_of([("c1", "low", "pending")])
    agreed = text_of([("c1", "low", "agreed")])
    corrected = text_of([("c1", "low", "corrected")])
    commit(root, pend, T0)
    commit(root, agreed, T0 + 1000)
    commit(root, corrected, T0 + 5000)
    h = hashes(pend)
    # scored between first review and later re-label: must be rejected
    write_scores(root, [line("c1", h, 0, 0.8, time=iso(T0 + 3000))])
    out = ev(root).split("\n")
    assert "reviewed entries (agreed or corrected): 1; corrected: 1" in out
    assert "  left out: 1 line(s): scored at or after review commit" in out
    assert "no valid scores for reviewed entries: too little data to conclude" in out


def test_evaluate_entry_first_committed_already_reviewed_has_no_valid_score(tmp_path):
    root = init_repo(tmp_path)
    t = text_of([("c1", "low", "corrected")])
    commit(root, t, T0)
    write_scores(root, [line("c1", hashes(t), 0, 0.8, time=iso(T0 - 5))])
    out = ev(root).split("\n")
    assert "  left out: 1 line(s): entry content not a version committed before review" in out
    assert "no valid scores for reviewed entries: too little data to conclude" in out


# ------------------------------------------------------------- 3. the chain

def _five(tmp_path):
    entries = [(f"e{k}", "low", "corrected" if k % 2 else "agreed") for k in range(1, 6)]
    root, h = build(tmp_path, entries)
    return root, h, [line(f"e{k}", h, k, 0.5) for k in range(1, 6)]


def test_evaluate_chain_break_reported_at_first_bad_line_and_later_lines_left_out(tmp_path):
    root, h, lines = _five(tmp_path)
    lines[2]["prev"] = "forged"           # line 3
    write_scores(root, lines)
    out = ev(root).split("\n")
    assert "  chain break at line 3: lines from 3 on are left out" in out
    assert "score lines read: 5; valid: 2" in out


def test_evaluate_tampered_earlier_line_breaks_chain_at_the_next_line(tmp_path):
    root, h, lines = _five(tmp_path)
    write_scores(root, lines)
    p = root / WOW / "scores.jsonl"
    raws = p.read_bytes().split(b"\n")
    d = json.loads(raws[1])
    d["answers"]["would_correct"]["p"] = 0.99   # rewrite line 2 after the fact
    raws[1] = json.dumps(d, sort_keys=True).encode()
    p.write_bytes(b"\n".join(raws))
    out = ev(root).split("\n")
    assert "  chain break at line 3: lines from 3 on are left out" in out
    assert "score lines read: 5; valid: 2" in out


def test_evaluate_unparseable_line_is_a_chain_break(tmp_path):
    root, h, lines = _five(tmp_path)
    write_scores(root, lines)
    p = root / WOW / "scores.jsonl"
    raws = p.read_bytes().split(b"\n")
    raws[3] = b"{not json"
    p.write_bytes(b"\n".join(raws))
    out = ev(root).split("\n")
    assert "  chain break at line 4: lines from 4 on are left out" in out
    assert "score lines read: 5; valid: 3" in out


def test_evaluate_intact_chain_reports_no_break(tmp_path):
    # negative control for the chain check
    root, h, lines = _five(tmp_path)
    write_scores(root, lines)
    out = ev(root).split("\n")
    assert not any("chain break" in x for x in out)
    assert "score lines read: 5; valid: 5" in out


def test_evaluate_first_line_with_wrong_genesis_breaks_at_line_one(tmp_path):
    root, h, lines = _five(tmp_path)
    lines[0]["prev"] = "not-genesis"
    write_scores(root, lines)
    out = ev(root).split("\n")
    assert "  chain break at line 1: lines from 1 on are left out" in out
    assert "no valid scores for reviewed entries: too little data to conclude" in out


def test_evaluate_missing_scores_file_reports_no_scores(tmp_path):
    root, h = build(tmp_path, [("c1", "low", "corrected")])
    out = ev(root).split("\n")
    assert "score lines read: 0; valid: 0" in out
    assert "  no scores.jsonl" in out
    assert "no valid scores for reviewed entries: too little data to conclude" in out


# ------------------------------------------------------------ 4. back-dating

def test_evaluate_back_dated_line_is_left_out_but_chain_continues(tmp_path):
    root, h = build(tmp_path, [(f"e{k}", "low", "agreed") for k in range(1, 5)])
    write_scores(root, [
        line("e1", h, 10, 0.5),
        line("e2", h, 0, 0.5),    # earlier than line 1: back-dated
        line("e3", h, 20, 0.5),
        line("e4", h, 21, 0.5),
    ])
    out = ev(root).split("\n")
    assert "  left out: 1 line(s): time earlier than an accepted earlier line" in out
    assert "score lines read: 4; valid: 3" in out
    assert not any("chain break" in x for x in out)


def test_evaluate_equal_times_are_accepted_as_non_decreasing(tmp_path):
    # negative control for the monotonic-time check
    root, h = build(tmp_path, [(f"e{k}", "low", "agreed") for k in range(1, 4)])
    write_scores(root, [line(f"e{k}", h, 5, 0.5) for k in range(1, 4)])
    out = ev(root).split("\n")
    assert "score lines read: 3; valid: 3" in out
    assert not any("left out" in x for x in out)


# ------------------------------------------------------- 5. groups not mixed

def test_evaluate_groups_by_model_device_and_prompt_version_are_never_mixed(tmp_path):
    entries = [("e1", "low", "corrected"), ("e2", "high", "agreed"), ("e3", "medium", "agreed")]
    root, h = build(tmp_path, entries)
    write_scores(root, [
        line("e1", h, 0, 0.9), line("e2", h, 1, 0.1), line("e3", h, 2, 0.2),            # m1 xpu v1: all three
        line("e1", h, 3, 0.9, model="m2"),                                              # m2 xpu v1: only e1
        line("e1", h, 4, 0.9, device="cpu"),                                            # m1 cpu v1: only e1
        line("e1", h, 5, 0.9, prompt_version="v2"),                                     # m1 xpu v2: only e1
    ])
    out = ev(root).split("\n")
    heads = [x for x in out if x.startswith("group ")]
    assert heads == [
        "group model=m1 device=cpu prompt_version=v1",
        "group model=m1 device=xpu prompt_version=v1",
        "group model=m1 device=xpu prompt_version=v2",
        "group model=m2 device=xpu prompt_version=v1",
    ]
    i = out.index("group model=m1 device=xpu prompt_version=v1")
    assert out[i + 1] == "  reviewed entries skipped or never scored: 0 (0 in skipped state), of which corrected: 0"
    assert out[i + 2] == "  with flagged entries: 3 entries, 1 corrections, top 1"
    j = out.index("group model=m2 device=xpu prompt_version=v1")
    assert out[j + 1] == "  reviewed entries skipped or never scored: 2 (0 in skipped state), of which corrected: 0"
    assert out[j + 2] == "  with flagged entries: 1 entries, 1 corrections, top 1"


def test_evaluate_latest_valid_score_per_entry_in_group_wins(tmp_path):
    # e1 scored low first, then high; e2 mid. With one slot (n=1 of 2) only the latest e1 score ranks it first.
    entries = [("e1", "high", "corrected"), ("e2", "high", "agreed")]
    root, h = build(tmp_path, entries)
    write_scores(root, [line("e1", h, 0, 0.1), line("e2", h, 1, 0.5), line("e1", h, 2, 0.9)])
    out = ev(root).split("\n")
    assert "score lines read: 3; valid: 3" in out
    assert "    decision model: 1 of 1 corrections (100%)" in out


def test_evaluate_late_invalid_rescore_does_not_replace_earlier_valid_score(tmp_path):
    entries = [("e1", "high", "corrected"), ("e2", "high", "agreed")]
    root, h = build(tmp_path, entries)
    write_scores(root, [line("e1", h, 0, 0.9), line("e2", h, 1, 0.5),
                        line("e1", h, 2, 0.0, time=iso(REVIEW_AT + 1))])
    out = ev(root).split("\n")
    assert "  left out: 1 line(s): scored at or after review commit" in out
    assert "    decision model: 1 of 1 corrections (100%)" in out


# ---------------------------------------------- 6. hand-computed top 20%

TEN = [("e01", "high", "agreed"), ("e02", "low", "corrected"), ("e03", "medium", "corrected"),
       ("e04", "low", "agreed"), ("e05", "high", "agreed"), ("e06", "medium", "agreed"),
       ("e07", "low", "corrected"), ("e08", "high", "agreed"), ("e09", "medium", "agreed"),
       ("e10", "high", "corrected")]
# corrections: e02 e03 e07 e10 (4). top ceil(20% of 10) = 2.
# agent confidence order: low (file order) e02 e04 e07 ... -> top2 e02 e04 -> 1 hit
# decision model p: e10 .9, e03 .8, e01 .7, e07 .6 ... -> top2 e10 e03 -> 2 hits
# baseline p: e07 .95, e01 .9 ... -> top2 e07 e01 -> 1 hit
DM_P = {"e10": 0.9, "e03": 0.8, "e01": 0.7, "e07": 0.6}


def _ten(tmp_path, flagged=()):
    root, h = build(tmp_path, TEN)
    write_scores(root, [line(i, h, k, DM_P.get(i, 0.1), flagged=i in flagged) for k, (i, _, _) in enumerate(TEN)])
    return root


def test_evaluate_top_twenty_percent_hits_match_hand_computed_example(tmp_path, fake):
    root = _ten(tmp_path)
    set_port(root, fake.port)
    fake.probs = {"state-e07": 0.95, "state-e01": 0.9}
    out = ev(root, fake.env()).split("\n")
    i = out.index("  with flagged entries: 10 entries, 4 corrections, top 2")
    assert out[i + 1] == "    agent confidence: 1 of 4 corrections (25%)"
    assert out[i + 2] == "    baseline LLM: 1 of 4 corrections (25%)"
    assert out[i + 3] == "    decision model: 2 of 4 corrections (50%)"


def test_evaluate_without_flagged_view_drops_flagged_entries_and_recomputes(tmp_path, fake):
    root = _ten(tmp_path, flagged={"e10"})
    set_port(root, fake.port)
    fake.probs = {"state-e07": 0.95, "state-e01": 0.9}
    out = ev(root, fake.env()).split("\n")
    # with: unchanged; without e10: 9 entries, 3 corrections, top ceil(1.8)=2: dm e03 e01 -> 1; agent e02 e04 -> 1; baseline e07 e01 -> 1
    i = out.index("  with flagged entries: 10 entries, 4 corrections, top 2")
    assert out[i + 3] == "    decision model: 2 of 4 corrections (50%)"
    j = out.index("  without flagged entries: 9 entries, 3 corrections, top 2")
    assert out[j + 1] == "    agent confidence: 1 of 3 corrections (33%)"
    assert out[j + 2] == "    baseline LLM: 1 of 3 corrections (33%)"
    assert out[j + 3] == "    decision model: 1 of 3 corrections (33%)"


def test_evaluate_with_no_flagged_entries_both_views_are_equal(tmp_path):
    root = _ten(tmp_path)
    out = ev(root).split("\n")
    assert "  with flagged entries: 10 entries, 4 corrections, top 2" in out
    assert "  without flagged entries: 10 entries, 4 corrections, top 2" in out


def test_evaluate_agent_confidence_ties_keep_file_order(tmp_path):
    # all 'low': top 1 of 4 is the first in file order (e1, agreed) -> 0 hits
    entries = [("e1", "low", "agreed"), ("e2", "low", "corrected"), ("e3", "low", "agreed"), ("e4", "low", "agreed")]
    root, h = build(tmp_path, entries)
    write_scores(root, [line(i, h, k, 0.1) for k, (i, _, _) in enumerate(entries)])
    out = ev(root).split("\n")
    assert "    agent confidence: 0 of 1 corrections (0%)" in out


def test_evaluate_zero_corrections_view_prints_na_without_dividing_by_zero(tmp_path):
    root, h = build(tmp_path, [("e1", "low", "agreed"), ("e2", "low", "agreed")])
    write_scores(root, [line("e1", h, 0, 0.3), line("e2", h, 1, 0.2)])
    out = ev(root).split("\n")
    assert "    decision model: 0 of 0 corrections (n/a)" in out


# --------------------------------------------------- 7. skipped / unscored

def test_evaluate_reports_reviewed_entries_never_scored_and_skipped_with_corrected_count(tmp_path):
    entries = [("e1", "low", "corrected"), ("e2", "low", "agreed"), ("e3", "low", "corrected"),
               ("e4", "low", "agreed"), ("e5", "low", "corrected")]
    root, h = build(tmp_path, entries)
    write_scores(root, [line("e1", h, 0, 0.8), line("e2", h, 1, 0.2)])
    (root / WOW / ".decider-state").write_text(json.dumps({"skipped": [{"id": "e3"}, {"id": "e4"}]}))
    out = ev(root).split("\n")
    assert "  reviewed entries skipped or never scored: 3 (2 in skipped state), of which corrected: 2" in out
    assert "reviewed entries (agreed or corrected): 5; corrected: 3" in out


def test_evaluate_entry_whose_only_score_is_rejected_counts_as_unscored(tmp_path):
    entries = [("e1", "low", "corrected"), ("e2", "low", "corrected")]
    root, h = build(tmp_path, entries)
    write_scores(root, [line("e1", h, 0, 0.8), line("e2", h, 1, 0.9, time=iso(REVIEW_AT + 5))])
    out = ev(root).split("\n")
    assert "  reviewed entries skipped or never scored: 1 (0 in skipped state), of which corrected: 1" in out


# ------------------------------------------------------------ 8. too little

def test_evaluate_no_valid_scores_says_too_little_data(tmp_path):
    root, h = build(tmp_path, [("c1", "low", "corrected")])
    write_scores(root, [line("c1", "0" * 64, 0, 0.8)])
    out = ev(root).split("\n")
    assert out[-1] == "no valid scores for reviewed entries: too little data to conclude"


def test_evaluate_fewer_than_thirty_corrections_says_too_little_data(tmp_path):
    root, ids, cor = big(tmp_path, C=29, dm_hits=20, agent_hits=0)
    out = ev(root).split("\n")
    assert "  with flagged entries: 100 entries, 29 corrections, top 20" in out
    assert "  conclusion: too little data to conclude (fewer than 30 corrections)" in out
    assert not any("phase-2 rule" in x for x in out)


def test_evaluate_exactly_thirty_corrections_reaches_the_phase_two_rule(tmp_path):
    root, ids, cor = big(tmp_path, C=30, dm_hits=20, agent_hits=0)
    out = ev(root).split("\n")
    assert not any("too little data to conclude (fewer" in x for x in out)
    assert any(x.startswith("  phase-2 rule") for x in out)


def test_evaluate_without_flagged_view_below_thirty_means_too_little_data_overall(tmp_path):
    root, ids, cor = big(tmp_path, C=30, dm_hits=20, agent_hits=0, flagged=1)
    out = ev(root).split("\n")
    assert "  with flagged entries: 100 entries, 30 corrections, top 20" in out
    assert "  without flagged entries: 99 entries, 29 corrections, top 20" in out
    assert "  conclusion: too little data to conclude (fewer than 30 corrections)" in out


# ----------------------------------------------------------- 9. phase-2 rule

RULE = ("  phase-2 rule (decision model >= half of corrections in top 20% and >= 5 more than the best "
        "alternative, both views): ")


def test_evaluate_phase_two_rule_met_when_model_has_half_and_five_more_than_best_alternative(tmp_path):
    root, ids, cor = big(tmp_path, C=34, dm_hits=17, agent_hits=10)
    out = ev(root).split("\n")
    assert "    agent confidence: 10 of 34 corrections (29%)" in out
    assert "    decision model: 17 of 34 corrections (50%)" in out
    assert RULE + "met" in out
    assert "  note: best alternative excludes the baseline LLM, which did not run" in out


def test_evaluate_phase_two_rule_met_at_exact_margin_of_five(tmp_path):
    root, ids, cor = big(tmp_path, C=34, dm_hits=17, agent_hits=12)
    assert RULE + "met" in ev(root).split("\n")


def test_evaluate_phase_two_rule_not_met_when_margin_is_four(tmp_path):
    root, ids, cor = big(tmp_path, C=34, dm_hits=17, agent_hits=13)
    assert RULE + "not met" in ev(root).split("\n")


def test_evaluate_phase_two_rule_not_met_when_model_has_under_half(tmp_path):
    root, ids, cor = big(tmp_path, C=34, dm_hits=16, agent_hits=2)
    out = ev(root).split("\n")
    assert "    decision model: 16 of 34 corrections (47%)" in out
    assert RULE + "not met" in out


def test_evaluate_phase_two_rule_needs_both_flagged_views(tmp_path):
    # with flagged: 17 of 34 (met); without the 4 flagged hits: 13 of 30 (< half) -> not met
    root, ids, cor = big(tmp_path, C=34, dm_hits=17, agent_hits=10, flagged=4)
    out = ev(root).split("\n")
    assert "  with flagged entries: 100 entries, 34 corrections, top 20" in out
    assert "  without flagged entries: 96 entries, 30 corrections, top 20" in out
    assert "    decision model: 17 of 34 corrections (50%)" in out
    assert "    decision model: 13 of 30 corrections (43%)" in out
    assert RULE + "not met" in out


def test_evaluate_phase_two_rule_not_met_when_baseline_is_the_close_alternative(tmp_path, fake):
    root, ids, cor = big(tmp_path, C=34, dm_hits=17, agent_hits=10)
    set_port(root, fake.port)
    # baseline puts 14 corrections (i000.. are dm hits; use i017..i030) plus 6 agreed in its top 20
    top = cor[17:31] + ids[34:40]
    fake.probs = {f"state-{i}": 0.9 for i in top}
    out = ev(root, fake.env()).split("\n")
    assert "    baseline LLM: 14 of 34 corrections (41%)" in out
    assert RULE + "not met" in out
    assert not any(x.startswith("  note: best alternative excludes") for x in out)


# ------------------------------------------------------ 10. baseline LLM

def _two(tmp_path):
    root, h = build(tmp_path, [("e1", "low", "corrected"), ("e2", "high", "agreed")])
    write_scores(root, [line("e1", h, 0, 0.8), line("e2", h, 1, 0.2)])
    return root


def test_evaluate_baseline_not_run_without_token_makes_no_request(tmp_path, fake):
    root = _two(tmp_path)
    set_port(root, fake.port)
    out = ev(root).split("\n")
    assert f"baseline LLM ({BASELINE}): {NOT_RUN}" in out
    assert f"    baseline LLM: {NOT_RUN}" in out
    assert fake.requests == []


def test_evaluate_baseline_not_run_when_port_does_not_match_config(tmp_path, fake):
    root = _two(tmp_path)
    set_port(root, fake.port)
    out = ev(root, {"WOW_DECIDER_TOKEN": TOKEN, "WOW_DECIDER_PORT": str(fake.port + 1)}).split("\n")
    assert f"baseline LLM ({BASELINE}): {NOT_RUN}" in out
    assert fake.requests == []


def test_evaluate_baseline_not_run_when_model_not_served(tmp_path, fake):
    root = _two(tmp_path)
    set_port(root, fake.port)
    fake.models = ["something-else"]
    out = ev(root, fake.env()).split("\n")
    assert f"baseline LLM ({BASELINE}): {NOT_RUN}" in out
    assert f"    baseline LLM: {NOT_RUN}" in out
    assert fake.chats() == []


def test_evaluate_baseline_not_run_when_server_errors_on_chat(tmp_path, fake):
    root = _two(tmp_path)
    set_port(root, fake.port)
    fake.chat_status = 500
    out = ev(root, fake.env()).split("\n")
    assert f"baseline LLM ({BASELINE}): {NOT_RUN}" in out
    assert "    decision model: 1 of 1 corrections (100%)" in out


def test_evaluate_baseline_not_run_when_answer_has_no_number(tmp_path, fake):
    root = _two(tmp_path)
    set_port(root, fake.port)
    fake.text = "I cannot say."
    out = ev(root, fake.env()).split("\n")
    assert f"baseline LLM ({BASELINE}): {NOT_RUN}" in out


def test_evaluate_baseline_not_run_when_server_is_down(tmp_path):
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    root = _two(tmp_path)
    set_port(root, port)
    out = ev(root, {"WOW_DECIDER_TOKEN": TOKEN, "WOW_DECIDER_PORT": str(port)}).split("\n")
    assert f"baseline LLM ({BASELINE}): {NOT_RUN}" in out


def test_evaluate_baseline_request_is_temperature_zero_with_question_and_stored_state_and_token(tmp_path, fake):
    root = _two(tmp_path)
    set_port(root, fake.port)
    fake.probs = {"state-e1": 0.7}
    ev(root, fake.env())
    chats = fake.chats()
    assert len(chats) == 2
    path, body, auth = chats[0][1], chats[0][2], chats[0][3]
    assert path == "/v1/chat/completions"
    assert auth == f"Bearer {TOKEN}"
    assert body["model"] == BASELINE and body["temperature"] == 0
    c = body["messages"][0]["content"]
    assert c.startswith("Would the owner correct this choice? Answer with a probability between 0 and 1.")
    assert "state-e1" in c


def test_evaluate_baseline_uses_first_number_after_think_block_per_entry(tmp_path, fake):
    # Right parse (after the think block): e2 0.3 > e1 0.2 -> corrected e2 on top -> hit.
    # Wrong parse (number inside <think>): e1 0.99 > e2 0.01 -> agreed e1 on top -> no hit.
    root, h = build(tmp_path, [("e1", "high", "agreed"), ("e2", "high", "corrected")])
    write_scores(root, [line("e1", h, 0, 0.1), line("e2", h, 1, 0.1)])
    set_port(root, fake.port)
    fake.texts = {
        "state-e1": "<think>maybe 0.99 for sure</think> 0.2 rather than 0.9",
        "state-e2": "<think>maybe 0.01 only</think> 0.3 rather than 0.1",
    }
    out = ev(root, fake.env()).split("\n")
    assert "    baseline LLM: 1 of 1 corrections (100%)" in out
    assert "baseline LLM (Qwen/Qwen3-0.6B): not run" not in "\n".join(out)


def test_evaluate_baseline_takes_first_number_not_a_later_one_per_entry(tmp_path, fake):
    # first numbers: e1 0.8, e2 0.2; later numbers invert that. Only the first-number parse puts agreed e1 on top.
    root, h = build(tmp_path, [("e1", "high", "agreed"), ("e2", "high", "corrected")])
    write_scores(root, [line("e1", h, 0, 0.1), line("e2", h, 1, 0.1)])
    set_port(root, fake.port)
    fake.texts = {"state-e1": "0.8 and later 0.1", "state-e2": "0.2 and later 0.9"}
    out = ev(root, fake.env()).split("\n")
    assert "    baseline LLM: 0 of 1 corrections (0%)" in out


def test_evaluate_baseline_ranks_by_probability_when_it_runs(tmp_path, fake):
    root, h = build(tmp_path, [("e1", "high", "agreed"), ("e2", "high", "corrected")])
    write_scores(root, [line("e1", h, 0, 0.1), line("e2", h, 1, 0.1)])
    set_port(root, fake.port)
    fake.probs = {"state-e2": 0.8, "state-e1": 0.2}
    out = ev(root, fake.env()).split("\n")
    assert "    baseline LLM: 1 of 1 corrections (100%)" in out


# ------------------------------------------------------- 11. series changes

def test_evaluate_reports_cfg_change_within_a_series_at_its_line(tmp_path):
    entries = [(f"e{k}", "low", "agreed") for k in range(1, 5)]
    root, h = build(tmp_path, entries)
    write_scores(root, [line("e1", h, 0, 0.5), line("e2", h, 1, 0.5),
                        line("e3", h, 2, 0.5, cfg="c2"), line("e4", h, 3, 0.5, cfg="c2")])
    out = ev(root).split("\n")
    i = out.index("series changes (device, prompt_version; first line, then each change of cfg, backend or model):")
    assert out[i + 1] == "  xpu / v1: 1 change(s)"
    assert out[i + 2] == "    line 3: cfg c1 -> c2, backend llama -> llama, model m1 -> m1"
    # a cfg change does not split the group
    assert [x for x in out if x.startswith("group ")] == ["group model=m1 device=xpu prompt_version=v1"]


def test_evaluate_reports_backend_change_within_a_series(tmp_path):
    root, h = build(tmp_path, [("e1", "low", "agreed"), ("e2", "low", "agreed")])
    write_scores(root, [line("e1", h, 0, 0.5), line("e2", h, 1, 0.5, backend="studio")])
    out = ev(root).split("\n")
    assert "  xpu / v1: 1 change(s)" in out
    assert "    line 2: cfg c1 -> c1, backend llama -> studio, model m1 -> m1" in out


def test_evaluate_reports_model_change_within_a_series(tmp_path):
    root, h = build(tmp_path, [("e1", "low", "agreed"), ("e2", "low", "agreed")])
    write_scores(root, [line("e1", h, 0, 0.5), line("e2", h, 1, 0.5, model="m2")])
    out = ev(root).split("\n")
    assert "    line 2: cfg c1 -> c1, backend llama -> llama, model m1 -> m2" in out


def test_evaluate_series_without_change_says_no_change(tmp_path):
    # negative control for series reporting
    root, h = build(tmp_path, [("e1", "low", "agreed"), ("e2", "low", "agreed")])
    write_scores(root, [line("e1", h, 0, 0.5), line("e2", h, 1, 0.5)])
    out = ev(root).split("\n")
    assert "  xpu / v1: no change" in out
    assert not any(x.startswith("    line ") for x in out)


def test_evaluate_series_are_keyed_by_device_and_prompt_version(tmp_path):
    # cfg differs between devices, not within either series: no change reported
    root, h = build(tmp_path, [("e1", "low", "agreed"), ("e2", "low", "agreed"), ("e3", "low", "agreed")])
    write_scores(root, [line("e1", h, 0, 0.5), line("e2", h, 1, 0.5, device="cpu", cfg="c9"),
                        line("e3", h, 2, 0.5, prompt_version="v2", cfg="c7")])
    out = ev(root).split("\n")
    assert "  cpu / v1: no change" in out
    assert "  xpu / v1: no change" in out
    assert "  xpu / v2: no change" in out
