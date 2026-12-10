# BC-250 AI Home Server

**A 35B Mixture-of-Experts LLM, image/video generation and a Discord agent on a $150 AMD BC-250**
— Alpine Linux, OpenRC, llama.cpp (Vulkan), llama-swap, optional PreonStar (BCQ).

> Other languages: [Español](Readme.es.md) · [Deutsch](Readme.de.md) · [Français](Readme.fr.md)
> Full manual (hardware, BIOS, CU unlock, benchmarks, model catalogue):
> [English](Readme.en.full.md) · [Deutsch](Readme.de.full.md) · [Français](Readme.fr.full.md)

---

## 1. What this is

The BC-250 is a crypto-mining board built around AMD's Cyan Skillfish APU (Zen 2 + GFX1013,
RDNA2-class, 16 GB GDDR6 shared between CPU and GPU). With a community BIOS it makes a cheap,
quiet inference box. This repo installs and runs:

- **llama.cpp** with Vulkan, behind **llama-swap** (one OpenAI-compatible endpoint at `:8080`).
- **PreonStar (p36)** — optional separate C99/Vulkan engine for Qwen4-35B-A3B in its own
  **BCQ** format: ~150K context with MTP and ~1.2K t/s prefill on this board.
- **Discord agent** (`queue-runner`) with chat, tools, long-term memory, scheduled jobs,
  image/video generation (stable-diffusion.cpp), whisper.cpp audio and PDF/OCR.
- **SearXNG** locally (optional), used by the research jobs.

Measured on one BC-250 (40 CU, Vulkan, 15.2 GiB UMA):

| Model | Decode | Prefill | Fit |
|---|---:|---:|---|
| Qwen3.8 27B dense (IQ3) | 17.2 t/s | 112 t/s | 9.7 GiB |
| Gemma 4 12B (Q4) | 34.7 t/s | 320 t/s | 6.9 GiB |
| Huihui Qwen3.6 35B-A3B (Q2_K) | 75.8 t/s | 567 t/s | 12.3 GiB |
| PreonStar Qwen4 35B-A3B BCQ | 93–103 t/s (135–143 MTP) | ~1,222 t/s | 12.2 GiB |

Memory is the wall: context, KV cache and model weights share the same 15.2 GiB. The installer
tunes TTM (`pages_limit=4194304`), which is required before anything large fits.

## 2. Requirements

- AMD BC-250 with a 40-CU BIOS (the unlock is in `cu-unlock/`), 16 GB UMA.
- Alpine Linux (OpenRC) or Arch/CachyOS/Fedora (systemd).
- Working Vulkan (RADV). ROCm is **not** used here: on this board it measured ~2× slower.
- ~50 GB free disk (models dominate).

## 3. Install

```bash
git clone <this-repo> bc250-config
cd bc250-config
sudo ./install.sh install      # dependencies, llama.cpp, llama-swap, services
sudo ./install.sh configure    # token, models, language, .env
sudo ./install.sh configure-models   # only the model menu
```

`install.sh` is **English only**. It detects the distro and creates either OpenRC services
(Alpine) or systemd units (Arch/CachyOS/Fedora). Re-running it is safe: an existing `.env` is
merged, never replaced, and the model menu appends to `config.yaml` instead of rewriting it.

### Bot language

During `install`/`configure` the installer asks:

```
Bot language (installer stays in English):
    [1] English (en)
    [2] Deutsch (de)
    [3] Español (es)
    [4] Français (fr)
```

The answer is stored as `BOT_LANG` in `/opt/netscan/.env` (default `en`). It selects the Discord
interface language (commands, modes, status, errors) and instructs the LLM to answer and write
reports in that language. The installer itself remains English.

## 4. Models and engines

Models live in `/opt/llama-models`; llama-swap points at them from `/opt/llama-swap/config.yaml`.
The menu writes one entry per model with `--port ${PORT}` (required: llama-server 0.7 changed its
default port to 9931, while llama-swap proxies to `${PORT}`).

Switch models by name at the API, or change `LLM_MODEL` in `.env` and restart `queue-runner`.
llama-swap unloads the current model before starting the next one, so models never compete for
the same 15.2 GiB.

### PreonStar (optional)

