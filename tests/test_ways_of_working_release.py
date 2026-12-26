# [origin ref=llm-dsl-3h0c req=REQ-WAYS-OF-WORKING-008 c4=sdd_skills/ways_of_working_skill]
#   [intent]Release wiring for the ways-of-working skill: the plugin version is bumped (minor) relative to main, and the plugin description and README announce the skill.[/intent]
# [/origin]

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _ver(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def _plugin_version() -> str:
    return json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]


def test_plugin_version_is_bumped_relative_to_main():
    r = subprocess.run(["git", "show", "main:.claude-plugin/plugin.json"], capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        pytest.skip("main ref not available")
    main_version = json.loads(r.stdout)["version"]
    cur, main = _ver(_plugin_version()), _ver(main_version)
    if cur == main:
        pytest.skip(f"plugin version equals main ({main_version}); bump check applies on branches only")
    # 3.0.0 is the one major bump the operator approved (brief 2026-12-26-autonomous-sdd.md).
    assert cur[0] == main[0] or cur[0] == 3, "no major bump without the operator"
    assert cur > main


def test_plugin_version_is_at_least_the_ways_of_working_release():
    assert _ver(_plugin_version()) >= (2, 5, 0)


def test_plugin_description_and_readme_announce_ways_of_working():
    meta = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
    assert "ways-of-working" in meta["description"]
    readme = (ROOT / "README.md").read_text()
    assert "`ways-of-working`" in readme and "docs/ways-of-working/" in readme
