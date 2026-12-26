Safe web research for agents
============================

:Updated: 2026-12-26
:Covers: limiting prompt injection from web pages, separating web access from private data, building Sphinx pages that contain untrusted text

Summary
-------

No known method fully prevents prompt injection from web pages. The sources agree
on limiting what an agent can do after it has read untrusted text, with limits
enforced outside the model. The dangerous combination is private data, untrusted
content and a way to send data out, so the agent that reads the web should not
also hold the repo.

Text from the web is also a risk to the docs build. Docutils directives can insert
raw HTML or read local files, and Sphinx turns file insertion on by default. Web
facts should therefore reach a page only as plain sentences, checked before commit.

Gaps
----

- Whether raw content and file insertion can be switched off in a Sphinx build was
  not confirmed.
- No official Sphinx guidance on building pages from untrusted text was found.
- The main agent reads the researcher's condensed answer and has repo access, so
  the separation lowers the risk but does not remove it.

Research log
------------

2026-12-26, run ef900b92
~~~~~~~~~~~~~~~~~~~~~~~~

:Asked by: main agent, while building FEAT-KNOWLEDGE-BANK
:Questions: How is indirect prompt injection limited? Why separate private data, untrusted content and outbound access? Which reStructuredText features are unsafe with untrusted text?
:Commit: 7972ffee

**From the project**

- The security analyst already treats the text it is given as data and has no web
  tools. Source: ``agents/security-analyst.md:4``. Confidence: high.

**From the web**

- OWASP knows of no fool-proof prevention. It advises least privilege, human approval for
  high-risk actions, marking external content and output checks in deterministic code.
  Source: https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (published 2025 edition,
  accessed 2026-12-26). Confidence: high.
- Labels on untrusted content do not enforce a boundary by themselves, and classifiers can
  be injected too. Source:
  https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html
  (published date unknown, accessed 2026-12-26). Confidence: high.
- Once an agent has read untrusted input, that input must not be able to trigger
  consequential actions. The paper describes six design patterns, each with limits.
  Source: https://arxiv.org/html/2506.08837v3 (published 2025-06-27, accessed 2026-12-26).
  Confidence: high.
- Private data, untrusted content and external communication together let an attacker's
  page make an agent send data out. The author advises never combining all three. Source:
  https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ (published 2025-06-16,
  accessed 2026-12-26). Confidence: high.
- Meta's Rule of Two allows at most two of these in one session: untrusted input, private
  data, and changing state or communicating. All three need human approval or other
  reliable validation. Source: https://ai.meta.com/blog/practical-ai-agent-security/
  (published 2025-10-31, accessed 2026-12-26). Confidence: high.
- Chrome's guidance for agents includes capping the size of tool responses and confirming
  actions that change state. Source: https://developer.chrome.com/docs/agents/security
  (published 2026-06-09, accessed 2026-12-26). Confidence: medium.
- The Docutils include, raw and csv-table directives can pull in local files or remote
  content, and raw content can inject script. Source:
  https://docutils.sourceforge.io/docs/howto/security.html (published 2026-12-22, accessed
  2026-12-26). Confidence: high.
- Docutils advises version 0.23.2 or newer, because earlier releases had bypasses of the
  raw and file insertion restrictions. Source:
  https://docutils.sourceforge.io/docs/howto/security.html (published 2026-12-22, accessed
  2026-12-26). Confidence: medium.
- Sphinx turns file insertion on in its default settings, so a Docutils config file may
  not be able to turn it off. Source:
  https://github.com/sphinx-doc/sphinx/blob/master/sphinx/environment/__init__.py
  (published master branch, accessed 2026-12-26). Confidence: medium.
- A Sphinx build runs code: autodoc imports the modules it documents. Source:
  https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html (published date
  unknown, accessed 2026-12-26). Confidence: high.

**Conflicts**

- The trifecta article says never to combine all three capabilities, while Meta allows it
  with human approval or other reliable validation.
