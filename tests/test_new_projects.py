# [origin ref=run-956e3267 req=REQ-NEW-PROJECTS-001,REQ-NEW-PROJECTS-002,REQ-NEW-PROJECTS-003,REQ-NEW-PROJECTS-004,REQ-NEW-PROJECTS-005,REQ-NEW-PROJECTS-006,REQ-NEW-PROJECTS-007 c4=sdd_skills/docs_skill]
#   [intent]Takes a fresh project through setup, docs build, threat records and both security checks with the real scripts, with Windows and Linux line endings, and checks the launcher, preflight and skill headers.[/intent]
# [/origin]

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import portable_lock  # noqa: E402
import preflight  # noqa: E402
import security_gate_lib as lib  # noqa: E402

FEAT, RUN = "FEAT-HELLO", "abcdef12"


def load_site():
    return preflight.site()


@pytest.fixture
def site(monkeypatch):
    """The site script without the package download; the interpreter running the tests builds the docs."""
    mod = load_site()
    monkeypatch.setattr(mod, "venv_ready", lambda docs: True)
    monkeypatch.setattr(preflight, "site", lambda: mod)
    return mod


def git(p: Path, *a) -> str:
    r = subprocess.run(["git", "-C", str(p), "-c", "user.name=t", "-c", "user.email=t@x", "-c", "commit.gpgsign=false", *a], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def project(tmp_path: Path, crlf: bool = False, branch: str = "main") -> Path:
    p = tmp_path / "hello"
    p.mkdir()
    git(p, "init", "-q", "-b", branch)
    git(p, "config", "core.autocrlf", "true" if crlf else "false")
    (p / "README.md").write_text("hello\n", encoding="utf-8")
    commit(p, "first")
    return p


def commit(p: Path, msg: str) -> str:
    git(p, "add", "-A")
    git(p, "commit", "-q", "--allow-empty", "-m", msg)
    return git(p, "rev-parse", "HEAD")


def write(p: Path, rel: str, text: str) -> None:
    (p / rel).parent.mkdir(parents=True, exist_ok=True)
    (p / rel).write_text(text, encoding="utf-8", newline="\n")


def snapshot(p: Path) -> dict:
    return {f: f.read_bytes() for f in p.rglob("*") if f.is_file() and ".git" not in f.relative_to(p).parts}


def sphinx(p: Path, *flags: str) -> subprocess.CompletedProcess:
    pytest.importorskip("sphinx_needs")
    pytest.importorskip("furo")
    return subprocess.run([sys.executable, "-m", "sphinx", "-q", "-E", "--no-color", *flags, "-b", "html", str(p / "docs/source"), str(p / "docs/_build/html")],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})


# --- a fresh project ---

def test_fresh_site_is_complete_and_builds_without_warnings(tmp_path, site):
    p = project(tmp_path)
    assert site.missing(p)
    site.add(p)
    assert site.missing(p) == [] and site.notes(p) == []
    r = sphinx(p, "-W")
    assert r.returncode == 0, r.stderr
    data = lib.load(p / "docs/source")
    assert data["reviews"] == [] and data["threats"] == []


def test_setup_leaves_only_files_to_commit(tmp_path, site):
    p = project(tmp_path)
    site.add(p)
    commit(p, "setup")
    for d in ("docs/.venv", "docs/_build", ".sdd"):
        write(p, f"{d}/x", "local")
    assert git(p, "status", "--porcelain") == ""


