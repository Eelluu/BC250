# BC-250 Assistant

A local AI assistant that runs on an **AMD BC-250** (16 GB unified memory, Vulkan/RADV):
chat, tools, long-term memory, scheduled jobs, image/video generation, audio transcription,
PDF/OCR, and a Discord **or Signal** front-end — all on the box, no cloud.

> **Based on [akandr](https://github.com/akandr)'s BC-250 work.** This repository started from
> that project and is now maintained as its own assistant: the inherited hardware notes,
> Ollama experiments and benchmark catalogue are gone from the docs on purpose. What follows
> describes **this** assistant only.

> Languages: **English** · [Español](Readme.es.md) · [Deutsch](Readme.de.md) · [Français](Readme.fr.md)

---

## 1. What it is

The BC-250 is a mining board built around AMD's Cyan Skillfish APU (Zen 2 + GFX1013,
RDNA2-class, 16 GB GDDR6 shared between CPU and GPU). This software turns it into a
self-hosted assistant with one OpenAI-compatible endpoint at `:8080` and a chat front-end.

It does **not** use Ollama. The only inference path is:

```
chat / jobs ──> llama-swap (:8080) ──> llama.cpp (Vulkan)
                                   └─> PreonStar (optional, BCQ)
```

Everything else (prompts, tools, memory, scheduling) lives in `queue-runner.py`.

## 2. Features

- **Chat with tools.** The model can run a bounded set of `EXEC:` commands (files, search,
  memory, media), propose file edits and scripts, and ask for approval.
- **Long-term memory.** Preferences, lessons and corrections persist between sessions;
  the bot summarizes them to save context.
- **Scheduled jobs.** `jobs.json` runs scrapers, digests, monitors and analysis on cron
  schedules, with per-job timeouts, `only_if` gating and `dedupe` so a noisy job does not
  repeat itself.
- **Media.** Images (stable-diffusion.cpp: Z-Image Turbo, Qwen-Image, HiDream, FLUX),
  video (WAN), upscaling, audio (whisper.cpp) and PDF text/OCR.
- **Research.** A deep-research agent over a local **SearXNG** instance.
- **Two front-ends.** Discord (slash commands, buttons, threads, streaming) and **Signal**
  (plain text, same jobs and reports), or both at once.
- **Four languages.** English, Spanish, German and French, selected at install time.
- **Three modes.** assistant, smart and sleep, with automatic VRAM/RAM cleanup.

## 3. Requirements

- AMD BC-250, 16 GB UMA, working Vulkan (RADV). ROCm is not used: it measured ~2× slower here.
- Alpine Linux (OpenRC), or Arch/CachyOS/Fedora (systemd).
- ~50 GB free disk for models.
- TTM tuned to `pages_limit=4194304` (the installer does it; without it large models do not fit).

## 4. Install

```bash
git clone <this-repo> bc250-config
cd bc250-config
sudo ./install.sh install      # packages, llama.cpp, llama-swap, services
sudo ./install.sh configure    # language, chat transport, token, models, .env
```

The engine menu also offers **[4] PreonStar only**: it skips llama.cpp entirely and lets
llama-swap proxy `p36-server` (still the same `:8080` API). Useful if the BCQ model is the only
engine you want; llama.cpp can be added later with `install.sh switch-llama`.

`install` only **builds** the PreonStar engine. The ~23 GB BCQ model is downloaded later by
`configure` (after the Hugging Face token) and added to llama-swap by `configure-models`, where
you choose the context size per entry.

`install.sh` is **English only** and asks two product questions:

```
Bot language:     [1] English [2] Deutsch [3] Español [4] Français
Chat transport:  [1] Discord [2] Signal [3] Both
```

Useful commands:

```bash
sudo ./install.sh configure-models   # only the llama-swap model menu
sudo ./install.sh preonstar          # optional PreonStar engine + Qwen4 BCQ
sudo ./install.sh sync               # update bot scripts + locales, restart queue-runner
sudo ./install.sh update             # pull + rebuild llama.cpp/llama-swap
```

