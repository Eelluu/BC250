# BC-250 KI-Heimserver

**Ein 35B-Mixture-of-Experts-LLM, Bild-/Videogenerierung und ein Discord-Agent auf einem
150-$-AMD-BC-250** — Alpine Linux, OpenRC, llama.cpp (Vulkan), llama-swap, optional PreonStar (BCQ).

> Andere Sprachen: [English](Readme.md) · [Español](Readme.es.md) · [Français](Readme.fr.md)
> Vollständiges Handbuch auf Deutsch: [Readme.de.full.md](Readme.de.full.md)

---

## 1. Was das ist

Das BC-250 ist ein Mining-Board mit AMDs Cyan-Skillfish-APU (Zen 2 + GFX1013, RDNA2-Klasse,
16 GB GDDR6 als gemeinsamer Speicher für CPU und GPU). Mit einem Community-BIOS wird daraus eine
günstige, leise Inferenz-Maschine. Dieses Repo installiert und betreibt:

- **llama.cpp** mit Vulkan hinter **llama-swap** (ein OpenAI-kompatibler Endpunkt auf `:8080`).
- **PreonStar (p36)** — optionale, eigenständige C99/Vulkan-Engine für Qwen4-35B-A3B im eigenen
  **BCQ**-Format: ~150K Kontext mit MTP und ~1.200 t/s Prefill auf diesem Board.
- **Discord-Agent** (`queue-runner`) mit Chat, Tools, Langzeitgedächtnis, geplanten Jobs,
  Bild/Video (stable-diffusion.cpp), Whisper-Audio und PDF/OCR.
- **SearXNG** lokal (optional) für die Recherche-Jobs.

Gemessen auf einem BC-250 (40 CU, Vulkan, 15,2 GiB UMA):

| Modell | Dekodierung | Prefill | Speicher |
|---|---:|---:|---|
| Qwen3.8 27B dense (IQ3) | 17,2 t/s | 112 t/s | 9,7 GiB |
| Gemma 4 12B (Q4) | 34,7 t/s | 320 t/s | 6,9 GiB |
| Huihui Qwen3.6 35B-A3B (Q2_K) | 75,8 t/s | 567 t/s | 12,3 GiB |
| PreonStar Qwen4 35B-A3B BCQ | 93–103 t/s (135–143 MTP) | ~1.222 t/s | 12,2 GiB |

Der Speicher ist die Grenze: Kontext, KV-Cache und Gewichte teilen sich dieselben 15,2 GiB.
Der Installer setzt TTM (`pages_limit=4194304`), sonst passt nichts Größeres hinein.

## 2. Voraussetzungen

- AMD BC-250 mit 40-CU-BIOS (Unlock in `cu-unlock/`), 16 GB UMA.
- Alpine Linux (OpenRC) oder Arch/CachyOS/Fedora (systemd).
- Funktionierendes Vulkan (RADV). ROCm wird **nicht** verwendet: auf diesem Board ~2× langsamer.
- ~50 GB freier Platz (Modelle).

## 3. Installation

```bash
git clone <dieses-repo> bc250-config
cd bc250-config
sudo ./install.sh install      # Pakete, llama.cpp, llama-swap, Dienste
sudo ./install.sh configure    # Token, Modelle, Sprache, .env
sudo ./install.sh configure-models   # nur das Modellmenü
```

`install.sh` ist **nur auf Englisch**. Es erkennt die Distribution und legt OpenRC-Dienste
(Alpine) oder systemd-Units (Arch/CachyOS/Fedora) an. Erneutes Ausführen ist sicher: eine
vorhandene `.env` wird zusammengeführt, nie ersetzt, und das Modellmenü hängt an `config.yaml` an.

### Sprache des Bots

Bei `install`/`configure` fragt der Installer:

```
Bot language (installer stays in English):
    [1] English (en)
    [2] Deutsch (de)
    [3] Español (es)
    [4] Français (fr)
```

Die Antwort landet als `BOT_LANG` in `/opt/netscan/.env` (Standard `en`). Sie bestimmt die
Sprache der Discord-Oberfläche (Befehle, Modi, Status, Fehler) und weist das LLM an, Antworten und
Berichte in dieser Sprache zu schreiben. Der Installer selbst bleibt Englisch.

## 4. Modelle und Engines

Modelle liegen in `/opt/llama-models`; llama-swap referenziert sie in
`/opt/llama-swap/config.yaml`. Das Menü schreibt pro Modell `--port ${PORT}` (nötig: llama-server
0.7 nutzt standardmäßig 9931, llama-swap proxyt aber auf `${PORT}`).

Modellwechsel per Name an der API oder `LLM_MODEL` in `.env` ändern und `queue-runner` neu
starten. llama-swap entlädt das aktuelle Modell, bevor es das nächste lädt — zwei Modelle passen
nicht gleichzeitig in 15,2 GiB.

### PreonStar (optional)

PreonStar ist eine eigene Engine, kein llama.cpp-Fork, und liest keine beliebigen GGUFs. Es
betreibt Qwen4-35B-A3B im **BCQ-Verzeichnisformat** (eine Datei pro Experte plus 10,13 GiB
mmap-N-Gramm-Tabelle), bietet eine unzensierte (abliterated) und eine Basisvariante und wird als
ganz normales llama-swap-Modell registriert — der Bot nutzt es unverändert.

