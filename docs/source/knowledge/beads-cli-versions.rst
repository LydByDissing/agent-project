Beads command line versions
===========================

:Updated: 2026-12-26
:Covers: which bd release has which flag and storage, how to set up a repo, how to read ids in scripts

Summary
-------

The flag no-inherit-labels exists from 0.57.0 and only matters for issues created
under a parent. New projects use Dolt from 0.50.0, and SQLite was removed in
0.51.0. The plain list output is made for people, so scripts should read ids from
the JSON output. Setting up a repo also adds git hooks and an AGENTS.md unless
they are turned off.

Gaps
----

- Which release introduced each init flag was not checked. Test for a flag before using
  it.
- The full list of ignore rules that init writes was not found.

Research log
------------

2026-12-26, run 956e3267
~~~~~~~~~~~~~~~~~~~~~~~~

:Asked by: interview
:Questions: Which release has which flag? What does init change? Which storage is used? How are ids read in scripts?
:Commit: d5a75470

**From the project**

- Version 0.49.6 has no no-inherit-labels flag, and its list output starts with a status
  symbol instead of the id. Source: test in a scratch folder on 2026-12-26. Confidence:
  high.
- The sdd skill takes the first column of the list output as the epic id. Source:
  ``skills/sdd/SKILL.md:274``. Confidence: high.

**From the web**

- Label inheritance and the flag to turn it off were added in the same change, released in
  0.57.0. Source:
  https://github.com/steveyegge/beads/commit/9a2eea8
  (published 2026-03-01, accessed 2026-12-26). Confidence: high.
- Dolt became the default for new projects in 0.50.0, and 0.51.0 removed SQLite. Source:
  https://raw.githubusercontent.com/gastownhall/beads/main/CHANGELOG.md (published
  February 2026, accessed 2026-12-26). Confidence: high.
- Init installs git hooks and writes AGENTS.md. The flags skip-hooks and skip-agents turn
  that off. Source: https://beads.gascity.com/reference/git-integration (published current
  docs, accessed 2026-12-26). Confidence: high.
- With JSON output, create returns one object and list returns an array. An envelope that
  moves them under data becomes the default in 2.0. Source:
  https://beads.gascity.com/reference/json-schema.md (published current docs, accessed
  2026-12-26). Confidence: high.
- The silent flag of create prints only the new id. Source:
  https://beads.gascity.com/cli-reference/create.md (published current docs, accessed
  2026-12-26). Confidence: high.
- Native Windows is supported. Source:
  https://beads.gascity.com/getting-started/installation.md (published current docs,
  accessed 2026-12-26). Confidence: high.

**Conflicts**

- The changelog names Dolt as the default under both 0.49.3 and 0.50.0. The later entry is
  about new projects and is used here.
