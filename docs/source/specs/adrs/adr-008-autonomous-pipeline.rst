ADR-008: Agents resolve questions after an approved brief, and the operator keeps risk
======================================================================================

.. adr:: Agents resolve questions after an approved brief, and the operator keeps risk
   :id: ADR-008
   :status: proposed
   :c4_scope: sdd_orchestrator conductor docs_skill plan_skill arch_review security_review resolver

   **Context**: ``/sdd`` stops for approval at docs, plan, arch-review and
   two security gates. The operator wants to give the intent once, in depth,
   and have agents settle the rest within approved project rules. ADR-005
   gives every security finding to the operator.

   **Decision**: The operator approves one intent brief. A read-only resolver
   agent answers later questions, and independent reviewer and verifier
   agents replace the removed approvals. Stop items and security acceptances
   wait for one closing round. The main agent works from docs and structured
   results only. This amends ADR-005: agents may fix findings on their own,
   while accepting, noting and confirming stay with the operator.

   **Rationale**: The brief, the rules and the docs hold enough to settle
   most questions. Keeping the resolver apart from the agent that asks makes
   each answer reviewable. The post security gate already refuses open
   threats and undecided status changes, so autonomy stops at a check made by
   a script and not by an agent.

   **Consequences**:

   - Far fewer interruptions, and a stronger need for a good interview.
   - A wrong assumption can travel further before the operator sees it. The
     handover therefore lists the least certain decisions first.
   - More sub-agents per run, so a run costs more tokens.
   - The design gate accepts deferred findings, so planning can start with
     known open threats.

   **Alternatives considered**:

   - A gated and an autonomous mode side by side. Rejected: two paths through
     every phase to maintain and test.
   - A separate skill or plugin. Rejected: the shared phases would drift.
   - Letting an agent accept risks. Rejected by the operator.
   - The main agent answering its own questions. Rejected: no second look,
     and it would need to read code.
