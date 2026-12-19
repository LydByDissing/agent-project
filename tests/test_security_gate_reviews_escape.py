# [origin ref=fix-reviews-protected-escape req=REQ-SECURITY-REVIEW-008 c4=sdd_skills/security_review]
#   [intent]Review-record cells may escape RST markup with backslashes; the gate reads them unescaped, so the docs build stays clean without changing what the gate sees.[/intent]
# [/origin]
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import security_gate_lib as lib  # noqa: E402

HEAD = """.. list-table::
   :header-rows: 1

   * - Run
     - Stage
     - Review
     - Base
     - Range
     - Tree
     - Protected
     - Findings
     - Outcome
"""


def table(protected: str, outcome: str = "ok") -> str:
    return HEAD + f"""   * - 4664df0d
     - post
     - 1
     - 508b2ec
     - 167fb23..ee8234b
     - abc
     - {protected}
     - 1
     - {outcome}
"""


def state(text: str) -> dict:
    return {"needs": {}, "reviews": lib.parse_reviews_text(text)}


def test_protected_cell_with_escaped_stars_parses_as_glob():
    rec = lib.parse_reviews_text(table(r"docs/source/security/\*\*=accepted skills/x.md=accepted"))[0]
    assert rec["protected"] == "docs/source/security/**=accepted skills/x.md=accepted"


def test_escaped_glob_accepts_security_path():
    rec = lib.parse_reviews_text(table(r"docs/source/security/\*\*=accepted"))[0]
    acc = [e.rpartition("=")[0] for e in lib.split_ids(rec["protected"]) if e.endswith("=accepted")]
    assert any(lib.glob_match(a, "docs/source/security/reviews.rst") for a in acc)


def test_escaping_an_existing_row_is_not_an_append_only_change():
    old = state(table("docs/source/security/**=accepted"))
    new = state(table(r"docs/source/security/\*\*=accepted"))
    assert lib.append_only_errs(old, new, "4664df0d", "0" * 40) == []


def test_real_change_to_row_is_still_reported_altered():
    old = state(table("docs/source/security/**=accepted"))
    new = state(table(r"docs/source/security/\*\*=accepted", outcome="changed"))
    errs = lib.append_only_errs(old, new, "4664df0d", "0" * 40)
    assert errs == ["review row run=4664df0d stage=post review=1 altered (since 00000000)"]


def test_reviews_rst_has_no_unescaped_double_star_in_cells():
    bad = [ln for ln in (ROOT / "docs/source/security/reviews.rst").read_text(encoding="utf-8").splitlines()
           if ln.lstrip().startswith(("* - ", "- ")) and re.search(r"(?<!\\)\*\*", ln)]
    assert bad == []


def test_skill_example_and_instruction_use_escaped_stars():
    t = (ROOT / "skills/security-review/SKILL.md").read_text(encoding="utf-8")
    assert r"- docs/source/security/\*\*=accepted" in t
    assert "write each `*` as `\\*`" in t


def test_escaped_space_cannot_smuggle_a_match_all_pattern():
    rec = lib.parse_reviews_text(table(r"skills/x.md\ *=accepted"))[0]
    assert lib.accepted_patterns(rec["protected"]) == []


def test_bare_star_patterns_are_never_accepted():
    assert lib.accepted_patterns("*=accepted **=accepted /**=accepted */**=accepted") == []


def test_real_paths_and_dir_globs_are_accepted():
    pats = lib.accepted_patterns("docs/source/security/**=accepted skills/x.md=accepted hooks/**=rejected")
    assert pats == ["docs/source/security/**", "skills/x.md"]


def test_other_cells_keep_backslashes():
    rec = lib.parse_reviews_text(table(r"docs/source/security/\*\*=accepted", outcome=r"a\*b"))[0]
    assert rec["outcome"] == r"a\*b"


def test_wildcard_first_segment_patterns_are_never_accepted():
    assert lib.accepted_patterns("?*=accepted *?=accepted [!/]*=accepted a*=accepted */x=accepted") == []


def test_wildcard_patterns_that_would_match_everything_are_rejected():
    for pat in ("?*", "*?", "[!/]*", "?/**", "[a-z]*/**"):
        assert lib.accepted_patterns(f"{pat}=accepted") == [], pat


def test_literal_directory_globs_still_accepted():
    assert lib.accepted_patterns("hooks/**=accepted skills/sdd/SKILL.md=accepted .claude-plugin/**=accepted") == ["hooks/**", "skills/sdd/SKILL.md", ".claude-plugin/**"]
