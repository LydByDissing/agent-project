#!/usr/bin/env python3
# [origin ref=llm-dsl-5db,run-956e3267 req=REQ-DESIGN-CHAT-003,REQ-NEW-PROJECTS-001,REQ-NEW-PROJECTS-002,REQ-NEW-PROJECTS-005 c4=sdd_skills/docs_skill]
#   [intent]Creates the Sphinx documentation site for a project, lists what an older site is missing, adds only that, and builds the site.[/intent]
#   [inv]Existing text is never changed: files are created when absent, and otherwise only appended to.[/inv]
# [/origin]
"""Bootstrap a Sphinx + sphinx-needs documentation site in ./docs/ for SDD projects.

Creates the full structure for C4 architecture diagrams and sphinx-needs
requirements (features, requirements, ADRs) and the security records. Safe to
run multiple times: it adds what is missing and never changes existing text.

    bootstrap_sphinx.py           create the site, or add what is missing
    bootstrap_sphinx.py --check   list what is missing, change nothing (exit 3)
    bootstrap_sphinx.py --build   build the site to docs/_build/html

Also creates docs/.venv and installs docs/requirements.txt into it so Sphinx
never touches the system Python.
"""

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path


DOCS_DIR = Path("docs")
SOURCE_DIR = DOCS_DIR / "source"

CONF_PY = '''\
project = "{project_name}"
author = "Architecture Team"
release = "0.1.0"

extensions = ["sphinx_needs"]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_theme = "furo"
html_static_path = ["_static"]

# sphinx-needs: custom types for SDD
needs_types = [
    dict(directive="feat", title="Feature", prefix="FEAT-", color="#BFD8D2", style="node"),
    dict(directive="req", title="Requirement", prefix="REQ-", color="#FEDCD2", style="node"),
    dict(directive="adr", title="Architecture Decision Record", prefix="ADR-", color="#DF744A", style="node"),
]

# Extra fields beyond the sphinx-needs defaults (sphinx-needs >= 2.0 dict format)
_str_field = {{"schema": {{"type": "string"}}, "default": ""}}
needs_fields = {{
    "rationale":    {{**_str_field, "description": "WHY this requirement or decision exists"}},
    "acceptance":   {{**_str_field, "description": "Testable criterion, copied verbatim into bd task [accept]"}},
    "non_goal":     {{**_str_field, "description": "What this requirement explicitly does NOT cover"}},
    "c4_component": {{**_str_field, "description": "C4 L3 component id that owns this requirement"}},
    "c4_container": {{**_str_field, "description": "C4 L2 container this component lives in"}},
    "c4_scope":     {{**_str_field, "description": "ADR: space-separated component/container ids, or 'system'"}},
}}

needs_id_required = True
needs_id_regex = "^(FEAT|REQ|ADR)-[A-Z0-9-]+"
needs_default_layout = "clean"
'''

SECURITY_MARK = "# --- agent-project: security records ---"