@pytest.mark.parametrize("crlf", [False, True], ids=["linux-endings", "windows-endings"])
def test_fresh_project_passes_both_security_checks(tmp_path, site, crlf):
    p = project(tmp_path, crlf, branch="trunk")
    base = git(p, "rev-parse", "HEAD")
    git(p, "checkout", "-q", "-b", "feat/hello")
    site.add(p)
    commit(p, "setup")
    write(p, "docs/source/specs/features/hello.rst",
          "Hello\n=====\n\n.. feat:: Hello\n   :id: FEAT-HELLO\n\n.. req:: Greets\n   :id: REQ-HELLO-001\n   :links: FEAT-HELLO\n   :c4_component: greeter\n")
    write(p, "docs/source/architecture/components/app.rst", "App\n===\n\nGreeter (``greeter``)\n~~~~~~~~~~~~~~~~~~~~~\n\nGreets.\n")
    site.append(p / "docs/source/specs/features/index.rst", "   hello\n")
    site.append(p / "docs/source/architecture/index.rst", "   components/app\n")
    head = commit(p, "docs")
    if crlf:  # a checkout on Windows gives every file Windows line endings
        git(p, "rm", "-q", "--cached", "-r", ".")
        git(p, "reset", "-q", "--hard")
        assert b"\r\n" in (p / "docs/source/index.rst").read_bytes()

    def threat(status, decision=""):
        return ("App\n===\n\n.. threat:: Injected name\n   :id: THREAT-APP-001\n" f"   :status: {status}\n{decision}"
                "   :severity: low\n   :stride: T\n   :c4_scope: greeter\n   :mitigation: Escape the name.\n   :links: REQ-HELLO-001\n\n   A name is printed.\n")

    def row(stage, start, h, tree, prot):
        cells = [RUN, stage, "1", base[:10], f"{start[:10]}..{h[:10]}", tree, prot, "1", "ok"]
        site.append(p / "docs/source/security/reviews.rst", "   * - " + "\n     - ".join(cells) + "\n")

    def gate(cmd, *a):
        env = {k: v for k, v in os.environ.items() if k not in (lib.REEXEC_ENV, lib.BD_CMD_ENV)}
        return subprocess.run([sys.executable, str(ROOT / "scripts/security_gate.py"), cmd, *a, "--repo", str(p)], capture_output=True, text=True, encoding="utf-8", env=env)

    epic = tmp_path / "epic.json"
    epic.write_text(json.dumps([{"id": "e", "labels": [f"base={base}", f"feat={FEAT}", f"run={RUN}"]}]))
    main = preflight.default_branch(p) or "trunk"

    def check(stage):
        return gate("check", "--feature", FEAT, "--stage", stage, "--epic", "e", "--main", main, "--bd-json", str(epic))

    def tree():
        return gate("tree-hash", "--feature", FEAT, "--run", RUN).stdout.strip()

    assert check("design").returncode == 1  # no review yet
    deferral = f'   :decisions: run={RUN} decided_by=agent at=2026-01-01T00:00:00Z answer="deferred: fix in code"\n'
    write(p, "docs/source/security/threat-model/app.rst", threat("open", deferral))
    site.append(p / "docs/source/security/threat-model/index.rst", "   app\n")
    row("design", base, head, tree(), "-")
    commit(p, "design review")
    r = check("design")
    assert r.returncode == 0, r.stderr
    b = sphinx(p, "-W")
    assert b.returncode == 0, b.stderr
    assert "THREAT-APP-001" in (p / "docs/_build/html/security/threat-model/app.html").read_text(encoding="utf-8")

    write(p, "src/hello.py", "print('hello')\n")
    code = commit(p, "code")
    assert check("post").returncode == 1  # the threat is still open
    write(p, "docs/source/security/threat-model/app.rst",
          threat("mitigated", deferral.rstrip() + f' ; run={RUN} decided_by=operator at=2026-01-02T00:00:00Z answer="confirmed"\n'))
    row("post", head, code, tree(), r"docs/source/security/\*\*=accepted")
    commit(p, "post review")
    r = check("post")
    assert r.returncode == 0, r.stderr
    write(p, "docs/source/about.rst", "Changed after the review\n========================\n")
    commit(p, "late change")
    assert check("post").returncode == 1


# --- an older project ---

