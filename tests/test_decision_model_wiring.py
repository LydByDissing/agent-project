# [origin ref=llm-dsl-ppdcs req=REQ-DECISION-MODEL-001,REQ-DECISION-MODEL-004,REQ-DECISION-MODEL-008,REQ-DECISION-MODEL-010 c4=sdd_skills/ways_of_working_skill]
#   [intent]Doc-contract and wiring tests for the decision model phase 1: the async PostToolUse hook entry, the agent-project decider.json, entry ID and Rule used, the hidden-scores wording in the skill, the protected decider/** path, the pinned container recipe and its loopback-only hardened compose file, gitignore of local data, the minor release bump and the README section.[/intent]
# [/origin]

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import security_gate_lib as lib  # noqa: E402
import wow_decider  # noqa: E402

pytestmark = pytest.mark.doc_contract

SKILL = (ROOT / "skills/ways-of-working/SKILL.md").read_text()
EXPECTED_HOOK = {
    "matcher": "Edit|Write|Bash",
    "hooks": [{
        "type": "command",
        "command": 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wow_decider.py" hook',
        "async": True,
        "timeout": 300,
    }],
}


def _hooks() -> dict:
    return json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]


def _hook_entry_ok(hooks: dict) -> bool:
    return hooks.get("PostToolUse") == [EXPECTED_HOOK]


def _ports_only_loopback(compose: dict) -> bool:
    ports = compose["services"]["wow-decider"]["ports"]
    return ports == ["127.0.0.1:9931:8080"]


# ---- hooks ----

def test_post_tool_use_entry_is_exact():
    assert _hook_entry_ok(_hooks())


def test_session_start_unchanged():
    ss = _hooks()["SessionStart"]
    assert ss == [{"matcher": "*", "hooks": [{
        "type": "command",
        "command": 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/codegraph_session_start.py"',
        "timeout": 10,
    }]}]
    assert set(_hooks()) == {"SessionStart", "PostToolUse"}


def test_hook_script_exists():
    assert (ROOT / "scripts/wow_decider.py").is_file()


def test_negative_control_hook_entry_detects_drift():
    for mutate in (
        lambda e: e.update(matcher="Edit|Write"),
        lambda e: e["hooks"][0].update(timeout=30),
        lambda e: e["hooks"][0].update(**{"async": False}),
        lambda e: e["hooks"][0].update(command="python3 wow_decider.py hook"),
    ):
        h = copy.deepcopy(_hooks())
        mutate(h["PostToolUse"][0])
        assert not _hook_entry_ok(h)
    h = copy.deepcopy(_hooks())
    h["PostToolUse"] = []
    assert not _hook_entry_ok(h)


# ---- decider.json ----

def test_decider_json_loads_with_own_loader():
    cfg = wow_decider.load_cfg(ROOT)
    assert cfg["backend"] == "llama"
    assert cfg["host"] == "127.0.0.1"
    assert cfg["port"] == 9931
    assert cfg["model"] == "default"


def test_loader_rejects_a_broken_config(tmp_path):
    d = tmp_path / "docs/ways-of-working"
    d.mkdir(parents=True)
    cfg = json.loads((ROOT / "docs/ways-of-working/decider.json").read_text())
    cfg["host"] = "0.0.0.0"
    (d / "decider.json").write_text(json.dumps(cfg))
    with pytest.raises(wow_decider.Fail):
        wow_decider.load_cfg(tmp_path)


# ---- templates and skill ----

def test_templates_have_id_and_rule_used():
    t = (ROOT / "skills/ways-of-working/templates.md").read_text()
    assert "- ID: <YYYY-MM-DD>-<NN>" in t
    assert "- Rule used: <rule heading>|none" in t


def test_skill_is_under_size_limit():
    assert len(SKILL) < 20000


def test_skill_hidden_scores_rule():
    assert "Decision model (phase 1)" in SKILL
    for name in ("scores.jsonl", "decider.log", ".decider-state", ".env"):
        assert name in SKILL
    assert re.search(r"Never read `scores\.jsonl`", SKILL)
    assert "never\nact on, cite or mention scores" in SKILL


def test_skill_review_failure_line_and_order_made():
    assert "`Scoring failures: N`" in SKILL
    assert "in the order made" in SKILL
    assert "Say nothing else about scoring" in SKILL


def test_skill_deny_proposals_cover_files_and_state_partial():
    i = SKILL.index("Propose enforcement as an exact diff")
    block = SKILL[i:i + 2500]
    for name in ("scores.jsonl", "decider.log", ".decider-state", "decider.json", "decider/.env", ".env"):
        assert name in block, name
    assert "partial" in block
    assert "Bash rules match command text only" in block


# ---- RULES.md ----