# Appended to every conf.py that lacks it, so new and older sites get the same code.
SECURITY_CONF = SECURITY_MARK + '''
# Added by the plugin. Adds to the settings above and overrides none of them.
import logging as _logging
import re as _re

if not {"sphinx_needs", "sphinxcontrib.needs"} & set(globals().get("extensions", [])):
    extensions = [*globals().get("extensions", []), "sphinx_needs"]

_sec_types = [
    dict(directive="feat", title="Feature", prefix="FEAT-", color="#BFD8D2", style="node"),
    dict(directive="req", title="Requirement", prefix="REQ-", color="#FEDCD2", style="node"),
    dict(directive="adr", title="Architecture Decision Record", prefix="ADR-", color="#DF744A", style="node"),
    dict(directive="threat", title="Threat", prefix="THREAT-", color="#F2B8B5", style="node"),
    dict(directive="risk", title="Accepted Risk", prefix="RISK-", color="#F7D9A8", style="node"),
]
# Setting needs_types replaces the types sphinx-needs has by default, so name them too.
_types = globals().get("needs_types") or [
    dict(directive="req", title="Requirement", prefix="R_", color="#BFD8D2", style="node"),
    dict(directive="spec", title="Specification", prefix="S_", color="#FEDCD2", style="node"),
    dict(directive="impl", title="Implementation", prefix="I_", color="#DF744A", style="node"),
    dict(directive="test", title="Test Case", prefix="T_", color="#DCB239", style="node"),
    dict(directive="need", title="Need", prefix="N_", color="#9856a5", style="node"),
]
if isinstance(_types, dict):
    needs_types = {**{t["directive"]: {k: v for k, v in t.items() if k != "directive"} for t in _sec_types}, **_types}
else:
    needs_types = list(_types) + [t for t in _sec_types if t["directive"] not in {x["directive"] for x in _types}]

_sec_fields = {
    "rationale": "WHY this requirement or decision exists",
    "acceptance": "Testable criterion, copied verbatim into bd task [accept]",
    "non_goal": "What this requirement explicitly does NOT cover",
    "c4_component": "C4 L3 component id that owns this requirement",
    "c4_container": "C4 L2 container this component lives in",
    "c4_scope": "Space-separated component/container ids, or 'system'",
    "stride": "Threat: STRIDE category (S, T, R, I, D, E)",
    "mitigation": "Threat: how it is mitigated, or why not",
    "run": "Risk: SDD run id in which the risk was accepted",
    "decided_by": "Threat/Risk: who decided (must be 'operator')",
    "severity": "Threat: severity (crit, high, med, low)",
    "decisions": "Threat: append-only operator decision entries",
    "supersedes": "Threat/Risk: id of the record this one replaces",
}
_options = {o.get("name") if isinstance(o, dict) else o for o in globals().get("needs_extra_options", [])}
needs_fields = {
    **{k: {"schema": {"type": "string"}, "default": "", "description": v} for k, v in _sec_fields.items()
       if k not in _options},
    **globals().get("needs_fields", {}),
}

_id_regex = globals().get("needs_id_regex", "^[A-Z0-9_]{5,}")
if not all(_re.match(_id_regex, i) for i in ("FEAT-A", "REQ-A-001", "ADR-001", "THREAT-A-001", "RISK-001")):
    needs_id_regex = f"(?:{_id_regex})|^(FEAT|REQ|ADR|THREAT|RISK)-[A-Z0-9-]+"


class _SecurityWarnings(_logging.Handler):
    def __init__(self, srcdir):
        super().__init__(_logging.WARNING)
        self.hits = []
        self.folder = str(srcdir).replace("\\\\", "/").rstrip("/").lower() + "/security/"

    def emit(self, record):
        loc = getattr(record, "location", None) or ""
        if isinstance(loc, tuple):  # (page, line), before Sphinx turns it into a path
            loc = loc[0] or ""
        elif not isinstance(loc, str):
            from sphinx.util.logging import get_node_location

            loc = get_node_location(loc) or ""
        loc = loc.replace("\\\\", "/")
        msg = record.getMessage()
        if loc.startswith("security/") or self.folder in f"{loc} {msg}".replace("\\\\", "/").lower():
            self.hits.append(f"{loc}: {msg}")


_setup_before = globals().get("setup")


def setup(app):
    """Fail the build on warnings in the security pages, so no record is lost silently."""
    from sphinx.errors import ExtensionError

    meta = _setup_before(app) if _setup_before else None
    h = _SecurityWarnings(app.srcdir)
    _logging.getLogger("sphinx").addHandler(h)

    def fail(app, exc):
        _logging.getLogger("sphinx").removeHandler(h)
        if exc is None and h.hits:
            raise ExtensionError("warnings in docs/source/security/**:\\n" + "\\n".join(h.hits))

    app.connect("build-finished", fail)
    return meta
'''

REQUIREMENTS_TXT = '''\
sphinx>=7.0
furo
sphinx-needs>=7.0
sphinx-autobuild
'''

