<!-- [origin ref=llm-dsl-2p4rb,llm-dsl-l4ejk req=REQ-DECISION-MODEL-010,REQ-DECISION-MODEL-005 c4=sdd_skills/decision_scorer] [intent]Operator runbook: build, verify, start, check and stop the local SYCL decision container; nothing in the plugin starts it[/intent] [/origin] -->
# decider: local llama.cpp SYCL decision container

Serves the decision model (`Kev-4B-Q8_0.gguf`) on the Intel Arc Pro B50 through
llama.cpp's SYCL backend (ADR-007, REQ-DECISION-MODEL-010). Loopback only,
offline, non-root. **You** build and start it; no plugin code does.

## Pins

| What | Value |
|---|---|
| Base image | `llama-cpp-sycl:decisions`, id `sha256:defde4c5322365a92ba61b26be02c4fd28754467b0f86d0a767d881bfe0713ad` |
| Base built from | llama.cpp commit `80d05b1e6` |
| GGUF | `Kev-4B-Q8_0.gguf`, sha256 `7c2ebed90560522c2801389db482ac1dc4c36d828f201f6074c1d60e433948da` |
| Served model id | `kev-4b-7c2ebed9` (`--alias`; the scorer reads it from `GET /v1/models`) |

## 1. Build the base (Intel's recipe, once)

```bash
docker build -t llama-cpp-sycl:decisions --build-arg="GGML_SYCL_F16=ON" \
  --target server -f llama.cpp/.devops/intel.Dockerfile llama.cpp
```

Verify the base (a local-only image cannot be pinned by registry digest, so
check the id yourself before every build; stop if it differs):

```bash
test "$(docker image inspect llama-cpp-sycl:decisions --format '{{.Id}}')" = \
  sha256:defde4c5322365a92ba61b26be02c4fd28754467b0f86d0a767d881bfe0713ad && echo base ok
```

## 2. Build the decider image

The build copies the 4.5 GB GGUF in and fails if its sha256 differs. It never
downloads anything. Point a *named build context* at the directory that holds
your existing download (the Hugging Face cache blob is named by its hash, so
use a file named `Kev-4B-Q8_0.gguf`; a symlink does not work, copy or hard-link):

```bash
mkdir -p ~/decider-model && cp /path/to/Kev-4B-Q8_0.gguf ~/decider-model/
docker build -t wow-decider:kev-4b-7c2ebed9 \
  --build-context model=$HOME/decider-model decider/
```

## 3. Token

The scorer reads `WOW_DECIDER_TOKEN` and `WOW_DECIDER_PORT` (9931 with the
default compose file) only from its own environment or from the project-root
`.env`. Put **both** in the operator's environment, or **both** in the
project-root `.env` (git-ignored). `decider/.env` is never read by the scorer.
The token must be ASCII.

The container gets the token as `LLAMA_API_KEY`: run compose with
`--env-file <project .env>` (step 4); only that one value is interpolated, the
rest of the file is not passed to the container. After adding or changing the
token, recreate the container (step 4).

## 4. Start

Find the devices and groups first:

```bash
for c in /sys/class/drm/card*; do echo $c $(cat $c/device/vendor 2>/dev/null); done  # 0x8086 = Intel
stat -c '%n gid=%g' /dev/dri/renderD128 /dev/dri/card1
```

If the card or render node differs, edit `devices:` in `compose.yaml`. The
container runs as uid 10001 and gets the GPU through `group_add`; defaults are
render=991, video=44 (this host). Override with `DECIDER_RENDER_GID` and
`DECIDER_VIDEO_GID` if `stat` shows other gids.

```bash
export WOW_DECIDER_ENV=/path/to/.env      # holds WOW_DECIDER_TOKEN and WOW_DECIDER_PORT
docker compose --env-file "$WOW_DECIDER_ENV" -f decider/compose.yaml up -d
```

First start takes about 165 s, a warm start about 16 s.

## 5. Check

```bash
docker logs wow-decider 2>&1 | grep -iE 'sycl|level_zero|Arc' | head   # device found
curl -s http://127.0.0.1:9931/health
curl -s -H "Authorization: Bearer $WOW_DECIDER_TOKEN" http://127.0.0.1:9931/v1/models
# the model must list a "decisions" output modality
docker exec wow-decider /app/llama-server --list-devices                # SYCL0 = the B50
```

(`sycl-ls` is in the oneAPI image of Intel's guide; the runtime image only has
`llama-server --list-devices`.)

## 6. Stop

```bash
docker compose -f decider/compose.yaml down      # clean stop in under 1 s
```

`init: true` is required: without it the first attempt hung the driver on stop.

## 7. Block outbound traffic (THREAT-074)

**Until you apply the rule below, the container has outbound network access.**
The plugin cannot block it: compose cannot block egress while publishing a port
(an `internal: true` network drops the published port too), and a host
firewall change is the operator's. The model is baked in and `HF_HUB_OFFLINE=1`
is set, so the server asks for nothing, but nothing enforces that. Add this once
as root:

```bash
sudo iptables  -I DOCKER-USER -i br-decider ! -o br-decider -m conntrack --ctstate NEW -j DROP
sudo ip6tables -I DOCKER-USER -i br-decider ! -o br-decider -m conntrack --ctstate NEW -j DROP
```

Verify. This command must print `blocked`; `EGRESS-OPEN` means the rule is not
working (step 5 must still work):

```bash
docker exec wow-decider bash -c '
  timeout 5 bash -c "exec 3<>/dev/tcp/127.0.0.1/8080" || { echo "CHECK BROKEN (loopback control failed)"; exit 2; }
  timeout 5 bash -c "exec 3<>/dev/tcp/1.1.1.1/443" && echo EGRESS-OPEN || echo blocked'
```

Use `bash`, not `sh`: in this image `sh` is `dash`, which has no `/dev/tcp`, so an
`sh` check prints `blocked` even when traffic flows. The loopback control makes a
broken check fail loudly instead of looking safe.

Persist the rules, or they are gone after a reboot: install `iptables-persistent`
(or `netfilter-persistent`) and run `sudo netfilter-persistent save`, then repeat
the verification after the next reboot.

`br-decider` and `172.29.99.0/24` are fixed in `compose.yaml` for this rule.

Alternative: this llama-server can listen on a unix socket (`--host` accepts a
path ending in `.sock`), which would allow `network_mode: none`. The scorer
speaks TCP to `127.0.0.1:9931`, so that needs a host `socat` bridge; not used.

## 8. Scorer configuration

`docs/ways-of-working/decider.json`:

```json
{"backend": "llama", "host": "127.0.0.1", "port": 9931}
```

The scorer sends `Authorization: Bearer $WOW_DECIDER_TOKEN`, uses `POST
/v1/systemone` and `GET /health`, and records the device label `B50-SYCL0`.

## Run command this packages

Verified 2026-12-20 (median 4.0 s per entry, 20/20 calls):
`--init`, devices `renderD128` + `card1`, `ONEAPI_DEVICE_SELECTOR=level_zero:0`,
`ZES_ENABLE_SYSMAN=1`, `-ngl 99 --split-mode none --main-gpu 0 --parallel 1
-c 4096 -b 4096 -ub 4096 --flash-attn on`. The packaged version adds non-root,
`cap_drop ALL`, `no-new-privileges`, read-only root and the sha256-pinned alias;
these were **not** run on the GPU yet. If the first start fails on device access,
try `user: "0"` first to separate permission problems from the hardening.
