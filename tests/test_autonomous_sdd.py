# [origin ref=run-7be41c09 req=REQ-AUTONOMOUS-SDD-001,REQ-AUTONOMOUS-SDD-002,REQ-AUTONOMOUS-SDD-003,REQ-AUTONOMOUS-SDD-004,REQ-AUTONOMOUS-SDD-005,REQ-AUTONOMOUS-SDD-006,REQ-AUTONOMOUS-SDD-007,REQ-AUTONOMOUS-SDD-008,REQ-AUTONOMOUS-SDD-009,REQ-AUTONOMOUS-SDD-010 c4=sdd_skills/sdd_orchestrator]
#   [intent]Doc-contract tests that /sdd asks the operator only at the interview, the brief and the closing round, and that independent agents replace the removed approvals, each with a mutation control.[/intent]
# [/origin]

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.doc_contract

PIPELINE_SKILLS = ("sdd", "docs", "plan", "conductor", "arch-review", "implement", "security-review")
OLD_GATES = [
    r"until the user (explicitly )?approves", r"\bask user\b", r"Shall I (proceed|continue)", r"user approval gate",
    r"explicit user approval", r"escalate to the user", r"present (the )?(plan|findings) to (the )?user",
    r"operator gate\*\*", r"pausing at the",
]


def rd(*p: str) -> str:
    return ROOT.joinpath(*p).read_text(encoding="utf-8")


def skill(name: str) -> str:
    return rd("skills", name, "SKILL.md")


def flat(t: str) -> str:
    return re.sub(r"\s+", " ", t)


def sect(t: str, heading: str, level: int = 3) -> str:
    m = re.search(rf"^{'#' * level} {re.escape(heading)}.*$", t, re.M)
    assert m, f"no section {heading}"
    nxt = re.search(rf"^#{{1,{level}}} ", t[m.end():], re.M)
    return t[m.start(): m.end() + nxt.start() if nxt else len(t)]


def old_gates(name: str, t: str) -> list[str]:
    if name == "docs":
        t = t.replace("**In direct mode, do not advance until the user explicitly approves.**", "")
    return [p for p in OLD_GATES if re.search(p, flat(t), re.I)]


def missing(text: str, clauses: list[str]) -> list[str]:
    return [c for c in clauses if c not in flat(text)]


CLAUSES = {
    "interview": (lambda: sect(skill("sdd"), "1. Interview and intent brief"), [
        "Spawn a scout", "Do not ask anything the docs or the scout can answer", "Take as many rounds as you need",
        "recommended answer for each", "The interview is over when every topic is answered or written as an assumption",
        "This is the only planned approval", "No phase starts without a valid approval", "an epic started under 2.x",
    ]),
    "reading boundary": (lambda: sect(skill("sdd"), "What the main agent reads", 2), [
        "**You do not read**: source code, test code, or diffs of them", "write it to a file and pass the path",
        "sub-agents cannot spawn others",
    ]),
    "resolving": (lambda: sect(skill("sdd"), "Resolving questions", 2), [
        "never put a question to the operator outside the closing round", "agent-project:resolver",
        "Never record it as `User` or `operator`", "`stop`: do not act",
    ]),
    "verdicts": (lambda: sect(skill("sdd"), "Review verdicts"), [
        "agent-project:phase-reviewer", "must not be an agent that produced any of the work", "At most three rounds",
    ]),
    "closing round": (lambda: sect(skill("sdd"), "Closing round"), [
        "at most once per run", "If the list is empty, skip the round", "Do not open a second round",
        "decide nothing on their behalf", "protected paths changed since the design review",
    ]),
    "pull request": (lambda: sect(skill("sdd"), "Pull request"), [
        "never the default branch", "Never put security findings in a PR", "Never merge, tag or publish",
    ]),
    "docs": (lambda: skill("docs"), [
        "so do not ask them anything", "An agent's answer is always labelled `Resolver`", "Questions resolved by agents",
    ]),
    "plan": (lambda: skill("plan"), ["Do not continue until the plan passes review", "go on without waiting"]),
    "conductor": (lambda: skill("conductor"), [
        "**You do not read or write code.**", "never the worker that did the job", "You did not write this work, and you must not fix it",
        "at most three times", "Never sabotage the real working tree", "never restore a file you wrote yourself",
        "add the label `parked=<decisions.md ID>`", "Exceptions granted by the operator:", "`git revert` its commits",
    ]),
    "arch-review": (lambda: sect(skill("arch-review"), "Step 8", 2), ["Do not ask the operator", "Do not advance on anything but a pass"]),
    "security": (lambda: skill("security-review"), [
        "An agent never changes a threat's `:status:`", "never writes `decided_by=operator` without an operator answer from this run",
        "and the post gate never does", "They never accept, note, confirm or change a status",
    ]),
}