MAKEFILE = '''\
SPHINXOPTS    ?=
SPHINXBUILD   ?= .venv/bin/sphinx-build
SOURCEDIR     = source
BUILDDIR      = _build

help:
\t@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help live Makefile

live:
\t.venv/bin/sphinx-autobuild "$(SOURCEDIR)" "$(BUILDDIR)/html" $(SPHINXOPTS)

%: Makefile
\t@$(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)
'''

INDEX_RST = '''\
.. _{project_name_slug}-docs:

{project_name}
{underline}

.. toctree::
   :maxdepth: 2
   :caption: Architecture

   architecture/index

.. toctree::
   :maxdepth: 2
   :caption: Specifications

   specs/index

.. toctree::
   :maxdepth: 2
   :caption: Security

   security/index

.. toctree::
   :maxdepth: 2
   :caption: Knowledge Bank

   knowledge/index

.. toctree::
   :maxdepth: 1
   :caption: Design Log

   design_log/index

.. toctree::
   :maxdepth: 1
   :caption: About

   about
'''

ABOUT_RST = '''\
About
=====

This documentation is maintained using the **SDD docs skill**.

Architecture diagrams follow the `C4 model <https://c4model.com>`_ and
`ArchiMate <https://www.opengroup.org/archimate-forum>`_, authored in
`PlantUML <https://plantuml.com>`_ and pre-rendered to SVG.

Requirements are tracked with `sphinx-needs <https://sphinx-needs.com>`_ using
five directive types:

- ``.. feat::`` — a user-facing feature (groups requirements)
- ``.. req::`` — a single requirement belonging to a feature
- ``.. adr::`` — an architecture decision record
- ``.. threat::`` — a threat found by a security review
- ``.. risk::`` — a risk the operator accepted
'''

ARCH_INDEX_RST = '''\
Architecture
============

System architecture documented using the `C4 model <https://c4model.com>`_
and `ArchiMate <https://www.opengroup.org/archimate-forum>`_.

Diagrams are authored as PlantUML source files (``diagrams/*.puml``) and
pre-rendered to SVG. To regenerate all diagrams run::

   python <skill-path>/scripts/generate_diagrams.py

.. toctree::
   :maxdepth: 2

   context
   containers
'''

CONTEXT_RST = '''\
System Context
==============

.. note::

   **Status: draft** — run the docs skill C4 interview to populate this page.

The system context diagram shows the system in scope and its relationships
with users and external systems.

Once ``diagrams/context.puml`` is filled in and rendered, show it here::

   .. image:: diagrams/context.svg
      :alt: System Context Diagram
      :align: center
      :width: 100%

Elements
--------

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Name
     - Type
     - Purpose
   * - *TBD*
     - *TBD*
     - *TBD*

Key Relationships
-----------------

*TBD*

Assumptions & Open Questions
-----------------------------

* [ ] To be captured during architecture interview
'''

CONTAINERS_RST = '''\
Containers
==========

.. note::

   **Status: draft** — run the docs skill C4 interview to populate this page.

The container diagram zooms into the system boundary and shows the major
deployable units: applications, services, and data stores.

Once ``diagrams/containers.puml`` is filled in and rendered, show it here::

   .. image:: diagrams/containers.svg
      :alt: Container Diagram
      :align: center
      :width: 100%

Elements
--------

.. list-table::
   :header-rows: 1
   :widths: 20 20 20 40

   * - Name
     - Type
     - Technology
     - Purpose
   * - *TBD*
     - *TBD*
     - *TBD*
     - *TBD*

Key Relationships
-----------------

*TBD*

Assumptions & Open Questions
-----------------------------

* [ ] To be captured during architecture interview
'''

CONTEXT_PUML = '''\
@startuml context
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Context.puml

title System Context: [System Name]

Person(user, "[Role]", "[Description]")
System_Boundary(sys, "[System Name]") {
    System(core, "[System Name]", "[Purpose]")
}
System_Ext(ext1, "[External System]", "[Purpose]")

Rel(user, core, "[Interaction]", "[Protocol]")
Rel(core, ext1, "[Interaction]", "[Protocol]")

SHOW_LEGEND()
@enduml
'''

