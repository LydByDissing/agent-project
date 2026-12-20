ADR-007: Serve the Decision Model from a Local llama.cpp SYCL Container
=======================================================================

.. adr:: Serve the decision model from a local llama.cpp SYCL container
   :id: ADR-007
   :status: accepted
   :c4_scope: decision_scorer

   **Context**: ADR-006 chose Unsloth Studio's SystemOne API. On the
   operator's Intel Arc Pro B50, Studio runs GGUF decision models (``kev``)
   only through llama.cpp on Vulkan or the CPU. Measured in the dry run:
   Vulkan lost the device (``vk::Queue::submit: ErrorDeviceLost``),
   reloaded the model and answered 503, at 20 to 40 s per entry; loading on
   the CPU crashed the machine. Studio's native XPU path serves only
   non-GGUF models, whose scores showed no signal. Studio's own code shows
   that llama.cpp's ``llama-server`` serves ``POST /v1/systemone`` for
   decision GGUFs and advertises a ``decisions`` output modality, and that
   Studio starts it with a 16,384-token context and ubatch.

   **Decision**: Run current llama.cpp with the SYCL backend in a local
   container (``ghcr.io/ggml-org/llama.cpp:server-intel``, pinned by digest)
   with the decision GGUF baked in, published only on ``127.0.0.1:9931``,
   with a 4,096-token context, batch and ubatch. The scorer talks to it with
   the ``llama`` backend profile; Studio remains the ``studio`` profile.

   **Rationale**: SYCL is Intel's native GPU path and avoids Vulkan. The
   decision API is built into llama.cpp, so the scorer needs no adapter. A
   small context and ubatch fit our payloads (at most about 2,100 tokens)
   and need far less GPU memory. A pinned image with the model baked in is
   reproducible and needs no network at run time.

   **Consequences**: The operator builds and starts one more container.
   Swapping the model means rebuilding the image. The original brief said
   not to build another way to start models; the operator changed this.

   **Alternatives considered**:

   - Studio on Vulkan — rejected: device losses, 20 to 40 s per entry.
   - Studio on CPU — rejected: crashed the machine.
   - Studio's XPU models (Laya) — rejected: no signal on the fixture.
   - Building llama.cpp from source — kept as the fallback: if the pinned
     official image does not list the model with a ``decisions`` output in
     ``GET /v1/models``, build the SYCL server from the operator's local
     llama.cpp source (which contains ``tools/server/server-decision.cpp``)
     with its ``.devops/intel.Dockerfile``.

   **Protocol**: ``/v1/systemone`` follows TypeSafe's System One API
   (``choice``, ``noul``, ``score`` questions with probabilities), which
   llama.cpp's server README documents as "TypeSafe-compatible".