## 5. Models

GGUF files go in `/opt/llama-models`; the menu writes one entry per model in
`/opt/llama-swap/config.yaml` with `--port ${PORT}`. Switch models by name at the API, or set
`LLM_MODEL` in `.env` and restart `queue-runner`. llama-swap unloads the current model before
starting the next, so two models never compete for the 15.2 GiB.

Measured on one BC-250 (40 CU, Vulkan):

| Model | Decode | Prefill | Weights |
|---|---:|---:|---:|
| Qwen3.8 27B dense (IQ3) | 17.2 t/s | 112 t/s | 9.7 GiB |
| Gemma 4 12B (Q4) | 34.7 t/s | 320 t/s | 6.9 GiB |
| Qwen3.6 35B-A3B MoE (Q2_K) | 75.8 t/s | 567 t/s | 12.3 GiB |
| PreonStar Qwen4 35B-A3B BCQ | 93–103 t/s (135–143 with MTP) | ~1,222 t/s | 12.2 GiB |

### PreonStar (optional, separate engine)

PreonStar is **not** a llama.cpp fork and does not read arbitrary GGUFs. It runs
Qwen4-35B-A3B in the **BCQ directory format** (one file per expert plus a 10.13 GiB mmap'd
n-gram table). It is registered as one more llama-swap model, so the assistant uses it like
any other.

```bash
sudo ./install.sh preonstar           # engine + abliterated (uncensored) model
sudo ./install.sh preonstar --base    # engine + base model
preonstar-ctl status                  # engine/model/service/memory
preonstar-ctl solo                    # benchmark: stops llama-swap, p36 on :8080
preonstar-ctl swap                    # back to llama-swap
```

Default entry: `--ctx 153600` (150K), `-ctk q4_0 -ctv q4_0`, MTP 5. That is the practical
ceiling with MTP (~150–160K); without MTP the model reaches ~192K. Alpha software.

**Different context per mode.** llama-swap cannot change `--ctx` on a running process, so add
the same model twice under different aliases and give them different roles:

```text
[p1] alias qwen4-bcq-64k   ctx 65536   role p   (assistant, MTP on)
[p1] alias qwen4-bcq-130k  ctx 130000  role s   (smart,     MTP on)
```

Both entries point at the same BCQ directory (no duplicate weights on disk). Assistant loads
the 64K entry; smart preloads the 130K one. Switching costs a model reload, not a copy. The
same trick works for llama.cpp with two `-c` values on the same GGUF.

## 6. RAM budget

Memory is shared by CPU and GPU. **Measured on the BC-250 (2026-12-12)** with no model
loaded, Discord only, SearXNG settled and one SSH session connected:

| Component | RAM |
|---|---:|
| Alpine base + kernel + `sshd`/network/OpenRC | ~270–290 MB (derived) |
| `queue-runner` (Python + discord.py) | **~62 MB** |
| `llama-swap` proxy (Go) | **~68 MB** |
| SearXNG container + podman/conmon | **~153 MB** |
| **Total idle with SearXNG** (`free -m` used) | **~570 MB** |
| **Total idle without SearXNG** (smart mode) | **~451 MB** |
| GPU GTT in idle | **12 MB** |
| `signal-cli` (not installed here) | +80–150 MB native · +250–400 MB JVM (estimate) |

`free -m` shows ~14.3 GB available in both cases; `used` excludes page cache (that is the
`buff/cache` column, reclaimable). Subtract ~10–15 MB when no SSH session is connected.

The model is the real consumer: 6.9–12.3 GiB of weights plus KV cache. At 150K with `q4_0`
KV that is roughly 0.75 GiB more. PreonStar's 10.13 GiB PLE table is **file-backed mmap**:
it counts as page cache and is reclaimed under pressure, not a second copy.

Smart mode stops SearXNG and drops caches; `dormir` stops llama-swap entirely. Page cache
from models is reclaimable — do not read `free -m` as “used”.