CONTAINERS_PUML = '''\
@startuml containers
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml

title Container Diagram: [System Name]

Person(user, "[Role]", "[Description]")

System_Boundary(sys, "[System Name]") {
    Container(app, "[App Name]", "[Tech]", "[Responsibility]")
    ContainerDb(db, "[DB Name]", "[Tech]", "[What it stores]")
}

System_Ext(ext, "[External]", "[Purpose]")

Rel(user, app, "[How]", "[Protocol]")
Rel(app, db, "[How]", "SQL")
Rel(app, ext, "[How]", "[Protocol]")

SHOW_LEGEND()
@enduml
'''

SPECS_INDEX_RST = '''\
Specifications
==============

Features, requirements, and architecture decision records (ADRs).

All items are tracked with `sphinx-needs <https://sphinx-needs.com>`_.

Requirement IDs follow the pattern ``REQ-<FEATURE>-<NNN>``.
Feature IDs follow the pattern ``FEAT-<NAME>``.
ADR IDs follow the pattern ``ADR-<NNN>``.

.. toctree::
   :maxdepth: 2

   features/index
   adrs/index

Traceability Matrix
-------------------

All requirements across all features:

.. needtable::
   :types: req
   :columns: id, title, status, c4_component
   :style: table
'''

DESIGN_LOG_INDEX_RST = '''\
Design Log
==========

Record of design decisions made during development. Each design log entry
documents the decision, its rationale, and alternatives considered.

Design log entries are organized by feature and named ``FEAT-<NAME>-<RRR>.rst``,
where ``FEAT-<NAME>`` is the feature ID and ``<RRR>`` is a revision number.

Quick Lookup
------------

Find entries for a feature::

   grep -r "FEAT-XXX" docs/source/design_log/

Find entries mentioning a component::

   grep -r "c4_component: component_id" docs/source/design_log/

.. toctree::
   :maxdepth: 1

'''

FEATURES_INDEX_RST = '''\
Features
========

.. toctree::
   :maxdepth: 1

'''

ADRS_INDEX_RST = '''\
Architecture Decision Records
==============================

ADRs capture significant architectural decisions: what was decided, why,
and what alternatives were rejected.

.. toctree::
   :maxdepth: 1

'''

SECURITY_INDEX_RST = '''\
Security
========

The threat model and the risks the operator has accepted. Both are written by
the security review of a ``/sdd`` run: once for the design and once for the
code. ``threat-model/index`` has one page per container.

.. toctree::
   :maxdepth: 2

   threat-model/index
   accepted-risks
   reviews
'''

THREAT_INDEX_RST = '''\
Threat Model
============

One page per container. Threats are ``threat`` needs with the id
``THREAT-<CONTAINER>-NNN``. They are never changed or deleted. A new record
replaces an old one.

.. toctree::
   :maxdepth: 1

'''

ACCEPTED_RISKS_RST = '''\
Accepted Risks
==============

Risks the operator chose to accept, as ``risk`` needs with the reason given at
the time.
'''

# The header names the columns for the gate script. The first row only keeps the
# table valid while there are no reviews: the script skips rows without a run id.
REVIEWS_RST = '''\
Security Reviews
================

One row per security review. The gate script reads this table, so keep the header
as it is and only add rows. ``-`` means no value.

.. list-table::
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
   * - no reviews yet
     - \\-
     - \\-
     - \\-
     - \\-
     - \\-
     - \\-
     - \\-
     - \\-
'''

KNOWLEDGE_INDEX_RST = '''\
Knowledge Bank
==============

What agents have researched, one page per topic. These pages are evidence.
Decisions are in the specs, ADRs and design log.

.. toctree::
   :maxdepth: 1

'''

IGNORES = ("docs/.venv/", "docs/_build/", ".sdd/")

