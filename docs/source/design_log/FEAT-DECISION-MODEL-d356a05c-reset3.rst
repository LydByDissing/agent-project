FEAT-DECISION-MODEL Design Session — run d356a05c, reset 3
==========================================================

:Date: 2026-12-20
:Feature: FEAT-DECISION-MODEL
:Run: d356a05c
:c4_elements: decision_scorer sdd_skills
:Requirements: REQ-DECISION-MODEL-005 REQ-DECISION-MODEL-008 REQ-DECISION-MODEL-010

Interview Transcript
--------------------

**Agent** (dry-run findings): kev-4b in Studio runs only on llama.cpp Vulkan
here: ErrorDeviceLost, reloads, 503s, 20 to 40 s per entry, but a clear
signal; on CPU it crashed the machine. laya-english and
laya-typed-decisions (XPU) are fast and stable but show no signal.
About 7 GB of VRAM was held by the nova-speech container (operator stopped
it).

**User**: "For this to work, we need a better way of running the model on the
XPU. Can't we maybe create a docker image with an appropriate inference
engine and model baked in - locally - that will run this in a more stable
manner." Then: "those are likely outdated..." (the local llama-cpp-sycl
image from 2025).

**Agent**: Plan: current llama.cpp SYCL container, kev-4b baked in, on
127.0.0.1:9931. Reset docs (reset 3, past the limit)? Engine source? Read
Studio's code?

**User**: "Yes, reset docs (Recommended)"; "Official image, pinned
(Recommended)"; Studio code: "1, but also look at the typesafe AI api, it
comes from them".

**Agent**: Studio starts a plain llama-server for decision GGUFs and posts
to its ``/v1/systemone``; llama.cpp's server README documents a
TypeSafe-compatible System One API and a ``decisions`` output modality.
Studio uses a 16,384-token context and ubatch; the container uses 4,096.

Assumptions logged instead of asked
-----------------------------------

- The model GGUF is copied from the operator's existing download; the build
  fetches only the pinned base image.
- The container gets ``LLAMA_API_KEY`` from the operator's
  ``WOW_DECIDER_TOKEN``, so decider.json and .env stay as they are apart
  from backend, port 9931 and device_label.
