ADR-010: One launcher and one setup script for every system
===========================================================

.. adr:: One launcher and one setup script for every system
   :id: ADR-010
   :status: accepted
   :c4_scope: sdd_orchestrator docs_skill security_review conductor sdd_skills

   **Context**: The plugin calls ``python3`` directly, uses Linux folder names
   and assumes files that exist only in its own repo. Projects set up by older
   versions miss parts that later versions need.

   **Decision**: A small bash launcher finds Python, and hooks and skills use
   it. The bootstrap script gets a check that lists missing parts and an
   upgrade that adds only those. Missing settings go into a marked block at
   the end of ``conf.py``. Fingerprints are taken after line endings are
   normalised.

   **Rationale**: Git for Windows provides bash, and an Anthropic plugin
   uses the same launcher pattern (knowledge page
   ``claude-code-plugins-on-windows``). Adding a block leaves the project's
   own configuration untouched and is easy to remove.

   **Consequences**:

   - One code path to test on all systems.
   - Windows needs Git for Windows.
   - A change of line endings alone is not noticed by the gate.

   **Alternatives considered**:

   - Separate PowerShell scripts. Rejected: two versions that drift apart.
   - Rewriting ``conf.py``. Rejected: it could destroy project settings.
   - Forcing Linux line endings with ``.gitattributes``. Rejected: it changes
     every file rule of the project and needs a re-checkout.