# Needed by every run, also in a site made by an older version.
NEEDED_PAGES = {
    "security/index.rst": SECURITY_INDEX_RST,
    "security/threat-model/index.rst": THREAT_INDEX_RST,
    "security/accepted-risks.rst": ACCEPTED_RISKS_RST,
    "security/reviews.rst": REVIEWS_RST,
    "knowledge/index.rst": KNOWLEDGE_INDEX_RST,
    "design_log/index.rst": DESIGN_LOG_INDEX_RST,
}
NEEDED_LINKS = {"security/index": "Security", "knowledge/index": "Knowledge Bank", "design_log/index": "Design Log"}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def append(path: Path, text: str) -> None:
    """Add text at the end, in the line ending the file already uses."""
    old = path.read_bytes() if path.exists() else b""
    nl = b"\r\n" if b"\r\n" in old else b"\n"
    sep = b"" if not old or old.endswith(b"\n") else nl
    path.write_bytes(old + sep + text.encode("utf-8").replace(b"\n", nl))


def venv_python(docs: Path) -> Path:
    for rel in ("Scripts/python.exe", "bin/python"):
        if (docs / ".venv" / rel).exists():
            return docs / ".venv" / rel
    return docs / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def packages(docs: Path) -> list[str]:
    """What the plugin itself needs, also when the project's requirements.txt does not name it."""
    conf = read(docs / "source" / "conf.py")
    return ["sphinx>=7.0", "sphinx-needs>=7.0"] + (["furo"] if not conf or re.search(r"\bfuro\b", conf) else [])


VENV_CHECK = """
import importlib, sys
from importlib.metadata import version
for m in sys.argv[1:]:
    importlib.import_module(m)
sys.exit(int(version("sphinx-needs").split(".")[0]) < 7)
"""


def venv_ready(docs: Path) -> bool:
    py = venv_python(docs)
    mods = [re.split("[>=]", p)[0].replace("-", "_") for p in packages(docs)]
    return py.exists() and subprocess.run([str(py), "-c", VENV_CHECK, *mods], capture_output=True).returncode == 0


def conf_complete(text: str) -> bool:
    words = ("threat", "risk", "stride", "mitigation", "decided_by", "severity", "decisions", "supersedes", "THREAT", "RISK")
    return SECURITY_MARK in text or all(re.search(rf"\b{w}\b", text) for w in words)


def ignored(repo: Path, entry: str) -> bool:
    git = shutil.which("git")
    if git and (repo / ".git").exists():
        r = subprocess.run([git, "-C", str(repo), "check-ignore", "-q", "--no-index", entry + "x"], capture_output=True)
        return r.returncode == 0
    return entry in read(repo / ".gitignore").splitlines()


def no_ignores(repo: Path) -> list[str]:
    return [e for e in IGNORES if not ignored(repo, e)]


def absent_pages(src: Path) -> list[str]:
    own_index = read(src / "security" / "index.rst")
    pages = [p for p in NEEDED_PAGES if not (src / p).exists()]
    if own_index and "threat-model/index" not in own_index:  # the site lists its threat pages in its own way
        pages = [p for p in pages if p != "security/threat-model/index.rst"]
    return pages


def links_to(entry: str, page: str) -> bool:
    """Whether a toctree entry covers the page. As in Sphinx, * stops at a slash and ** does not."""
    m = re.search(r"<([^<>]+)>$", entry)
    want = re.sub(r"\.(rst|md)$", "", (m.group(1) if m else entry).lstrip("/"))
    pat = "".join({"**": ".*", "*": "[^/]*", "?": "[^/]"}.get(p, re.escape(p)) for p in re.split(r"(\*\*|\*|\?)", want))
    return re.fullmatch(pat, page) is not None


def home(src: Path) -> Path:
    """The page the site starts at."""
    m = re.search(r"^(?:root_doc|master_doc)\s*=\s*[\"']([^\"']+)", read(src / "conf.py"), re.M)
    root = m.group(1) if m else "index"
    found = [src / f"{root}{s}" for s in (".rst", ".md", ".txt") if (src / f"{root}{s}").exists()]
    return found[0] if found else src / f"{root}.rst"


def unlinked(src: Path) -> list[str]:
    page = home(src)
    lines = [ln for ln in read(page).splitlines() if ln.strip() and (ln[:1].isspace() or page.suffix != ".rst")]
    return [d for d in NEEDED_LINKS if not any(links_to(ln.strip(), d) for ln in lines)]


