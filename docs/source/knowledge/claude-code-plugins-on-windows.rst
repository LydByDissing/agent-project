Claude Code plugins on Windows
==============================

:Updated: 2026-12-26
:Covers: which shell runs hooks, how to start Python, where skill headers must be, which variables are filled in

Summary
-------

Hooks run in Git Bash on Windows, or in PowerShell when Git Bash is missing. There
is no official advice on the name of the Python command, and an Anthropic plugin
solves it with a small bash launcher that tries several names. Claude Code reads
the header of a skill only when it starts on line 1. Plugin and project paths are
filled in inside skill text, but are not set as variables in the commands an agent
runs.

Gaps
----

- How MCP server commands are looked up on Windows is not documented in the pages read.
- Whether current versions still need a wrapper for npx servers is not confirmed.

Research log
------------

2026-12-26, run 956e3267
~~~~~~~~~~~~~~~~~~~~~~~~

:Asked by: interview
:Questions: Which shell runs hooks? How is Python started on every system? Where must a skill header be? Which variables are available?
:Commit: d5a75470

**From the project**

- The skills sdd, docs and conductor had a comment above the header. Source:
  ``skills/sdd/SKILL.md:1``. Confidence: high.
- Hooks call python3 directly, and this Windows machine has only py. Source:
  ``hooks/hooks.json``. Confidence: high.

**From the web**

- A hook without args runs in a shell: sh on macOS and Linux, Git Bash on Windows,
  PowerShell if Git Bash is not installed. Source: https://code.claude.com/docs/en/hooks
  (published date unknown, accessed 2026-12-26). Confidence: high.
- A hook with args is started without a shell. On Windows the command must then be a real
  executable, not a cmd or bat file. Source: https://code.claude.com/docs/en/hooks
  (published date unknown, accessed 2026-12-26). Confidence: high.
- Anthropic's security-guidance plugin starts its Python hooks through a bash launcher.
  Source:
  https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/plugins/security-guidance/hooks/hooks.json
  (published main branch, accessed 2026-12-26). Confidence: high.
- That launcher tries versioned names, python3, python and py, checks the version, avoids
  the Microsoft Store aliases and turns on UTF-8. Source:
  https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/plugins/security-guidance/hooks/sg-python.sh
  (published main branch, accessed 2026-12-26). Confidence: medium.
- A skill header is read only when its opening line is the first line of the file. Source:
  https://code.claude.com/docs/en/skills (published date unknown, accessed 2026-12-26).
  Confidence: medium.
- Without a description, the first line of the content is used, and a plugin skill takes
  its name from its folder. Source: https://code.claude.com/docs/en/skills (published date
  unknown, accessed 2026-12-26). Confidence: medium.
- The plugin root and project folder are filled in inside skill text, but are not in the
  environment of commands Claude runs. Source:
  https://code.claude.com/docs/en/plugins/manifest-reference (published date unknown,
  accessed 2026-12-26). Confidence: medium.
- Hook commands and MCP servers get both the filled-in paths and the environment
  variables. Source: https://code.claude.com/docs/en/plugins/manifest-reference (published
  date unknown, accessed 2026-12-26). Confidence: high.
- No setting per operating system is documented for MCP servers in a plugin. Source:
  https://code.claude.com/docs/en/plugins/manifest-reference (published date unknown,
  accessed 2026-12-26). Confidence: medium.

**Conflicts**

- None.
