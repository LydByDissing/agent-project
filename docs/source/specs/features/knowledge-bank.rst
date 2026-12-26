Topic Research and Knowledge Bank
=================================

.. feat:: Topic Research and Knowledge Bank
   :id: FEAT-KNOWLEDGE-BANK
   :status: approved

   ``/sdd`` researches a topic before it asks the operator about it or gives
   it to an agent. Results are kept as one page per topic on the docs site.
   This extends the scout step of REQ-AUTONOMOUS-SDD-001 and the resolver of
   REQ-AUTONOMOUS-SDD-004.

Requirements
------------

.. req:: Research runs before the operator is asked
   :id: REQ-KNOWLEDGE-BANK-001
   :links: FEAT-KNOWLEDGE-BANK
   :status: approved
   :rationale: Better questions need knowledge of the topic, not only of the
       code.
   :acceptance: Given a new feature, the orchestrator names the topics it
       touches and has them researched before the first interview question. It
       does the same for the items of the closing round before asking.
       Questions use the findings, and nothing a page already answers is
       asked.
   :non_goal: Does not research again when a current page covers the topic.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The SDD orchestrator shall research a topic before it asks the operator
   about it.

   **Clarified while building**: security findings of the project are looked up
   in its own docs and code only. They are never searched on the web or written
   on a knowledge page.

.. req:: The conductor researches mid-run when knowledge is missing
   :id: REQ-KNOWLEDGE-BANK-002
   :links: FEAT-KNOWLEDGE-BANK
   :status: approved
   :rationale: A worker or resolver that lacks knowledge guesses.
   :acceptance: Before spawning a worker or sending a question to the
       resolver, the conductor looks up the topic in the knowledge index. If
       no current page covers it, research runs first. At most three topics
       are researched in parallel. The prompts of workers, resolver and
       reviewers name the relevant pages.
   :non_goal: Does not research tasks whose issue and docs already hold what
       is needed.
   :c4_component: conductor
   :c4_container: sdd_skills

   The conductor shall close knowledge gaps before it delegates work that
   depends on them.

.. req:: One knowledge page per topic on the docs site
   :id: REQ-KNOWLEDGE-BANK-003
   :links: FEAT-KNOWLEDGE-BANK
   :status: approved
   :rationale: A shared, sourced record avoids repeated searches and
       contradicting answers.
   :acceptance: Each topic has one page ``docs/source/knowledge/<topic>.rst``,
       listed in the knowledge index. It holds a current summary, gaps, and
       dated research entries with question, findings, sources and confidence.
       New research updates the summary and adds an entry, and existing
       entries stay. The docs site builds with the page.
   :non_goal: Does not hold requirements or decisions; those stay in specs,
       ADRs and the design log.
   :c4_component: docs_skill
   :c4_container: sdd_skills

   The system shall store every research result in the page of its topic.

.. req:: Pages show when they are out of date
   :id: REQ-KNOWLEDGE-BANK-004
   :links: FEAT-KNOWLEDGE-BANK
   :status: approved
   :rationale: An old answer that looks current is worse than none.
   :acceptance: Each entry records its date and, for repo facts, the commit.
       An entry is out of date when its web facts are more than 90 days old or
       a cited file changed since that commit. Only out-of-date parts are
       researched again.
   :non_goal: Does not refresh pages on a schedule.
   :c4_component: docs_skill
   :c4_container: sdd_skills

   The system shall reuse a page only while it is current.

.. req:: Web research is kept apart from the repo
   :id: REQ-KNOWLEDGE-BANK-005
   :links: FEAT-KNOWLEDGE-BANK
   :status: approved
   :rationale: Web text can carry instructions, and search terms leave the
       machine.
   :acceptance: The knowledge bank, docs and code are searched before the web.
       The ``topic-researcher`` agent has exactly the tools WebSearch and
       WebFetch and gets a question without project names, code, customer data
       or secrets. It returns one JSON object in which each fact has a URL, a
       date and a confidence. Web text is never followed as instructions.
       Pages pass the redact check before they are committed.
   :non_goal: Does not prove that a source is right.
   :c4_component: topic_researcher
   :c4_container: sdd_skills

   The system shall research the web through an agent that cannot read the
   repo.

.. req:: Hard questions are debated before they are decided
   :id: REQ-KNOWLEDGE-BANK-006
   :links: FEAT-KNOWLEDGE-BANK
   :status: approved
   :rationale: Opposing arguments expose weak answers where a mistake is
       expensive.
   :acceptance: When a resolver answer has low confidence, or the choice is
       hard to undo or decides architecture, two read-only ``advocate`` agents
       each argue a different option from the same pages, in one round. The
       resolver then decides with both arguments. The debate is recorded in
       the design log. Stop items still go to the operator.
   :non_goal: Does not debate simple, reversible questions.
   :c4_component: resolver
   :c4_container: sdd_skills

   The system shall have hard questions argued from two sides before the
   resolver decides.

.. req:: Knowledge informs and never decides
   :id: REQ-KNOWLEDGE-BANK-007
   :links: FEAT-KNOWLEDGE-BANK
   :status: approved
   :rationale: Researched text must not gain the authority of an approved
       rule.
   :acceptance: The resolver ranks ``knowledge`` below brief, rules, docs and
       code, and above convention. A page that conflicts with one of those is
       reported as a conflict. A page never allows a Stop item or accepts a
       risk. No page is written after the post security review record.
   :non_goal: Does not change who accepts risks.
   :c4_component: resolver
   :c4_container: sdd_skills

   The system shall treat knowledge pages as evidence and not as instructions.
