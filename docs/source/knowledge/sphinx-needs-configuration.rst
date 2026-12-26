Sphinx-needs configuration
==========================

:Updated: 2026-12-26
:Covers: which release has needs_fields, how need types and ids are declared, what an undeclared type does to a build, how to fail on warnings, minimum versions

Summary
-------

The needs_fields setting exists from sphinx-needs 7.0.0. Older releases use
needs_extra_options, which is deprecated but still works. A record whose type is not
declared, or whose id does not match the pattern, is left out of the site with a
message, and the build still succeeds unless warnings are treated as errors. No setting
was found that fails a build for warnings in some documents only.

Gaps
----

- No removal date for needs_extra_options was found.
- The source was read from master branches, not from tagged releases.

Research log
------------

2026-12-26, run 956e3267
~~~~~~~~~~~~~~~~~~~~~~~~

:Asked by: interview
:Questions: When did needs_fields arrive? What does an undeclared type or a wrong id do to a build? How is a build made to fail on warnings? Which versions are needed?
:Commit: 20fd3d67

**From the project**

- The site template allows sphinx-needs 2.0 or newer but uses needs_fields.
  Source: ``skills/docs/scripts/bootstrap_sphinx.py``. Confidence: high.
- A build with the template and an undeclared threat record printed an error and still
  succeeded. Source: test build on 2026-12-26. Confidence: high.

**From the web**

- Release 7.0.0 added needs_fields and deprecated needs_extra_options. Source:
  https://github.com/useblocks/sphinx-needs/releases/tag/7.0.0 (published 2026-02-24,
  accessed 2026-12-26). Confidence: high.
- The older option needs_extra_options is still documented in 9.4.0, so it is deprecated
  and not removed. Source:
  https://sphinx-needs.readthedocs.io/en/stable/configuration.html (published 9.4.0,
  accessed 2026-12-26). Confidence: high.
- needs_types is a list of dictionaries with directive, title, prefix, color and style, or
  a dictionary keyed by directive name. Source:
  https://sphinx-needs.readthedocs.io/en/stable/configuration.html (published 9.4.0,
  accessed 2026-12-26). Confidence: medium.
- Without fail-on-warning, a Sphinx build that logs warnings still succeeds. Source:
  https://raw.githubusercontent.com/sphinx-doc/sphinx/master/sphinx/application.py
  (published master branch, accessed 2026-12-26). Confidence: high.
- Sphinx counts errors, such as an unknown directive, together with warnings. They should
  therefore not fail a build by default. This is inferred from the source. Source:
  https://raw.githubusercontent.com/sphinx-doc/sphinx/master/sphinx/util/logging.py
  (published master branch, accessed 2026-12-26). Confidence: medium.
- A need whose id does not match needs_id_regex is skipped with a warning, and the build
  goes on. Source:
  https://raw.githubusercontent.com/useblocks/sphinx-needs/master/packages/sphinx-needs/src/sphinx_needs/directives/need.py
  (published master branch, accessed 2026-12-26). Confidence: high.
- The option -W makes a build with any warning exit with status 1. Since Sphinx 8.1 it
  finishes the build first. Source:
  https://www.sphinx-doc.org/en/master/man/sphinx-build.html (published master docs,
  accessed 2026-12-26). Confidence: high.
- Release 9.4.0 needs Python 3.11 or newer and Sphinx from 7.4 up to, but not including,
  10. Source: https://pypi.org/pypi/sphinx-needs/json (published 2026-12-07, accessed
  2026-12-26). Confidence: medium.
- Namespaced need ids are announced as the default from 10.0, which may affect id
  patterns. Source: https://sphinx-needs.readthedocs.io/en/stable/changelog.html
  (published 9.3.0 section, accessed 2026-12-26). Confidence: low.

**Conflicts**

- The need directive page says the build stops on a wrong id, while the source logs a
  warning and goes on. The configuration page agrees with the source.
