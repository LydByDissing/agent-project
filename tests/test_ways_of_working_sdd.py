# [origin ref=llm-dsl-c21k,llm-dsl-3h0c req=REQ-WAYS-OF-WORKING-009,REQ-WAYS-OF-WORKING-010,REQ-WAYS-OF-WORKING-011 c4=sdd_skills/sdd_orchestrator]
#   [intent]Doc-contract tests that sdd, conductor, implement, security-review and RULES wire the ways-of-working guardrails, zones, Stop rule and protected rules.md, with negative controls.[/intent]
# [/origin]

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import security_gate_lib as lib  # noqa: E402

pytestmark = pytest.mark.doc_contract

RULES_MD = "docs/ways-of-working/rules.md"
BUILTIN_STOP = [
    "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "pyproject.toml", "poetry.lock",
    "uv.lock", "requirements*.txt", "Cargo.toml", "Cargo.lock", "go.mod", "go.sum", "pom.xml", "build.gradle*",
    ".claude/**", ".claude-plugin/**", ".mcp.json", "mcp-servers.json", ".github/workflows/**",
    "CLAUDE.md", "AGENTS.md", "docs/ways-of-working/**",
]


def rd(*p: str) -> str:
    return ROOT.joinpath(*p).read_text(encoding="utf-8")


def sect(t: str, heading: str, level: int = 3) -> str:
    m = re.search(rf"^{'#' * level} {re.escape(heading)}\b.*$", t, re.M)
    assert m, f"no section {heading}"
    nxt = re.search(rf"^#{{1,{level}}} ", t[m.end():], re.M)
    return t[m.start(): m.end() + nxt.start() if nxt else len(t)]


def has(t: str, *pats: str) -> bool:
    return all(re.search(p, t, re.I | re.S) for p in pats)


def guardrails_before_docs_ok(t: str) -> bool:
    g = re.search(r"\*\*Guardrails check\*\*", t)
    d = re.search(r"^### Phase: docs", t, re.M)
    return bool(g and d and g.start() < d.start())


def rules_in_protected_set(rules_text: str, tmp: Path) -> bool:
    (tmp / "skills" / "rules").mkdir(parents=True, exist_ok=True)
    (tmp / "skills" / "rules" / "RULES.md").write_text(rules_text, encoding="utf-8")
    return RULES_MD in lib.protected_set(tmp)


def flat(t: str) -> str:
    return re.sub(r"\s+", " ", t)


def missing_builtin_stop_paths(check_text: str) -> list[str]:
    return [p for p in BUILTIN_STOP if f"`{p}`" not in check_text]


def stop_check_text() -> str:
    t = sect(rd("skills", "conductor", "SKILL.md"), "3b. Verify each job independently", 3)
    m = re.search(r"\*\*Stop-path check\.\*\*.*?(?=\n\nIf verification contradicts)", t, re.S)
    assert m, "no Stop-path check in step 3b"
    return m.group(0)


# ---- sdd: guardrails check ----

def test_sdd_guardrails_check_precedes_docs_phase_in_order():
    t = rd("skills", "sdd", "SKILL.md")
    assert guardrails_before_docs_ok(t)
    assert t.index("**Guardrails check**") > t.index("### 0. Setup")


def test_sdd_guardrails_check_order_predicate_fails_when_check_moves_after_docs_phase():
    t = rd("skills", "sdd", "SKILL.md")
    broken = t.replace("**Guardrails check**", "**Renamed check**", 1) + "\n**Guardrails check**\n"
    assert guardrails_before_docs_ok(broken) is False


def test_sdd_guardrails_check_describes_protocol_and_silent_valid_path():
    t = rd("skills", "sdd", "SKILL.md")
    g = t[t.index("**Guardrails check**"): t.index("### Zones between gates")]
    assert has(g, r"skills/ways-of-working/SKILL\.md", r"approval protocol", re.escape(RULES_MD))
    assert has(g, r"## Zones", r"## Enforcement", r"Approved:", r"guardrails.{0,20}mode")
    f = flat(g)
    assert "If `docs/ways-of-working/rules.md` is missing, has no `## Zones` or `## Enforcement` section, or has no valid `Approved:` line" in f
    assert "run the ways-of-working `guardrails` mode inline and wait for the operator's approval before any phase advances" in f
    assert "If it is valid, say nothing and ask nothing." in f


# ---- sdd: zones ----

def test_sdd_zones_section_defines_free_decide_and_stop_behaviour():
    z = sect(rd("skills", "sdd", "SKILL.md"), "Zones between gates")
    assert has(z, r"\*\*Free\*\*.*proceed", r"\*\*Decide and log\*\*.*decisions\.md", r"Brief: <epic id>")
    assert has(z, r"\*\*Stop\*\*.*do not act", r"Zone: stop", r"Status: open", r"Reviewed: pending", r"bd update \$EPIC_ID --append-notes")


def test_sdd_zones_gates_list_open_stop_entries_and_integrity_check():
    z = sect(rd("skills", "sdd", "SKILL.md"), "Zones between gates")
    assert has(z, r"Every gate", r"docs approval", r"plan confirmation", r"arch-review approval", r"security operator pause")
    assert has(z, r"open .Zone: stop. entries", r"integrity check")