OLD_CONF = '''project = "old"
extensions = ["sphinx_needs"]
html_theme = "furo"
needs_types = [
    dict(directive="feat", title="Feature", prefix="FEAT-", color="#BFD8D2", style="node"),
    dict(directive="req", title="Requirement", prefix="REQ-", color="#FEDCD2", style="node"),
    dict(directive="bug", title="My own type", prefix="BUG-", color="#FEDCD2", style="node"),
]
needs_fields = {"rationale": {"schema": {"type": "string"}, "default": "", "description": "own text"}}
needs_id_regex = "^(FEAT|REQ|BUG)-[A-Z0-9-]+"
calls = []


def setup(app):
    app.add_config_value("own_setup_ran", "yes", "html")'''


def old_project(tmp_path: Path) -> Path:
    p = project(tmp_path)
    write(p, "docs/source/conf.py", OLD_CONF)  # no newline at the end
    write(p, "docs/source/index.rst", "Old\n===\n\n.. bug:: Mine\n   :id: BUG-1-A\n")
    write(p, "docs/requirements.txt", "sphinx-needs>=2.0\n")
    write(p, ".gitignore", "*.log")
    commit(p, "old site")
    return p


def test_check_lists_gaps_and_changes_nothing(tmp_path, site):
    p = old_project(tmp_path)
    before = snapshot(p)
    gaps = site.missing(p)
    assert {g.split(":")[0] for g in gaps} >= {"docs/source/conf.py", "docs/source/security/reviews.rst", "docs/source/knowledge/index.rst", "docs/source/index.rst", ".gitignore"}
    assert any("sphinx-needs" in n for n in site.notes(p))
    assert snapshot(p) == before


def test_add_keeps_old_text_and_makes_threats_work(tmp_path, site):
    p = old_project(tmp_path)
    before = snapshot(p)
    site.add(p)
    after = snapshot(p)
    assert all(after[f].startswith(v) for f, v in before.items())
    assert site.missing(p) == []
    site.add(p)
    assert snapshot(p) == after  # nothing is added twice
    write(p, "docs/source/security/threat-model/app.rst", "App\n===\n\n.. threat:: T\n   :id: THREAT-APP-001\n   :severity: low\n\n   x\n")
    site.append(p / "docs/source/security/threat-model/index.rst", "   app\n")
    r = sphinx(p, "-W")
    assert r.returncode == 0, r.stderr
    assert "BUG-1-A" in (p / "docs/_build/html/index.html").read_text(encoding="utf-8")
    site.append(p / "docs/source/security/threat-model/index.rst", "   not-there\n")
    assert sphinx(p).returncode != 0  # a warning in the security pages fails the build


def test_added_text_uses_the_line_ending_of_the_file(tmp_path, site):
    f = tmp_path / "x.txt"
    f.write_bytes(b"a\r\nb")
    site.append(f, "c\nd\n")
    assert f.read_bytes() == b"a\r\nb\r\nc\r\nd\r\n"


def test_this_repo_needs_nothing_but_its_docs_environment():
    assert [m for m in load_site().missing(ROOT) if not m.startswith("docs/.venv")] == []


# --- preflight ---

def fake_bd(monkeypatch, version="bd version 0.49.6", rows="[]"):
    real = preflight.run
    calls = []

    def run(cmd, cwd):
        if cmd[0] != "bd":
            return real(cmd, cwd)
        calls.append(cmd)
        if cmd[1] == "--version":
            return (0, version) if version else (127, "")
        if cmd[1:3] == ["init", "--help"]:
            return 0, "--quiet --skip-hooks"
        if cmd[1] == "init":
            (cwd / ".beads").mkdir()
        return 0, rows
    monkeypatch.setattr(preflight, "run", run)
    return calls


def test_preflight_reports_adds_once_and_is_then_ready(tmp_path, site, monkeypatch, capsys):
    calls = fake_bd(monkeypatch)
    p = project(tmp_path)
    before = snapshot(p)
    assert preflight.main(["--repo", str(p)]) == 3
    assert snapshot(p) == before
    assert preflight.main(["--repo", str(p), "--add"]) == 0
    assert ["bd", "init", "--prefix", "hello", "--quiet", "--skip-hooks"] in calls
    capsys.readouterr()
    assert preflight.main(["--repo", str(p)]) == 0
    assert not re.search(r"^(add|fix)", capsys.readouterr().out, re.M)


