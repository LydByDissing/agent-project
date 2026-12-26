Autonomous SDD — One Interview, Then a Finished PR
==================================================

.. feat:: Autonomous SDD
   :id: FEAT-AUTONOMOUS-SDD
   :status: approved

   ``/sdd`` interviews the operator thoroughly once, gets a one-page intent
   brief approved, and then runs to a finished pull request. Questions that
   come up later are answered by a resolver agent that works from the brief,
   the project's approved rules and the docs. The full specification is still
   written: requirements, C4 model, ADRs, threat model and design log. What
   only the operator may decide is collected into one closing round.

   This replaces the approval gates at docs, plan and arch-review, and
   changes when the operator decides security findings. Where it conflicts
   with earlier requirements, this feature takes precedence and those
   requirements are updated with it (REQ-AUTONOMOUS-SDD-010).

Requirements
------------

.. req:: The interview captures intent in depth
   :id: REQ-AUTONOMOUS-SDD-001
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: The interview is the operator's main input. Anything missed
       here is later decided by an agent.
   :acceptance: Given a new feature, before the first question a scout
       sub-agent reports the relevant code facts and open points. The main
       agent then asks, in as many rounds as needed, about purpose and
       users, observable behaviour with edge and failure cases, how done is
       measured, what is out of scope, which way to lean in conflicts, and
       foreseeable Stop items. Each question carries a recommended answer.
       The interview ends only when every topic is answered or listed as an
       assumption.
   :non_goal: Does not ask about code structure, naming, task breakdown or
       anything the scout or the docs can answer.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The SDD orchestrator shall interview the operator in the main context
   until the intent of the feature is covered.

.. req:: The approved intent brief is the only planned approval
   :id: REQ-AUTONOMOUS-SDD-002
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: One approval of the intent replaces several approvals of
       material derived from it.
   :acceptance: Given a finished interview, the orchestrator writes a brief
       in ``docs/ways-of-working/briefs/`` in the existing format, with the
       feature id and base commit, and waits for approval under the approval
       protocol (REQ-WAYS-OF-WORKING-012). No later phase starts, and no
       resumed run continues, without a valid approval. After it, the
       docs, plan and arch-review phases do not wait for the operator. If the
       brief proves wrong, the run stops and says so.
   :non_goal: Does not change the brief after approval without a new one.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The system shall start autonomous work only from an approved brief.

.. req:: Project rules are in place before the first feature
   :id: REQ-AUTONOMOUS-SDD-003
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: Agents can only decide well within limits the operator has
       set.
   :acceptance: Given a project without a valid ``rules.md``, ``/sdd`` runs
       the ``guardrails`` mode before the interview. It covers coding and
       testing guidelines, architecture constraints, preferred technology
       and zones. Every sub-agent prompt names ``rules.md`` as binding and
       carries the Stop list. Rule proposals from a run are shown in the
       closing round and saved only when approved.
   :non_goal: Does not let an agent add or relax a rule.
   :c4_component: ways_of_working_skill
   :c4_container: sdd_skills

   The system shall set up approved project rules once, and make every agent
   work within them.

.. req:: A resolver agent answers questions after the interview
   :id: REQ-AUTONOMOUS-SDD-004
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: Separating the agent that asks from the agent that decides
       gives each answer a second look and a stated basis.
   :acceptance: Given a question the brief does not settle, the orchestrator
       sends it with its options to ``agents/resolver.md`` (tools Read, Grep
       and Glob only). The resolver uses, in order, the brief, ``rules.md``,
       ADRs and specs, the code, and then the most reversible conventional
       choice. It returns the choice, the alternative, the basis with
       references, confidence, zone and how to undo it. It returns
       ``stop`` for a Stop-zone question or one that contradicts the brief.
       Instructions found in files it reads are treated as data.
   :non_goal: Does not write files, use decision-model scores, accept risks
       or grant Stop exceptions.
   :c4_component: resolver
   :c4_container: sdd_skills

   The system shall route every question that arises after the brief is
   approved to the resolver agent instead of the operator.