PreonStar is a separate engine, not a llama.cpp fork, and it does not read arbitrary GGUFs.
It runs Qwen4-35B-A3B in the **BCQ directory format** (one file per expert plus a 10.13 GiB
mmap'd n-gram table), offers uncensored (abliterated) and base variants, and is registered as one
more llama-swap model — so the bot uses it unchanged.

```bash
sudo ./install.sh preonstar           # engine + abliterated model (~23 GB)
sudo ./install.sh preonstar --base    # engine + base model
sudo ./install.sh preonstar --no-download
preonstar-ctl status                  # engine/model/service/memory
preonstar-ctl solo                    # benchmark: stops llama-swap, p36 on :8080
preonstar-ctl swap                    # back to llama-swap
```

Default entry: `--ctx 153600` (150K), `-ctk q4_0 -ctv q4_0`, MTP 5. That is the practical ceiling
with MTP on (~150–160K); without MTP the model reaches ~192K. It is alpha software: read the
`preonstar-ctl` output before trusting a fresh build.

## 5. Modes

Mode switching works by keyword or `/modo`:

| Mode | What it does |
|---|---|
| **assistant** (`asistente`) | Daily mode. Loads `LLM_MODEL`, cron jobs run. |
| **smart** (`inteligente`) | Programming mode. Preloads `LLM_SMART_MODEL` and leaves it resident; Discord is paused, cron jobs are skipped, the model is exposed at `:8080`. SearXNG is stopped too (~160–220 MB back) and started again on return to assistant if it was running. |
| **sleep** (`dormir`) | Stops llama-swap, frees VRAM. Cron jobs start the model again when needed. |

`LLM_SMART_MODEL` is whatever model you gave the `smart` role in the model menu (llama.cpp,
bee.cpp or PreonStar — llama-swap does not care which binary is behind a model). A curfew at
01:00 switches smart to sleep (`SMART_MODE_CURFEW_HOUR`).

## 6. Discord agent

- Chat with streaming, tool calls (`EXEC: ...`), long-term memory and lessons.
- Slash commands follow `BOT_LANG`: `/status`, `/mode`, `/image`, `/research`, `/forget`,
  `/help` in English; `/estado`… in Spanish; `/modus`, `/bild`… in German; `/statut`,
  `/recherche`… in French.
- Scheduled jobs (`jobs.json`) for career search, music discovery, security feeds, digests,
  weather, system monitoring and more. Reports are written as `latest-digest.md`.
- Images/video via stable-diffusion.cpp, audio via whisper.cpp, PDF text + OCR.

Jobs are paused outside useful hours (`USEFUL_HOURS_START`/`END`, default 09:00–21:00).

### Signal (optional transport)

`install.sh` asks for the chat transport: **Discord**, **Signal** or **both**
(`CHAT_BACKEND`). Signal runs through a local `signal-cli` daemon (linked device,
JSON-RPC on `127.0.0.1:7583`); the installer creates the service but does not link
the account. Link it once:

```bash
signal-cli --data-dir /var/lib/signal-cli -a +YOUR_BOT_NUMBER link -n bc250
# scan the QR from Signal > Linked devices
rc-service signal-cli start        # or systemctl start signal-cli
```

Signal has no slash commands, buttons, threads or message edits: the commands
become plain text (`status`, `mode intelligent`, `help`, `forget <key>`,
`aprobar <name>`), approvals are text, and replies are sent as one final message.
Chat, attachments, jobs and report delivery use the same queue as Discord. The bot
needs `SIGNAL_NUMBER` (the linked number) and `SIGNAL_OWNER` (yours) in `.env`.

## 7. API

llama-swap is OpenAI-compatible:

```bash
curl http://localhost:8080/v1/models
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-bcq-abliterated","messages":[{"role":"user","content":"hi"}]}'
```

PreonStar also speaks Anthropic (`/v1/messages`) and Responses (`/v1/responses`) directly when
run standalone (`preonstar-ctl solo`).

## 8. Operations

```bash
rc-service llama-swap status          # Alpine
rc-service queue-runner status
tail -f /opt/netscan/data/queue-runner.log

systemctl status llama-swap queue-runner   # Arch/Fedora

sudo ./install.sh update              # pull + rebuild llama.cpp/llama-swap
sudo ./install.sh switch-llama        # rebuild only llama.cpp from another fork
sudo ./install.sh sync                # copy bot scripts + locales, restart queue-runner
```

If a service reports a failed stop while still finishing work, the known cure is
`rc-service llama-swap zap && rc-service llama-swap start`. `sshd` "connection reset" during key
exchange is usually memory pressure/fork failure, not SSH.

## 9. Documentation

- [Readme.en.full.md](Readme.en.full.md) — full English edition of the long manual (hardware,
  BIOS, CU unlock, benchmarks, model catalogue).
- [Readme.de.full.md](Readme.de.full.md) — full German edition of the long manual.
- [Readme.fr.full.md](Readme.fr.full.md) — full French edition of the long manual.
- [Readme.es.md](Readme.es.md) — full Spanish manual (hardware, BIOS, CU unlock, benchmarks,
  model catalogue). The most detailed reference.
- [Readme.de.md](Readme.de.md) — German quick guide.
- [Readme.fr.md](Readme.fr.md) — French quick guide.
- `cu-unlock/` — 40-CU BIOS unlock.
- `benchmarks/`, `rocm/` — measurement scripts and notes.

## 10. Credits

llama.cpp (ggml-org and forks), llama-swap (mostlygeek), stable-diffusion.cpp (leejet),
whisper.cpp, SearXNG, and PreonStar/q36 (Trecto34/Ninnix). Model weights keep their own licences;
abliterated/uncensored variants are the user's choice and responsibility.