Useful checks on the box:

```bash
ps -eo pid,rss,comm,args --sort=-rss | head -20
podman stats --no-stream
free -m
```

## 7. Modes

| Mode | What it does |
|---|---|
| **assistant** | Daily mode. `LLM_MODEL` resident, cron jobs and Discord active. |
| **smart** | Programming mode. Preloads `LLM_SMART_MODEL`, pauses Discord and cron, stops SearXNG (~160–220 MB back), exposes the model at `:8080`. Returning to assistant reloads the light model and restarts SearXNG if it was running. |
| **sleep** | Stops llama-swap, frees VRAM. Jobs start it again when needed. |

A curfew at 01:00 switches smart to sleep (`SMART_MODE_CURFEW_HOUR`). Mode keywords work in
all four languages, and in Signal you can also type `mode intelligent` / `modo asistente`.

## 8. Languages and commands

`BOT_LANG` selects the interface language and the language the LLM writes in. The slash
command names follow it:

| | English | Español | Deutsch | Français |
|---|---|---|---|---|
| Status | `/status` | `/estado` | `/status` | `/statut` |
| Mode | `/mode` | `/modo` | `/modus` | `/mode` |
| Image | `/image` | `/imagen` | `/bild` | `/image` |
| Research | `/research` | `/investigar` | `/recherche` | `/recherche` |
| Forget | `/forget` | `/olvidar` | `/vergessen` | `/oublier` |
| Help | `/help` | `/ayuda` | `/hilfe` | `/aide` |

Changing the language requires restarting `queue-runner`; Discord re-syncs the command list.

## 9. Chat transports

### Discord

Token + owner ID in `.env`. Slash commands, buttons for approvals, threads and streaming.

### Signal (optional)

Uses a local **`signal-cli`** daemon (linked device, JSON-RPC on `127.0.0.1:7583`). The
installer creates the service but does not link the account:

```bash
signal-cli --data-dir /var/lib/signal-cli -a +YOUR_BOT_NUMBER link -n bc250
# scan the QR from Signal > Linked devices
rc-service signal-cli start        # or systemctl start signal-cli
```

Signal has no slash commands, buttons, threads or message edits. Commands become plain text
(`status`, `mode intelligent`, `help`, `forget <key>`, `aprobar <name>`); approvals are text;
replies are one final message. Attachments, jobs and reports work the same.

`CHAT_BACKEND=discord|signal|both`. In `both`, reports go to both transports and each reply
stays on the transport it came from.

## 10. Jobs and reports

Jobs live in `/opt/netscan/data/jobs.json`. A job can write a Markdown digest
(`latest-digest.md`) and declare it in `report`, with optional `only_if` and `dedupe`. Reports
are delivered to the owner over the configured transport. Jobs pause outside
`USEFUL_HOURS_START`/`END` (default 09:00–21:00) and while smart mode is active.

## 11. API

llama-swap is OpenAI-compatible:

```bash
curl http://localhost:8080/v1/models
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-bcq-abliterated","messages":[{"role":"user","content":"hi"}]}'
```

## 12. Operations

```bash
rc-service llama-swap status          # Alpine
rc-service queue-runner status
tail -f /opt/netscan/data/queue-runner.log

systemctl status llama-swap queue-runner   # Arch/Fedora
```

If a service reports a failed stop while still finishing work:
`rc-service llama-swap zap && rc-service llama-swap start`. `sshd` “connection reset” during
key exchange is usually memory pressure/fork failure, not SSH.

## 13. Credits

- Started from **[akandr](https://github.com/akandr)**'s BC-250 project. Thanks for the
  original hardware work.
- llama.cpp (ggml-org and forks), llama-swap (mostlygeek), stable-diffusion.cpp (leejet),
  whisper.cpp, SearXNG, PreonStar/q36 (Trecto34/Ninnix), signal-cli (AsamK).
- Model weights keep their own licences; abliterated/uncensored variants are the operator's
  choice and responsibility.
