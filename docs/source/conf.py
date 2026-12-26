project = "agent-project"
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
    dict(directive="threat", title="Threat", prefix="THREAT-", color="#F2B8B5", style="node"),
    dict(directive="risk", title="Accepted Risk", prefix="RISK-", color="#F7D9A8", style="node"),
]

# Extra fields beyond the sphinx-needs defaults (sphinx-needs >= 2.0 dict format)
_str_field = {"schema": {"type": "string"}, "default": ""}
needs_fields = {
    "rationale":    {**_str_field, "description": "WHY this requirement or decision exists"},
    "acceptance":   {**_str_field, "description": "Testable criterion, copied verbatim into bd task [accept]"},
    "non_goal":     {**_str_field, "description": "What this requirement explicitly does NOT cover"},
    "c4_component": {**_str_field, "description": "C4 L3 component id that owns this requirement"},
    "c4_container": {**_str_field, "description": "C4 L2 container this component lives in"},
    "c4_scope":     {**_str_field, "description": "ADR: space-separated component/container ids, or 'system'"},
    "stride":       {**_str_field, "description": "Threat: STRIDE category (S, T, R, I, D, E)"},
    "mitigation":   {**_str_field, "description": "Threat: how it is mitigated, or why not"},
    "run":          {**_str_field, "description": "Risk: SDD run id in which the risk was accepted"},
    "decided_by":   {**_str_field, "description": "Threat/Risk: who decided (must be 'operator')"},
    "severity":     {**_str_field, "description": "Threat: severity (crit, high, med, low)"},
    "decisions":    {**_str_field, "description": "Threat: append-only operator decision entries"},
    "supersedes":   {**_str_field, "description": "Threat/Risk: id of the record this one replaces"},
}

needs_id_required = True
needs_id_regex = "^(FEAT|REQ|ADR|THREAT|RISK)-[A-Z0-9-]+"
needs_default_layout = "clean"


import logging


class _SecurityWarnings(logging.Handler):
    def __init__(self, srcdir):
        super().__init__(logging.WARNING)
        self.hits = []
        self.folder = str(srcdir).replace("\\", "/").rstrip("/").lower() + "/security/"

    def emit(self, record):
        loc = getattr(record, "location", None) or ""
        if isinstance(loc, tuple):  # (page, line), before Sphinx turns it into a path
            loc = loc[0] or ""
        elif not isinstance(loc, str):
            from sphinx.util.logging import get_node_location

            loc = get_node_location(loc) or ""
        loc = loc.replace("\\", "/")
        msg = record.getMessage()
        if loc.startswith("security/") or self.folder in f"{loc} {msg}".replace("\\", "/").lower():
            self.hits.append(f"{loc}: {msg}")


def setup(app):
    from sphinx.errors import ExtensionError

    h = _SecurityWarnings(app.srcdir)
    logging.getLogger("sphinx").addHandler(h)

    def fail(app, exc):
        if exc is None and h.hits:
            raise ExtensionError("warnings in docs/source/security/**:\n" + "\n".join(h.hits))

    app.connect("build-finished", fail)