def block_names() -> tuple[list[str], list[str]]:
    types = re.findall(r'directive="(\w+)"', SECURITY_CONF.split("_types = globals()")[0])
    fields = re.findall(r'^    "(\w+)":', SECURITY_CONF, re.M)
    return types, fields


def toml_gaps(src: Path) -> list[str]:
    """Settings in a needs_from_toml file replace those in conf.py, so they must be complete there."""
    conf = read(src / "conf.py")
    m = re.search(r"^needs_from_toml\s*=\s*[\"']([^\"']+)", conf, re.M)
    if not m:
        return []
    t = re.search(r"^needs_from_toml_table\s*=\s*(\[[^\]]*\])", conf, re.M)
    try:
        data = tomllib.loads(read(src / m.group(1)))
    except tomllib.TOMLDecodeError as err:
        return [f"docs/source/{m.group(1)}: cannot be read ({err})"]
    for key in ast.literal_eval(t.group(1)) if t else []:
        data = data.get(key, {})
    needs = data.get("needs", {})
    types, fields = block_names()
    out = []
    if "types" in needs:
        have = set(needs["types"]) if isinstance(needs["types"], dict) else {x.get("directive") for x in needs["types"]}
        out += [f"type {x}" for x in types if x not in have]
    if "fields" in needs:
        out += [f"field {x}" for x in fields if x not in needs["fields"]]
    if "id_regex" in needs:
        out += [f"id prefix {x}" for x in ("FEAT-A", "REQ-A-001", "ADR-001", "THREAT-A-001", "RISK-001") if not re.match(needs["id_regex"], x)]
    return [f"docs/source/{m.group(1)}: add to the needs settings: {', '.join(out)}"] if out else []


def held_below_7(reqs: str) -> bool:
    m = re.search(r"^sphinx-needs(?:\[[^\]]*\])?([^#;\n]*)", reqs, re.M | re.I)
    for op, major, minor in re.findall(r"(===?|~=|<=|<)\s*(\d+)((?:\.\d+)*)", m.group(1)) if m else []:
        if int(major) < 7 or (op == "<" and int(major) == 7 and not re.search("[1-9]", minor)):
            return True
    return False


def problems(repo: Path) -> list[str]:
    """What the operator must change by hand first. Nothing is added while there is one."""
    src = repo / SOURCE_DIR
    if not (src / "conf.py").exists():
        return []
    page, out = home(src), toml_gaps(src)
    if not page.exists():
        out.append(f"docs/source: the first page of the docs site was not found (looked for {page.name}): create it")
    elif page.suffix != ".rst" and (links := unlinked(src)):
        out.append(f"docs/source/{page.name}: add these pages to a toctree in it: {', '.join(links)}")
    if held_below_7(read(repo / DOCS_DIR / "requirements.txt")):
        out.append("docs/requirements.txt: sphinx-needs is held below 7.0, raise it to >=7.0")
    return out


def missing(repo: Path) -> list[str]:
    """What a run needs and the project lacks. Changes nothing."""
    src = repo / SOURCE_DIR
    out = []
    if not (src / "conf.py").exists():
        out.append("docs/: documentation site (Sphinx) with architecture, specs, security, knowledge and design log pages")
    else:
        if not conf_complete(read(src / "conf.py")):
            out.append("docs/source/conf.py: a marked block at the end, for threat and risk records")
        out += [f"docs/source/{p}: new page" for p in absent_pages(src)]
        out += [f"docs/source/{home(src).name}: link to {d}, at the end" for d in unlinked(src) if home(src).suffix == ".rst"]
    if not venv_ready(repo / DOCS_DIR):
        out.append("docs/.venv: Python environment for the docs, with Sphinx, sphinx-needs 7 or newer and the packages in docs/requirements.txt (download)")
    return out + [f".gitignore: {e}" for e in no_ignores(repo)]