@pytest.mark.parametrize("name", CLAUSES)
def test_skill_states_each_autonomy_rule(name):
    get, clauses = CLAUSES[name]
    assert missing(get(), clauses) == []


@pytest.mark.parametrize("name", CLAUSES)
def test_removing_any_autonomy_rule_is_detected(name):
    get, clauses = CLAUSES[name]
    t = flat(get())
    for c in clauses:
        assert c in missing(t.replace(c, ""), clauses)


@pytest.mark.parametrize("name", PIPELINE_SKILLS)
def test_pipeline_skill_has_no_leftover_operator_gate(name):
    assert old_gates(name, skill(name)) == []


def test_leftover_gate_scan_detects_the_old_wording():
    assert old_gates("plan", "**Stop. Do not continue until the user explicitly approves.**")
    assert old_gates("sdd", "- Ask user: fix and re-run, or reset to plan?")
    assert old_gates("docs", skill("docs") + "\nDo not advance until the user explicitly approves.\n")


def test_only_sdd_and_security_review_use_the_question_tool():
    users = {n for n in PIPELINE_SKILLS if "AskUserQuestion" in skill(n)}
    assert users == {"sdd", "security-review"}


def test_sdd_uses_the_question_tool_only_in_interview_and_closing_round():
    t = skill("sdd")
    rest = t.replace(sect(t, "1. Interview and intent brief"), "").replace(sect(t, "Closing round"), "")
    assert "AskUserQuestion" not in rest


def test_interview_comes_after_guardrails_and_before_docs():
    t = skill("sdd")
    assert t.index("**Guardrails check**") < t.index("### 1. Interview and intent brief") < t.index("### Phase: docs")


@pytest.mark.parametrize("name", ["resolver", "phase-reviewer"])
def test_judging_agents_are_read_only(name):
    fm = re.match(r"---\n(.*?)\n---\n", rd("agents", f"{name}.md"), re.S).group(1)
    tools = re.search(r"^tools: (.*)$", fm, re.M).group(1)
    assert {x.strip() for x in tools.split(",")} == {"Read", "Grep", "Glob"}
    assert f"name: {name}\n" in fm


def test_resolver_example_has_every_documented_field_and_valid_values():
    t = rd("agents", "resolver.md")
    fields = re.findall(r"^- `([a-z_]+)`:", sect(t, "Output", 2), re.M)
    ex = json.loads(re.search(r"```json\n(.*?)\n```", t, re.S).group(1))
    assert list(ex) == fields
    assert ex["zone"] in ("free", "decide", "stop") and ex["confidence"] in ("high", "medium", "low")
    assert ex["basis"] in ("brief", "rule", "doc", "code", "knowledge", "convention")


def test_resolver_hands_back_stop_and_security_questions():
    s = flat(sect(rd("agents", "resolver.md"), "When you must not decide", 2))
    for c in ("new dependency", "contradict the brief", "accept, note or dismiss a security finding", "grant an exception", "never permission to act"):
        assert c in s


def test_worker_and_result_format_carry_question_tag():
    tag = r"\[question\].*\[/question\]|\[question\]<[^\n]*>\[/question\]"
    for t in (skill("conductor"), skill("implement"), rd("skills", "rules", "RULES.md")):
        assert re.search(tag, t)