@pytest.mark.parametrize("version", ["", "bd version 0.48.1"])
def test_preflight_names_a_missing_or_old_bd_and_adds_nothing(tmp_path, site, monkeypatch, capsys, version):
    fake_bd(monkeypatch, version)
    p = project(tmp_path)
    before = snapshot(p)
    assert preflight.main(["--repo", str(p), "--add"]) == 4
    assert "fix  bd" in capsys.readouterr().out
    assert snapshot(p) == before


def test_preflight_needs_a_commit(tmp_path, site, monkeypatch, capsys):
    fake_bd(monkeypatch)
    git(tmp_path, "init", "-q")
    assert preflight.main(["--repo", str(tmp_path)]) == 4
    assert "no commit yet" in capsys.readouterr().out


@pytest.mark.parametrize("branch", ["main", "master", "trunk"])
def test_default_branch_is_detected(tmp_path, branch):
    assert preflight.default_branch(project(tmp_path, branch=branch)) == branch


def test_default_branch_follows_the_remote(tmp_path):
    p = project(tmp_path, branch="develop")
    subprocess.run(["git", "clone", "-q", str(p), str(tmp_path / "clone")], check=True, capture_output=True)
    git(tmp_path / "clone", "checkout", "-q", "-b", "main")
    assert preflight.default_branch(tmp_path / "clone") == "develop"


@pytest.mark.parametrize("rows", ['[{"id":"x-1","status":"open"},{"id":"x-0","status":"closed"}]', '{"data":[{"id":"x-1","status":"in_progress"}]}'])
def test_open_epic_id_is_read_from_json(tmp_path, monkeypatch, rows):
    fake_bd(monkeypatch, rows=rows)
    assert preflight.open_epic(tmp_path, "FEAT-X") == "x-1"


def test_two_open_epics_are_an_error(tmp_path, monkeypatch):
    fake_bd(monkeypatch, rows='[{"id":"a","status":"open"},{"id":"b","status":"open"}]')
    with pytest.raises(RuntimeError, match="more than one"):
        preflight.open_epic(tmp_path, "FEAT-X")


# --- launcher, lock, line endings ---

def bash() -> str:
    if sys.platform == "win32":
        found = [p / "bin/bash.exe" for p in Path(shutil.which("git") or "x").parents if (p / "bin/bash.exe").exists()]
        exe = str(found[0]) if found else None
    else:
        exe = shutil.which("bash")
    return exe or pytest.skip("bash not available")


def launch(*args, env=None, **kw):
    return subprocess.run([bash(), (ROOT / "scripts/py.sh").as_posix(), *args], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "SDD_PYTHON": Path(sys.executable).as_posix(), **(env or {})}, **kw)


def test_launcher_passes_input_arguments_and_exit_code():
    r = launch("-c", "import sys; print(sys.stdin.read(), sys.argv[1:], sys.flags.utf8_mode); sys.exit(7)", "a b", "ø", input="payload")
    assert (r.returncode, r.stdout.strip()) == (7, "payload ['a b', 'ø'] 1")


def test_launcher_says_what_is_wrong_without_python(tmp_path):
    env = {"SDD_PYTHON": "", "PATH": str(tmp_path)}
    r = subprocess.run([bash(), "--noprofile", "-c", f'PATH="{tmp_path.as_posix()}"; . "{(ROOT / "scripts/py.sh").as_posix()}" x.py'], capture_output=True, text=True, encoding="utf-8", env={**os.environ, **env})
    assert r.returncode == 127 and "no Python 3.11" in r.stderr and len(r.stderr.strip().splitlines()) == 1


def test_hooks_and_mcp_server_use_the_launcher():
    hooks = (ROOT / "hooks/hooks.json").read_text(encoding="utf-8")
    commands = [h["command"] for ev in json.loads(hooks)["hooks"].values() for e in ev for h in e["hooks"]]
    assert commands and all(c.startswith('bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/') for c in commands)
    assert "scripts/py.sh" in (ROOT / "mcp-servers.json").read_text(encoding="utf-8")


