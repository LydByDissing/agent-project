# [origin ref=llm-dsl-2p4rb,llm-dsl-l4ejk req=REQ-DECISION-MODEL-010,REQ-DECISION-MODEL-005 c4=sdd_skills/decision_scorer] [intent]Bake the pinned decision GGUF into the operator's SYCL llama.cpp image, checked by sha256, and run llama-server as a non-root user[/intent] [/origin]
#
# Build (see README.md; the build copies a 4.5 GB model, so the operator runs it):
#   docker build -t wow-decider:kev-4b-7c2ebed9 \
#     --build-context model=<dir holding Kev-4B-Q8_0.gguf> decider/
# (a named build context keeps the 4.5 GB file out of the plugin tree)

# Local-only image: cannot be pinned by registry digest. README "Verify the base"
# checks that `docker image inspect` id equals BASE_ID before building.
# BASE_ID below is only a LABEL recording the expected base: the build does NOT
# verify it. The check is the README's `docker image inspect` command.
FROM llama-cpp-sycl:decisions

# Pinned inputs. A mismatch fails the build; nothing is ever downloaded here.
ARG BASE_ID=sha256:defde4c5322365a92ba61b26be02c4fd28754467b0f86d0a767d881bfe0713ad
ARG MODEL_FILE=Kev-4B-Q8_0.gguf
ARG MODEL_SHA256=7c2ebed90560522c2801389db482ac1dc4c36d828f201f6074c1d60e433948da
LABEL org.wow.base-id="${BASE_ID}" org.wow.model-sha256="${MODEL_SHA256}"

COPY --from=model ${MODEL_FILE} /models/kev-4b.gguf
RUN echo "${MODEL_SHA256}  /models/kev-4b.gguf" | sha256sum -c - \
 && chmod 0444 /models/kev-4b.gguf

# Non-root. GPU access comes from supplementary groups (compose group_add:
# render and video gids of the host), not from this user's own groups.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin decider \
 && mkdir -p /tmp/sycl-cache && chown 10001:10001 /tmp/sycl-cache
# (seeds the named volume mounted at /tmp/sycl-cache by compose.yaml)
USER 10001
ENV HOME=/tmp \
    HF_HUB_OFFLINE=1 \
    SYCL_CACHE_DIR=/tmp/sycl-cache

EXPOSE 8080
ENTRYPOINT ["/app/llama-server"]
CMD ["-m", "/models/kev-4b.gguf", "--alias", "kev-4b-7c2ebed9", \
     "--host", "0.0.0.0", "--port", "8080", \
     "-ngl", "99", "--split-mode", "none", "--main-gpu", "0", "--parallel", "1", \
     "-c", "4096", "-b", "4096", "-ub", "4096", "--flash-attn", "on"]