def notes(repo: Path) -> list[str]:
    """Things worth knowing that this script does not change by itself."""
    src = repo / SOURCE_DIR
    out = []
    m = re.search(r"^sphinx-needs\s*(>=\s*([0-6])(\.\d+)*)?\s*$", read(repo / DOCS_DIR / "requirements.txt"), re.M)
    reqs = read(repo / DOCS_DIR / "requirements.txt")
    if reqs and not re.search(r"^sphinx-needs\b", reqs, re.M | re.I):
        out.append("docs/requirements.txt: add sphinx-needs>=7.0, other builds of this site need it too")
    if m:
        out.append("docs/requirements.txt: raise sphinx-needs to >=7.0, needs_fields does not exist in older versions")
    if ":id: ADR-001" in (t := read(src / "specs" / "adrs" / "adr-001-example.rst")) and "Example Decision" in t:
        out.append("docs/source/specs/adrs/adr-001-example.rst: example decision that counts for every feature, delete it")
    return out


def setup_venv(docs_dir: Path) -> None:
    if venv_ready(docs_dir):
        print(f"  skip   {docs_dir / '.venv'}  (already complete)")
        return
    if not venv_python(docs_dir).exists():
        print(f"  create {docs_dir / '.venv'}  (Python venv)")
        subprocess.run([sys.executable, "-m", "venv", str(docs_dir / ".venv")], check=True)
    py = str(venv_python(docs_dir))
    if subprocess.run([py, "-m", "pip", "--version"], capture_output=True).returncode != 0:  # an earlier attempt stopped halfway
        if subprocess.run([py, "-m", "ensurepip"], capture_output=True).returncode != 0:
            raise RuntimeError("docs/.venv has no pip: install your system's Python venv package (python3-venv on Debian and Ubuntu) and run this again")
    req = docs_dir / "requirements.txt"
    print(f"  pip install -r {req} (into venv) ...")
    subprocess.run([py, "-m", "pip", "install", "-r", str(req), *packages(docs_dir), "-q", "--disable-pip-version-check"], check=True)