def test_lock_blocks_a_second_holder_and_is_released(tmp_path):
    f = tmp_path / "lock"
    a, b = (os.open(f, os.O_RDWR | os.O_CREAT) for _ in range(2))
    portable_lock.lock_nb(a)
    with pytest.raises(BlockingIOError):
        portable_lock.lock_nb(b)
    os.close(a)
    portable_lock.lock_nb(b)
    os.close(b)


def test_hash_ignores_line_endings_and_nothing_else():
    one = lib.tree_digest([("a", b"x\ny\n")])
    assert one == lib.tree_digest([("a", b"x\r\ny\r\n")])
    others = [b"x\ny", b"x\n\ny\n", b"x \ny\n", b"x\ry\r"]
    assert all(lib.tree_digest([("a", o)]) != one for o in others)
    assert lib.tree_digest([("a", b"\0\r\n")]) != lib.tree_digest([("a", b"\0\n")])


def test_rules_of_working_are_protected_by_default(tmp_path):
    assert lib.protected_hits(tmp_path, ["docs/ways-of-working/rules.md"]) == ["docs/ways-of-working/rules.md"]


# --- skill texts ---

def header_errors(text: str, folder: str) -> list[str]:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return ["header does not start on line 1"]
    errs = [f"no {k}" for k in ("name", "description") if not re.search(rf"^{k}: *\S", m.group(1), re.M)]
    return errs + ([] if f"name: {folder}\n" in m.group(1) + "\n" else ["name differs from folder"])


SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_skill_header_is_on_line_one(path):
    text = path.read_text(encoding="utf-8")
    assert header_errors(text, path.parent.name) == []
    assert header_errors("<!-- comment -->\n" + text, path.parent.name)


def portability_errors(t: str) -> list[str]:
    checks = {
        "python called by name": r"(?:^|[\s(`])python3? (?!3|environment|venv)[-\"\w<$]",
        "hardcoded default branch": r"--main main\b",
        "id read from the list output": r"bd list[^\n]*\|\s*head",
        "relative plugin path": r"Read `?skills/",
        "helpers read from the project": r"CLAUDE_PROJECT_DIR\}?/src",
        "make is needed": r"&& make ",
    }
    return [name for name, pat in checks.items() if re.search(pat, t, re.M)]


@pytest.mark.parametrize("name", ["sdd", "docs", "plan", "conductor", "arch-review", "security-review", "ways-of-working"])
def test_skill_text_works_in_any_project(name):
    assert portability_errors((ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")) == []


def test_portability_check_detects_the_old_wording():
    old = 'python3 "$GATE" check --main main\nE=$(bd list --type epic | head -1)\nRead skills/rules/RULES.md\n"$CLAUDE_PROJECT_DIR/src"\ncd docs && make html\n'
    assert len(portability_errors(old)) == 6


def test_setup_asks_once_and_before_the_interview():
    t = (ROOT / "skills/sdd/SKILL.md").read_text(encoding="utf-8")
    setup = t[t.index("**Preflight**"):t.index("**Guardrails check**")]
    flat = re.sub(r"\s+", " ", setup)
    for c in ("ask once with one yes or no question", "one commit of its own", "After a no, stop and say what is missing", "Nothing to add or fix: say nothing and ask nothing"):
        assert c in flat
    assert t.index("**Preflight**") < t.index("### 1. Interview and intent brief")


def test_shell_scripts_keep_linux_line_endings_on_a_windows_checkout(tmp_path):
    p = project(tmp_path, crlf=True)
    write(p, "a.sh", "echo hi\n")
    commit(p, "script")

    def checkout() -> bytes:
        (p / "a.sh").unlink()
        git(p, "checkout", "--", "a.sh")
        return (p / "a.sh").read_bytes()
    assert b"\r\n" in checkout()  # what happens without the rule
    shutil.copy(ROOT / ".gitattributes", p / ".gitattributes")
    assert b"\r\n" not in checkout()