```bash
sudo ./install.sh preonstar           # Engine + abliterated Modell (~23 GB)
sudo ./install.sh preonstar --base    # Engine + Basisvariante
sudo ./install.sh preonstar --no-download
preonstar-ctl status                  # Engine/Modell/Dienst/Speicher
preonstar-ctl solo                    # Benchmark: llama-swap stoppen, p36 auf :8080
preonstar-ctl swap                    # zurück zu llama-swap
```

Standard: `--ctx 153600` (150K), `-ctk q4_0 -ctv q4_0`, MTP 5. Das ist die praktische Grenze mit
MTP (~150–160K); ohne MTP erreicht das Modell ~192K. Alpha-Software: erst `preonstar-ctl status`
prüfen, dann dem frischen Build vertrauen.

## 5. Modi

Modi per Stichwort oder `/modo`:

| Modus | Verhalten |
|---|---|
| **assistant** (`assistent`) | Alltag. Lädt `LLM_MODEL`, Cron-Jobs laufen. |
| **smart** (`smart`) | Programmiermodus. Lädt `LLM_SMART_MODEL` und hält es resident; Discord pausiert, Cron-Jobs werden übersprungen, Modell auf `:8080`. |
| **sleep** (`schlafen`) | Stoppt llama-swap, gibt VRAM frei. Cron-Jobs starten das Modell bei Bedarf. |

`LLM_SMART_MODEL` ist das Modell mit der `smart`-Rolle aus dem Menü (llama.cpp, bee.cpp oder
PreonStar — llama-swap ist das egal). Eine Sperrstunde um 01:00 schaltet smart auf sleep
(`SMART_MODE_CURFEW_HOUR`).

## 6. Discord-Agent

- Chat mit Streaming, Tool-Aufrufen (`EXEC: ...`), Langzeitgedächtnis und Lektionen.
- Slash-Befehle folgen `BOT_LANG`: `/status`, `/modus`, `/bild`, `/recherche`, `/vergessen`,
  `/hilfe` (Spanisch: `/estado`…, Englisch: `/mode`…, Französisch: `/statut`…).
- Geplante Jobs (`jobs.json`) für Jobsuche, Musik, Sicherheits-Feeds, Digests, Wetter,
  Systemüberwachung u. a. Berichte als `latest-digest.md`.
- Bilder/Video über stable-diffusion.cpp, Audio über whisper.cpp, PDF-Text + OCR.

Jobs pausieren außerhalb der Nutzungszeiten (`USEFUL_HOURS_START`/`END`, Standard 09:00–21:00).

### Signal (optional)

`CHAT_BACKEND=signal|both` schaltet den Chat auf einen lokalen `signal-cli`-Daemon
(verknüpftes Gerät, JSON-RPC auf `127.0.0.1:7583`) um. Keine Slash-Befehle/Buttons:
die Befehle werden zu Text (`status`, `mode intelligent`, `help`, `aprobar <name>`),
und Antworten kommen als eine Nachricht. Jobs und Berichte laufen über dieselbe Queue.

## 7. API

```bash
curl http://localhost:8080/v1/models
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-bcq-abliterated","messages":[{"role":"user","content":"hi"}]}'
```

PreonStar spricht standalone (`preonstar-ctl solo`) zusätzlich Anthropic (`/v1/messages`) und
Responses (`/v1/responses`).

## 8. Betrieb

```bash
rc-service llama-swap status          # Alpine
rc-service queue-runner status
tail -f /opt/netscan/data/queue-runner.log

systemctl status llama-swap queue-runner   # Arch/Fedora

sudo ./install.sh update              # Pull + Neubau llama.cpp/llama-swap
sudo ./install.sh switch-llama        # nur llama.cpp aus einem anderen Fork neu bauen
sudo ./install.sh sync                # Bot-Skripte + Locales kopieren, queue-runner neu starten
```

Meldet ein Dienst einen fehlgeschlagenen Stopp, während er noch arbeitet, hilft
`rc-service llama-swap zap && rc-service llama-swap start`. `sshd` „connection reset“ beim
Schlüsselaustausch ist meist Speicherdruck/Fork-Fehler, nicht SSH.

## 9. Dokumentation

- [Readme.es.md](Readme.es.md) — vollständiges spanisches Handbuch (Hardware, BIOS, CU-Unlock,
  Benchmarks, Modellkatalog). Die ausführlichste Referenz.
- [Readme.md](Readme.md) — englische Hauptdokumentation.
- [Readme.fr.md](Readme.fr.md) — französische Kurzanleitung.
- `cu-unlock/` — 40-CU-BIOS-Unlock.
- `benchmarks/`, `rocm/` — Messskripte und Notizen.

## 10. Danksagung

llama.cpp (ggml-org und Forks), llama-swap (mostlygeek), stable-diffusion.cpp (leejet),
whisper.cpp, SearXNG sowie PreonStar/q36 (Trecto34/Ninnix). Modellgewichte behalten ihre eigenen
Lizenzen; unzensierte/abliterated Varianten sind Entscheidung und Verantwortung des Nutzers.
