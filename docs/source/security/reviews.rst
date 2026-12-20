Security Reviews
================

One record per security review: run, stage, base, reviewed range (the head is
the right side) and a sha256 of the reviewed tree. A ``rebase`` stage row whose
outcome records an operator decision re-records the base. The ``Protected``
column of a post record lists changed protected paths as ``path=accepted``
(operator decision). A ``-`` means no value. ``scripts/security_gate.py``
requires a matching record before a phase can advance (REQ-SECURITY-REVIEW-008). Records before that script
exists were made by hand and carry no tree hash.

A ``rebase`` row re-records a run's base after a rebase. It counts only when
committed and when its Outcome cell starts with ``decided_by=operator``.
A post record counts only if its run + stage + review number did not exist
before the commit that added it.

Run 87708f1a base: ``a429fd8``, confirmed by the operator 2026-11-22 (HEAD when the epic was created; stacked on
FEAT-OPERATOR-EDU, so not the merge-base with main).

Run d356a05c base: ``51092e5``, confirmed by the operator 2026-12-19 (main HEAD; the run is stacked on the docs-build fix branch).

Run 4664df0d base: ``508b2ec``, confirmed by the operator 2026-12-19 (main HEAD when the epic was created).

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
   * - 87708f1a
     - design
     - 1
     - a429fd8
     - a429fd8..caef6ed
     - -
     - -
     - 12 (SD-01..12)
     - all added as requirements; reset 1
   * - 87708f1a
     - design
     - 2 (incremental)
     - a429fd8
     - caef6ed..d076b52
     - -
     - -
     - 10 (SD2-01..10)
     - all added as requirements; reset 2
   * - 87708f1a
     - design
     - 3 (incremental)
     - a429fd8
     - d076b52..9c75ae6
     - -
     - -
     - 7 (SD3-01..07)
     - 01, 02 added, 03, 05 folded in; reset 3; 04, 06, 07 noted
   * - 87708f1a
     - design
     - 4 (narrow)
     - a429fd8
     - 9c75ae6..24fc00a
     - -
     - -
     - 4 (SD4-01..04)
     - SD3-02 closed; all four noted per policy; planning may proceed
   * - 87708f1a
     - post
     - 1
     - a429fd8
     - 24fc00a..5de0b95
     - b9f925e6970ecdbba5cbbcad53e3396bf2f40740b5a26824a060b1207ff44501
     - -
     - 12 (SP-01..12, THREAT-SDD-SKILLS-022..033)
     - paused by operator before decisions; all findings open; mitigated evidence collected for 001-003, 005-010, 012-014 but not confirmed; not reviewed: sdd/plan/arch-review diffs, conf.py, plugin.json, tests, docs, learn
   * - 4664df0d
     - design
     - 1
     - 508b2ec
     - 508b2ec..b1f5bf5
     - a6ff59842f908e5cdd0dff4110626fb50f1430e29dfed49af55248c85f3c82e2
     - -
     - 11 (F-001..011, THREAT-SDD-SKILLS-034..044)
     - all 11 add requirement (operator); 042 also grants the plugin.json version bump; reset 1; not reviewed: none
   * - 4664df0d
     - design
     - 2
     - 508b2ec
     - b1f5bf5..b0ee54c
     - 8e5e329f0e3c2bc3363426baadfefe27b1406775edd68d4e71534bbb8efbc3be
     - -
     - 6 (F-001..006, THREAT-SDD-SKILLS-045..050)
     - all 6 add requirement (operator); 034..044 re-checked; reset 2; not reviewed: none
   * - 4664df0d
     - design
     - 3
     - 508b2ec
     - 42d06a7..167fb23
     - b2907baf6883e12e97e14687dbde4339c135124250d48acfc9400155a1d22dca
     - -
     - 5 (F-001..005, THREAT-SDD-SKILLS-051..055)
     - all 5 noted (operator), fixes to be implemented under REQ-005/010/012/014; 045..050 re-checked; planning may proceed; not reviewed: none
   * - 4664df0d
     - post
     - 1
     - 508b2ec
     - 167fb23..ee8234b
     - c402da3cc5d78919d3f563ea69c4deb567405b9fc8025c1642c812c85cd47caf
     - docs/source/security/\*\*=accepted .claude-plugin/plugin.json=accepted skills/conductor/SKILL.md=accepted skills/implement/SKILL.md=accepted skills/rules/RULES.md=accepted skills/sdd/SKILL.md=accepted skills/security-review/SKILL.md=accepted skills/ways-of-working/SKILL.md=accepted skills/ways-of-working/examples.md=accepted skills/ways-of-working/templates.md=accepted
     - 6 (SP-01..02 + 4 re-review, THREAT-SDD-SKILLS-056..058)
     - 034..049, 056 mitigated (operator confirmed, sabotage evidence); 050..055, 057, 058 noted (follow-ups llm-dsl-7v79, llm-dsl-hzex); fix rounds 3/3; not reviewed: tests/test_ways_of_working_skill.py (28 KB, budget)
   * - d356a05c
     - design
     - 1
     - 51092e5
     - 51092e5..b78f7be
     - d246284453ac3c91f33e8efbdf0a762183370ce5356f3a614f5442a756a1a38d
     - -
     - 9 (F-001..009, THREAT-SDD-SKILLS-059..066; F-009 invalid for this feature, fixed in PR #16)
     - all 8 add requirement (operator); score store per brief with deny proposals and hash chain; reset 1; not reviewed: none
   * - d356a05c
     - design
     - 2
     - 51092e5
     - b78f7be..b586563
     - aee317beb758c6ede1b21f6ba805d37962d0d385236be94e42723b58ccc1be73
     - -
     - 4 (F-001..004, THREAT-SDD-SKILLS-067..069; F-004 gate bypass on main, separate fix PR)
     - all 3 add requirement (operator); 059..066 re-checked; reset 2; not reviewed: none
   * - d356a05c
     - design
     - 3
     - 51092e5
     - b586563..167d65a
     - 225c831094033b908a2b59bb7d6b742e6ee854de251210848c1ad2345ded2a17
     - -
     - 2 (F-001..002, THREAT-SDD-SKILLS-070..071)
     - both noted (operator), fixes to be implemented under REQ-005/007; 067..069 re-checked; planning may proceed; not reviewed: none
   * - d356a05c
     - rebase
     - 1
     - 9736343
     - -
     - -
     - -
     - -
     - decided_by=operator at=2026-12-19T17:20:38Z answer="Re-record at 9736343 (Recommended)"; base moved to main with PR #16 so the base gate code reads escaped Protected cells
   * - d356a05c
     - design
     - 4
     - 9736343
     - 167d65a..5c690e0
     - 9fb2efe511d8e548b3d3a5e794116e12fad7f638ca718cdd58bf4f24d4aa05df
     - -
     - 6 (F-001..006, THREAT-SDD-SKILLS-072..077)
     - all 6 noted (operator), fixes to be implemented in the container and scorer; reset 3 docs (ADR-007, REQ-010) reviewed; planning may proceed; not reviewed: none
   * - d356a05c
     - post
     - 1
     - 9736343
     - 5c690e0..3a381d3
     - bf6d1f98556ff8bef5b62ffbe05b8aebf78a7fb7ccdd2f95a6b08a385f3f3439
     - docs/source/security/\*\*=accepted .claude-plugin/plugin.json=accepted decider/Dockerfile=accepted decider/README.md=accepted decider/compose.yaml=accepted docs/ways-of-working/rules.md=accepted hooks/hooks.json=accepted skills/rules/RULES.md=accepted skills/ways-of-working/SKILL.md=accepted skills/ways-of-working/templates.md=accepted
     - 11 (SP-01..06 + 5 re-review, THREAT-SDD-SKILLS-078..085)
     - 059, 060, 062..067, 069, 078, 079, 082 mitigated (operator confirmed, sabotage evidence); 061, 068, 070..077, 080, 081, 083..085 noted (follow-ups llm-dsl-mwf29, llm-dsl-oktt1, llm-dsl-qy314); fix rounds 3/3; not reviewed: test diffs (~122 KB, budget)
   * - d356a05c
     - post
     - 2
     - 9736343
     - 3a381d3..9107ebc
     - aedc2c102242c13d55a215c4a61d04528176e052ca3d2194d87203cb304a374e
     - docs/source/security/\*\*=accepted .claude-plugin/plugin.json=accepted decider/Dockerfile=accepted decider/README.md=accepted decider/compose.yaml=accepted decider/proxy.conf=accepted docs/ways-of-working/rules.md=accepted hooks/hooks.json=accepted scripts/security_gate_lib.py=accepted skills/rules/RULES.md=accepted skills/ways-of-working/SKILL.md=accepted skills/ways-of-working/templates.md=accepted tests/test_security_gate_reviews_escape.py=accepted
     - 1 (SP2-01, THREAT-SDD-SKILLS-086)
     - delta review after post 1: Docker-network egress (internal network + pinned hardened nginx proxy), honest egress and DNS checks, kernel cache volume, #17 gate fix merged from main; 086 mitigated (operator, Engine 29.1.3 verified); protected paths accepted; not reviewed: none