def test_sdd_zones_do_not_relax_existing_gates():
    z = sect(rd("skills", "sdd", "SKILL.md"), "Zones between gates")
    assert "Nothing here relaxes any existing gate" in z


# ---- sdd: arch-review rule proposals ----

def test_sdd_arch_review_gate_proposes_rules_and_reapproves_rules_md():
    a = sect(rd("skills", "sdd", "SKILL.md"), "Phase: arch-review")
    assert has(a, r"propose rules", r"`learn` mode", r"corrections", r"rejections", r"repeated questions")
    assert has(a, r"only the rules\s+the operator approves", r"re-approve `rules\.md`", r"Approved:")


# ---- conductor ----

def test_conductor_worker_template_carries_stop_rule_and_stop_tag():
    t = rd("skills", "conductor", "SKILL.md")
    tmpl = t[t.index("## Worker Prompt Template"): t.index("## Synthesis Return")]
    assert has(tmpl, r"Stop rule:", r"Stop list for this project", r"Zones", r"Do not act on any of it")
    assert "[stop]<what you needed and why>[/stop]" in tmpl
    assert "[stop]<Stop-zone need, not acted on>[/stop]" in tmpl


def test_conductor_stop_path_check_builtin_set_lists_every_required_path():
    c = stop_check_text()
    assert missing_builtin_stop_paths(c) == []


def test_conductor_stop_path_check_rejects_unless_operator_exception_covers_it():
    c = stop_check_text()
    assert has(c, r"Stop paths in\s+`docs/ways-of-working/rules\.md`", r"always checked", r"rejected and queued as a\s+Stop need", r"operator granted in their own words", r"REQ-WAYS-OF-WORKING-015")
    assert not has(c, r"\[out\]` lists it")
    assert has(c, r"\[stop\]", r"decisions\.md", r"Zone: stop", r"Brief: <epic id>")


def test_conductor_builtin_stop_check_missing_path_negative_control_is_detected():
    original = stop_check_text()
    c = original.replace("`.github/workflows/**`", "")
    assert c != original
    assert missing_builtin_stop_paths(c) == [".github/workflows/**"]


# ---- implement ----

def test_implement_documents_stop_rule_and_stop_result_tag():
    t = rd("skills", "implement", "SKILL.md")
    assert has(t, r"Stop rule:.*do not act", r"\[stop\]<what and why>\[/stop\]", r"\[result\]")
    assert "## Worker Rules Summary" in t
    summary = sect(t, "Worker Rules Summary", 2)
    assert has(summary, r"Stop-zone need", r"\[stop\]")


# ---- RULES / protected set ----

def test_rules_protected_set_contains_ways_of_working_rules_and_lib_parses_it():
    assert RULES_MD in lib.protected_set(ROOT)
    assert f"- `{RULES_MD}`" in rd("skills", "rules", "RULES.md")


def test_rules_protected_set_hit_for_rules_md_path_is_reported():
    assert lib.protected_hits(ROOT, [RULES_MD, "docs/ways-of-working/decisions.md"]) == [RULES_MD]


def test_rules_protected_set_without_entry_negative_control_fails_predicate(tmp_path):
    text = rd("skills", "rules", "RULES.md")
    assert rules_in_protected_set(text, tmp_path / "with") is True
    without = text.replace(f"- `{RULES_MD}`\n", "")
    assert without != text
    assert rules_in_protected_set(without, tmp_path / "without") is False


def test_rules_dsl_result_format_documents_stop_tag():
    t = rd("skills", "rules", "RULES.md")
    assert "[stop]<Stop-zone need the worker did not act on>[/stop]" in t


# ---- security-review step 11 ----

def test_security_review_redact_check_paths_include_ways_of_working():
    t = rd("skills", "security-review", "SKILL.md")
    m = re.search(r"^.*redact-check --paths .*$", t, re.M)
    assert m
    line = m.group(0)
    assert "docs/source/security" in line and "$WOW_PATHS" in line
    assert re.search(r'WOW_PATHS="docs/ways-of-working"', t)
    assert re.search(r'\[ -d docs/ways-of-working \] && WOW_PATHS=', t)


def test_sdd_guardrails_check_runs_on_every_resume_and_shows_diff():
    t = rd("skills", "sdd", "SKILL.md")
    assert has(t, r"Guardrails check\*\* \(before the docs phase, and on every resume", r"show the diff since the last\s+approval", r"base=` commit")


def test_sdd_proposes_rules_at_any_gate_with_a_correction():
    assert has(rd("skills", "sdd", "SKILL.md"), r"at any gate where the operator corrected\s+a choice, also propose rules")


def test_wow_review_proposes_rules_and_exception_is_never_created_agreed():
    t = rd("skills", "ways-of-working", "SKILL.md")
    assert has(sect(t, "review"), r"Propose rules \(`learn` format\)", r"Save only approved")
    assert has(t, r"never created already agreed")
    assert has(rd("skills", "ways-of-working", "templates.md"), r"Never create an entry already agreed")