def test_rules_protected_set_has_decider_and_parses():
    text = (ROOT / "skills/rules/RULES.md").read_text()
    pats = lib.parse_protected(text)
    assert "decider/**" in pats
    assert "decider/**" in lib.protected_set(ROOT)


# ---- container recipe ----

def _doc_values() -> tuple:
    readme = (ROOT / "decider/README.md").read_text()
    adr = (ROOT / "docs/source/specs/adrs/adr-007-local-sycl-decision-container.rst").read_text()
    base = re.search(r"sha256:[0-9a-f]{64}", readme).group(0)
    model = re.search(r"GGUF.*?sha256 `([0-9a-f]{64})`", readme).group(1)
    return base, model, adr


def test_dockerfile_pins_base_and_model_matching_docs():
    df = (ROOT / "decider/Dockerfile").read_text()
    base, model, adr = _doc_values()
    assert f"ARG BASE_ID={base}" in df
    assert f"ARG MODEL_SHA256={model}" in df
    # the ADR, when it quotes a pin, must agree with the file
    for pin in re.findall(r"sha256:[0-9a-f]{64}", adr):
        assert pin == base
    for h in re.findall(r"\b[0-9a-f]{64}\b", adr):
        assert h in (base[7:], model)


def test_alias_carries_model_hash_prefix():
    df = (ROOT / "decider/Dockerfile").read_text()
    _, model, _ = _doc_values()
    assert f'"--alias", "kev-4b-{model[:8]}"' in df
    compose = yaml.safe_load((ROOT / "decider/compose.yaml").read_text())
    assert compose["services"]["wow-decider"]["image"] == f"wow-decider:kev-4b-{model[:8]}"


def _compose() -> dict:
    return yaml.safe_load((ROOT / "decider/compose.yaml").read_text())


def test_compose_publishes_only_loopback_9931():
    assert _ports_only_loopback(_compose())


def test_compose_devices_are_one_render_and_one_card():
    devs = _compose()["services"]["wow-decider"]["devices"]
    assert len(devs) == 2
    assert devs[0] == "/dev/dri/renderD128:/dev/dri/renderD128"
    assert re.fullmatch(r"/dev/dri/card\d+:/dev/dri/card\d+", devs[1])


def test_compose_hardening():
    s = _compose()["services"]["wow-decider"]
    assert s["init"] is True
    assert s["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in s["security_opt"]
    assert s["read_only"] is True
    assert "env_file" not in s
    assert not s.get("privileged")
    assert "network_mode" not in s


def test_negative_control_compose_port_binding_detects_exposure():
    for bad in ("9931:8080", "0.0.0.0:9931:8080", "127.0.0.1:9932:8080"):
        c = copy.deepcopy(_compose())
        c["services"]["wow-decider"]["ports"] = [bad]
        assert not _ports_only_loopback(c)
    c = copy.deepcopy(_compose())
    c["services"]["wow-decider"]["ports"].append("8080:8080")
    assert not _ports_only_loopback(c)


# ---- gitignore ----

def test_gitignore_covers_local_decision_data():
    lines = {ln.strip() for ln in (ROOT / ".gitignore").read_text().splitlines()}
    for p in (".env", "decider/.env", "docs/ways-of-working/scores.jsonl",
              "docs/ways-of-working/decider.log", "docs/ways-of-working/.decider-state"):
        assert p in lines, p


def test_gitignore_actually_ignores_them():
    for p in (".env", "decider/.env", "docs/ways-of-working/scores.jsonl",
              "docs/ways-of-working/decider.log", "docs/ways-of-working/.decider-state"):
        r = subprocess.run(["git", "check-ignore", "-q", p], cwd=ROOT)
        assert r.returncode == 0, p


# ---- release and README ----

def _ver(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def test_plugin_version_minor_bump_vs_main():
    cur = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
    assert _ver(cur) >= (2, 6, 0)
    r = subprocess.run(["git", "show", "main:.claude-plugin/plugin.json"], capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        pytest.skip("main ref not available")
    main = _ver(json.loads(r.stdout)["version"])
    if _ver(cur) == main:
        pytest.skip("plugin version equals main; bump check applies on branches only")
    assert _ver(cur)[0] == main[0]
    assert _ver(cur) > main
    assert _ver(cur)[1] > main[1] or _ver(cur)[0] > main[0]


def test_readme_has_decision_model_section():
    readme = (ROOT / "README.md").read_text()
    assert "## Decision model (phase 1)" in readme
    sec = readme.split("## Decision model (phase 1)")[1].split("\n## ")[0]
    for token in ("decider.json", "decider/", "`studio`", "`llama`", "scores.jsonl", "Scoring failures: N", "300 s"):
        assert token in sec, token
