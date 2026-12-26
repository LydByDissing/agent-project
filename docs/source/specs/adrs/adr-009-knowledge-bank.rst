ADR-009: Research is kept as topic pages, and web access is split from repo access
==================================================================================

.. adr:: Research is kept as topic pages, and web access is split from repo access
   :id: ADR-009
   :status: accepted
   :c4_scope: sdd_orchestrator conductor docs_skill resolver topic_researcher advocate sdd_skills

   **Context**: Agents need topic knowledge to ask good questions and solve
   problems. The scout's report is thrown away, and nothing looks outside the
   repo. Web text is untrusted, and search terms leave the machine.

   **Decision**: Research results are stored as one page per topic in
   ``docs/source/knowledge/``. A scout searches the repo. A separate
   ``topic-researcher`` agent with only web tools fills the gaps and returns
   JSON, which the main agent writes to the page. Hard questions are argued by
   two ``advocate`` agents before the resolver decides.

   **Rationale**: An agent that cannot read the repo cannot leak it, whatever
   a web page tells it to do. Pages in the docs site are versioned, reviewed
   and readable by every agent without new infrastructure.

   **Consequences**:

   - Fewer repeated searches and better informed agents.
   - More tokens where a topic is new or a question is debated.
   - The main agent sees condensed web findings, so they are capped, sourced
     and treated as data.
   - Wrong web facts can spread through a page. Sources, dates and confidence
     make them traceable.

   **Alternatives considered**:

   - One researcher with repo and web access. Rejected: a hostile page could
     make it send repo content out.
   - One page per search. Rejected by the operator: agents would read several
     pages with conflicting answers.
   - A vector store. Rejected: a new dependency for a small set of pages.