def write_if_missing(path: Path, content: str) -> None:
    if path.exists():
        print(f"  skip   {path}  (already exists)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    print(f"  create {path}")


def detect_project_name() -> str:
    cwd = Path.cwd()
    for candidate in [cwd / "pyproject.toml", cwd / "setup.cfg"]:
        if candidate.exists():
            for line in read(candidate).splitlines():
                if line.startswith("name"):
                    parts = line.split("=", 1)
                    if len(parts) == 2:
                        return parts[1].strip().strip('"').strip("'")
    pkg = cwd / "package.json"
    if pkg.exists():
        data = json.loads(read(pkg))
        if "name" in data:
            return data["name"]
    return cwd.name


def add(repo: Path) -> None:
    """Create the site, or add only what missing() lists."""
    if blocked := problems(repo):
        raise RuntimeError("; ".join(blocked))
    cwd = Path.cwd()
    os.chdir(repo)
    try:
        if (SOURCE_DIR / "conf.py").exists():
            if not conf_complete(read(SOURCE_DIR / "conf.py")):
                append(SOURCE_DIR / "conf.py", "\n\n" + SECURITY_CONF)
                print(f"  append {SOURCE_DIR / 'conf.py'}")
            for d in unlinked(SOURCE_DIR):
                append(home(SOURCE_DIR), f"\n.. toctree::\n   :maxdepth: 2\n   :caption: {NEEDED_LINKS[d]}\n\n   {d}\n")
                print(f"  append {home(SOURCE_DIR)}  ({d})")
            write_if_missing(DOCS_DIR / "requirements.txt", REQUIREMENTS_TXT)
        else:
            create_site()
        for p in absent_pages(SOURCE_DIR):
            write_if_missing(SOURCE_DIR / p, NEEDED_PAGES[p])
        lines = no_ignores(Path("."))
        if lines:
            append(Path(".gitignore"), "\n# agent-project: local files of the docs site and of /sdd runs\n" + "\n".join(lines) + "\n")
            print(f"  append .gitignore  ({', '.join(lines)})")
        setup_venv(DOCS_DIR)
    finally:
        os.chdir(cwd)


def build(repo: Path) -> int:
    """Build the site without make. Prints what Sphinx prints and returns its exit code."""
    docs = (repo / DOCS_DIR).resolve()
    py = venv_python(docs)
    if not py.exists():
        print("docs/.venv is missing: run bootstrap_sphinx.py first", file=sys.stderr)
        return 1
    env = {**os.environ, "PYTHONUTF8": "1"}
    return subprocess.run([str(py), "-m", "sphinx", "-M", "html", str(docs / "source"), str(docs / "_build")], env=env).returncode


def create_site() -> None:
    project_name = detect_project_name()
    underline = "=" * len(project_name)
    project_name_slug = project_name.lower().replace(" ", "-").replace("_", "-")

    print(f"Bootstrapping Sphinx + sphinx-needs docs site for: {project_name}")
    print(f"Target directory: {DOCS_DIR.resolve()}\n")

    # docs/ root: Makefile, requirements.txt, venv (source lives in docs/source/)
    write_if_missing(DOCS_DIR / "requirements.txt", REQUIREMENTS_TXT)
    write_if_missing(DOCS_DIR / "Makefile", MAKEFILE)

    # docs/source/: all RST + conf.py
    write_if_missing(SOURCE_DIR / "conf.py", CONF_PY.format(project_name=project_name.replace("\\", "/").replace('"', "'")) + "\n\n" + SECURITY_CONF)
    write_if_missing(
        SOURCE_DIR / "index.rst",
        INDEX_RST.format(
            project_name=project_name,
            underline=underline,
            project_name_slug=project_name_slug,
        ),
    )
    write_if_missing(SOURCE_DIR / "about.rst", ABOUT_RST)
    write_if_missing(SOURCE_DIR / "_static" / ".gitkeep", "")
    write_if_missing(SOURCE_DIR / "_templates" / ".gitkeep", "")

    # Architecture section
    write_if_missing(SOURCE_DIR / "architecture" / "index.rst", ARCH_INDEX_RST)
    write_if_missing(SOURCE_DIR / "architecture" / "context.rst", CONTEXT_RST)
    write_if_missing(SOURCE_DIR / "architecture" / "containers.rst", CONTAINERS_RST)
    write_if_missing(SOURCE_DIR / "architecture" / "components" / ".gitkeep", "")
    write_if_missing(SOURCE_DIR / "architecture" / "diagrams" / "context.puml", CONTEXT_PUML)
    write_if_missing(SOURCE_DIR / "architecture" / "diagrams" / "containers.puml", CONTAINERS_PUML)

    # Specifications section (sphinx-needs)
    write_if_missing(SOURCE_DIR / "specs" / "index.rst", SPECS_INDEX_RST)
    write_if_missing(SOURCE_DIR / "specs" / "features" / "index.rst", FEATURES_INDEX_RST)
    write_if_missing(SOURCE_DIR / "specs" / "adrs" / "index.rst", ADRS_INDEX_RST)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="bootstrap_sphinx")
    p.add_argument("--repo", default=".")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true")
    g.add_argument("--build", action="store_true")
    a = p.parse_args([] if argv is None else argv)
    repo = Path(a.repo).resolve()
    if a.build:
        return build(repo)
    if a.check:
        if blocked := problems(repo):
            print("\n".join(f"fix  {b}" for b in blocked))
            return 4
        gaps = missing(repo)
        print("\n".join([f"add  {m}" for m in gaps] + [f"warn {n}" for n in notes(repo)]) or "ok   docs site is complete")
        return 3 if gaps else 0
    try:
        add(repo)
    except (RuntimeError, subprocess.CalledProcessError) as err:
        print(f"bootstrap_sphinx: {err}", file=sys.stderr)
        return 4
    here = Path(__file__).resolve()
    print(f"""
Done. Next steps:
  1. Run the docs skill to fill in the architecture pages.
  2. Render diagrams:  python {here.parent / 'generate_diagrams.py'}
  3. Build the docs:   python {here} --build
  4. Open:             {DOCS_DIR}/_build/html/index.html
""")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