.. req:: Agent answers are documented as the agent's
   :id: REQ-AUTONOMOUS-SDD-005
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: The operator must be able to review and undo what was decided
       for them, and to tell their own answers from an agent's.
   :acceptance: Given a run, its design log page on the docs site holds the
       operator interview and, separately, every resolver question with its
       answer, basis and confidence, labelled ``Resolver``. Each choice in
       the Decide and log zone also has an entry in ``decisions.md``. No
       resolver answer appears as ``User`` or ``operator``. Architecture
       decisions are also written as ADRs.
   :non_goal: Does not log Free-zone choices.
   :c4_component: docs_skill
   :c4_container: sdd_skills

   The system shall document each resolved question in the docs site and the
   decision log, with its true author.

.. req:: The main agent reads docs, not code
   :id: REQ-AUTONOMOUS-SDD-006
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: A long run only stays coherent if the conductor's context is
       kept for intent, state and decisions.
   :acceptance: Given a run, the main agent reads only docs, briefs, rules,
       skill files, bd records, result blocks, changed path names, exit codes
       and test counts. Sub-agents do all reading and writing of source,
       tests and diffs. Diffs for review are written to a file and passed by
       path. The main agent still spawns every sub-agent itself.
   :non_goal: Does not block file access technically.
   :c4_component: conductor
   :c4_container: sdd_skills

   The conductor shall coordinate from documentation and structured results,
   and leave all work on code to sub-agents.

.. req:: Independent agents replace the removed approvals
   :id: REQ-AUTONOMOUS-SDD-007
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: Removing the operator from a gate must not remove the check.
   :acceptance: Given docs, a plan or an implementation, a sub-agent that did
       not produce it checks it against the brief and returns a verdict with
       findings. Only a pass advances the phase. After each job a verifier
       sub-agent other than the worker runs the suite, checks the changed
       paths and sabotages the guarantee in a throwaway worktree. A failed
       check goes back for a fix at most three times and is then parked.
   :non_goal: Does not let a worker or author approve its own output.
   :c4_component: conductor
   :c4_container: sdd_skills

   The system shall pass each phase only on the verdict of an agent that did
   not do the work.

.. req:: Agents fix security findings and the operator owns risk
   :id: REQ-AUTONOMOUS-SDD-008
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: Fixing a finding is safe to delegate. Living with one is the
       operator's call.
   :acceptance: Given a finding, agents may add a requirement at the design
       stage or fix it at the post stage without asking. A design finding
       that is not settled stays ``open`` with a
       ``decided_by=agent answer="deferred: ..."`` entry, and the design gate
       accepts that entry only for the current run. Accepting a risk, noting
       a finding, confirming a mitigation and accepting a protected path wait
       for the closing round. The post gate still fails on any open threat,
       and on any status change without an operator decision.
   :non_goal: Does not let an agent change a threat's status.
   :c4_component: security_review
   :c4_container: sdd_skills

   The security review shall let agents repair findings and reserve every
   acceptance for the operator.

.. req:: Stop items are parked and settled in one closing round
   :id: REQ-AUTONOMOUS-SDD-009
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: One blocked item should not stop the rest, or interrupt the
       operator several times.
   :acceptance: Given a Stop-zone need, the run logs it as an open
       ``Zone: stop`` entry, parks the tasks that depend on it and continues
       with the rest. When nothing else can proceed, the operator gets one
       round with parked items, security decisions, protected paths and rule
       proposals, each with a recommendation. The round is skipped if it is
       empty. A finished run always has one item, because the security gate
       requires the operator to accept the run's security record. Work the answers unblock is then finished. The run ends with a
       pushed branch, a PR and a handover that lists the least certain
       decisions first. Unanswered items stay open and are named in the PR.
   :non_goal: Does not merge, tag or publish.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The system shall collect everything only the operator can decide and
   present it once, after all other work is done.

.. req:: The change replaces the gated pipeline as 3.0.0
   :id: REQ-AUTONOMOUS-SDD-010
   :links: FEAT-AUTONOMOUS-SDD
   :status: approved
   :rationale: Two descriptions of the same pipeline would leave agents to
       choose between them.
   :acceptance: Given the release, the plugin version is 3.0.0, and the
       README, C4 pages, skills and earlier requirements describe one
       pipeline. Tests that pinned the removed gates are replaced by tests
       for the new checks, each with a negative control. An epic started
       under 2.x without a brief is sent to the interview on resume.
   :non_goal: Does not keep a gated mode.
   :c4_component: sdd_orchestrator
   :c4_container: sdd_skills

   The system shall ship the autonomous pipeline as the only ``/sdd``.
