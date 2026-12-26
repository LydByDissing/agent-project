# [origin ref=llm-dsl-ppdcs,llm-dsl-uf98s,llm-dsl-3ctpf req=REQ-DECISION-MODEL-001,REQ-DECISION-MODEL-004,REQ-DECISION-MODEL-008,REQ-DECISION-MODEL-010 c4=sdd_skills/ways_of_working_skill]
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
        "command": 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/wow_decider.py" hook',
        "async": True,
        "timeout": 300,
    }],
}


def _hooks() -> dict:
    return json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]


def _hook_entry_ok(hooks: dict) -> bool:
    return hooks.get("PostToolUse") == [EXPECTED_HOOK]


def _ports_only_loopback(compose: dict) -> bool:
    svcs = compose["services"]
    published = {n: s.get("ports") for n, s in svcs.items() if s.get("ports")}
    return published == {"wow-decider-proxy": ["127.0.0.1:9931:9931"]}


# ---- hooks ----

def test_post_tool_use_entry_is_exact():
    assert _hook_entry_ok(_hooks())


def test_session_start_unchanged():
    ss = _hooks()["SessionStart"]
    assert ss == [{"matcher": "*", "hooks": [{
        "type": "command",
        "command": 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/codegraph_session_start.py"',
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


def _cmd() -> list:
    df = (ROOT / "decider/Dockerfile").read_text().replace("\\\n", " ")
    m = re.search(r"^CMD (\[.*\])\s*$", df, re.M)
    assert m, "no exec-form CMD in decider/Dockerfile"
    return json.loads(m.group(1))


def _flag(cmd: list, name: str):
    assert cmd.count(name) == 1, name
    return cmd[cmd.index(name) + 1]


def test_dockerfile_cmd_offloads_all_layers_to_the_first_gpu_with_one_slot():
    cmd = _cmd()
    assert _flag(cmd, "-ngl") == "99"
    assert _flag(cmd, "--split-mode") == "none"
    assert _flag(cmd, "--main-gpu") == "0"
    assert _flag(cmd, "--parallel") == "1"


def test_dockerfile_cmd_context_batch_and_ubatch_are_all_4096_with_flash_attention():
    cmd = _cmd()
    assert [_flag(cmd, f) for f in ("-c", "-b", "-ub")] == ["4096", "4096", "4096"]
    assert _flag(cmd, "--flash-attn") == "on"


def test_dockerfile_cmd_alias_carries_the_model_hash_prefix_and_listens_on_8080():
    _, model, _ = _doc_values()
    cmd = _cmd()
    assert _flag(cmd, "--alias") == f"kev-4b-{model[:8]}"
    assert _flag(cmd, "--port") == "8080"


def test_dockerfile_cmd_check_detects_a_changed_flag_negative_control():
    cmd = _cmd()
    changed = ["2048" if x == "4096" else x for x in cmd]
    assert [_flag(changed, f) for f in ("-c", "-b", "-ub")] != ["4096", "4096", "4096"]


def test_compose_publishes_only_loopback_9931():
    assert _ports_only_loopback(_compose())


def test_compose_devices_are_one_render_and_one_card():
    devs = _compose()["services"]["wow-decider"]["devices"]
    assert len(devs) == 2
    assert devs[0] == "/dev/dri/renderD128:/dev/dri/renderD128"
    assert re.fullmatch(r"/dev/dri/card\d+:/dev/dri/card\d+", devs[1])


def _svc(compose=None) -> dict:
    return (compose or _compose())["services"]["wow-decider"]


def test_compose_runs_init_and_drops_all_capabilities_without_new_privileges():
    s = _svc()
    assert s["init"] is True
    assert s["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in s["security_opt"]


def test_compose_filesystem_is_read_only_and_not_privileged():
    s = _svc()
    assert s["read_only"] is True
    assert not s.get("privileged")


def test_compose_passes_no_env_file_and_joins_no_host_network():
    s = _svc()
    assert "env_file" not in s
    assert "network_mode" not in s


def test_compose_restarts_unless_stopped():
    assert _svc()["restart"] == "unless-stopped"


def test_compose_selects_the_level_zero_gpu_and_enables_sysman():
    env = _svc()["environment"]
    assert env["ONEAPI_DEVICE_SELECTOR"] == "level_zero:0"
    assert env["ZES_ENABLE_SYSMAN"] == "1"


def test_compose_api_key_comes_from_the_operators_wow_decider_token_and_is_required():
    key = _svc()["environment"]["LLAMA_API_KEY"]
    assert key.startswith("${WOW_DECIDER_TOKEN:?") and key.endswith("}")


def test_negative_control_compose_port_binding_detects_exposure():
    for bad in ("9931:9931", "0.0.0.0:9931:9931", "127.0.0.1:9932:9931"):
        c = copy.deepcopy(_compose())
        c["services"]["wow-decider-proxy"]["ports"] = [bad]
        assert not _ports_only_loopback(c)
    c = copy.deepcopy(_compose())
    c["services"]["wow-decider"]["ports"] = ["127.0.0.1:8080:8080"]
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


# --- reviewer fixes (llm-dsl-l4ejk): docs, compose, gitignore ---

def _review_step() -> str:
    m = re.search(r"^4\. List decisions in the order made.*?(?=^5\. )", SKILL, re.S | re.M)
    assert m
    return m.group(0)


def test_skill_review_step_uses_failures_command_with_since():
    step = _review_step()

    assert 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/wow_decider.py" failures --since' in step
    assert "`Scoring failures: N`" in step


def test_skill_review_step_no_longer_counts_log_lines_itself():
    step = _review_step()

    assert "lines in `docs/ways-of-working/decider.log`" not in step
    assert "Never open `decider.log` yourself" in step


def test_skill_never_read_decider_log_rule_stays_absolute():
    assert re.search(r"[Nn]ever (read|open)[^.\n]*decider\.log", SKILL.replace("\n", " "))
    assert "Never open `decider.log` yourself" in SKILL


def test_skill_failures_subcommand_is_a_real_scorer_command():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/wow_decider.py"), "failures"],
                       capture_output=True, text=True, cwd=ROOT / "tests", env={"PATH": "/usr/bin:/bin", "CLAUDE_PROJECT_DIR": "/nonexistent"})

    assert r.stdout == "scoring failures: 0\n" and r.returncode == 0


def _cache_mounts(compose: dict) -> list:
    svc = next(iter(compose["services"].values()))
    return [v for v in svc.get("volumes", []) if str(v).endswith(":/tmp/sycl-cache")]


def test_compose_mounts_named_volume_at_sycl_cache():
    c = _compose()
    mounts = _cache_mounts(c)

    assert len(mounts) == 1
    name = mounts[0].split(":")[0]
    assert not name.startswith(("/", ".", "~")) and name in c["volumes"]


def test_compose_keeps_read_only_and_tmpfs_tmp_alongside_cache_volume():
    svc = next(iter(_compose()["services"].values()))

    assert svc["read_only"] is True
    assert any(str(t).startswith("/tmp") for t in svc["tmpfs"])


def test_compose_cache_mount_check_detects_a_removed_mount_negative_control():
    c = copy.deepcopy(_compose())
    svc = next(iter(c["services"].values()))
    svc["volumes"] = [v for v in svc.get("volumes", []) if "sycl-cache" not in str(v)]

    assert _cache_mounts(c) == []


def test_dockerfile_seeds_sycl_cache_owned_by_uid_10001():
    df = (ROOT / "decider/Dockerfile").read_text()

    assert "mkdir -p /tmp/sycl-cache && chown 10001:10001 /tmp/sycl-cache" in df


def test_decider_readme_documents_port_variable_and_ascii_token():
    r = (ROOT / "decider/README.md").read_text()

    assert "WOW_DECIDER_PORT" in r and "WOW_DECIDER_TOKEN" in r
    assert "must be ASCII" in r


def test_model_service_is_only_on_internal_networks_and_publishes_no_port():
    c = _compose()
    s = c["services"]["wow-decider"]
    assert "ports" not in s
    assert s["networks"] and all(c["networks"][n].get("internal") is True for n in s["networks"])


def test_negative_control_model_on_a_non_internal_network_is_detected():
    c = copy.deepcopy(_compose())
    c["services"]["wow-decider"]["networks"].append("decider-edge")
    s = c["services"]["wow-decider"]
    assert not all(c["networks"][n].get("internal") is True for n in s["networks"])


def test_proxy_is_pinned_hardened_and_bridges_internal_to_edge():
    c = _compose()
    p = c["services"]["wow-decider-proxy"]
    assert re.fullmatch(r"nginx@sha256:[0-9a-f]{64}", p["image"])
    assert p["user"] == "101:101" and p["read_only"] is True and p["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in p["security_opt"] and p["init"] is True
    nets = set(p["networks"])
    assert any(c["networks"][n].get("internal") for n in nets) and any(not c["networks"][n].get("internal") for n in nets)


def test_proxy_conf_forwards_9931_to_the_model_only():
    conf = (ROOT / "decider/proxy.conf").read_text()
    assert re.search(r"^\s*listen 9931;", conf, re.M)
    assert re.findall(r"proxy_pass\s+([^;]+);", conf) == ["wow-decider:8080"]


def test_decider_readme_verify_command_checks_egress_from_inside_the_container():
    r = (ROOT / "decider/README.md").read_text()

    assert 'exec 3<>/dev/tcp/127.0.0.1/8080" || { echo "CHECK BROKEN' in r
    assert 'exec 3<>/dev/tcp/1.1.1.1/443" && echo EGRESS-OPEN || echo blocked' in r
    assert "docker exec wow-decider sh -c" not in r


def test_decider_readme_needs_no_host_firewall_change():
    r = (ROOT / "decider/README.md").read_text()

    assert "iptables" not in r and "DOCKER-USER" not in r
    assert "internal: true" in r


def test_decider_readme_does_not_claim_decider_env_feeds_scorer():
    r = (ROOT / "decider/README.md").read_text()

    assert "`decider/.env` is never read by the scorer" in r
    assert "outside the plugin tree" not in r


def test_root_readme_token_docs_name_project_env_and_not_decider_env():
    sec = (ROOT / "README.md").read_text().split("## Decision model (phase 1)")[1].split("\n## ")[0]
    flat = " ".join(sec.split())

    assert "WOW_DECIDER_TOKEN" in flat and "WOW_DECIDER_PORT" in flat
    assert "project-root `.env`" in flat
    assert "decider/.env" not in flat


def test_gitignore_lists_state_lock_and_tmp_files():
    lines = (ROOT / ".gitignore").read_text().splitlines()

    assert "docs/ways-of-working/.decider-state.lock" in lines
    assert "docs/ways-of-working/.decider-state.tmp" in lines
    assert "docs/ways-of-working/.decider-state" in lines


def test_gitignore_actually_ignores_lock_and_tmp_via_git_check_ignore():
    r = subprocess.run(["git", "check-ignore", "docs/ways-of-working/.decider-state.lock",
                        "docs/ways-of-working/.decider-state.tmp", "docs/ways-of-working/decisions.md"],
                       cwd=ROOT, capture_output=True, text=True)

    assert r.stdout.split() == ["docs/ways-of-working/.decider-state.lock", "docs/ways-of-working/.decider-state.tmp"]


def test_compose_keeps_gpu_kernel_cache_on_the_sycl_cache_volume():
    c = (ROOT / "decider/compose.yaml").read_text()
    assert 'XDG_CACHE_HOME: "/tmp/sycl-cache"' in c
    assert "/tmp/sycl-cache" in c.split("volumes:")[1] if "volumes:" in c else False


def _readme_egress_check_ok(r: str) -> bool:
    return ("Docker Engine 26 or newer" in r
            and 'getent hosts example.com >/dev/null && echo DNS-OPEN || echo "dns blocked"' in r)


def test_decider_readme_requires_docker_26_and_checks_external_dns():
    assert _readme_egress_check_ok((ROOT / "decider/README.md").read_text())


def test_negative_control_readme_without_dns_check_is_detected():
    r = (ROOT / "decider/README.md").read_text().replace("getent hosts example.com", "true")
    assert not _readme_egress_check_ok(r)
