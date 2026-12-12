# BC-250 Assistant

Ein lokaler KI-Assistent auf einem **AMD BC-250** (16 GB Unified Memory, Vulkan/RADV):
Chat, Tools, Langzeitgedächtnis, geplante Jobs, Bild-/Videogenerierung, Audiotranskription,
PDF/OCR und eine **Discord- oder Signal**-Oberfläche — alles auf der Platte, ohne Cloud.

> **Basierend auf der BC-250-Arbeit von [akandr](https://github.com/akandr).** Dieses
> Repository entstand aus jenem Projekt und wird jetzt als eigener Assistent gepflegt: die
> geerbten Hardware-Notizen, Ollama-Experimente und der Benchmark-Katalog wurden bewusst aus
> der Dokumentation entfernt. Was folgt, beschreibt **diesen** Assistenten.

> Sprachen: [English](Readme.md) · [Español](Readme.es.md) · **Deutsch** · [Français](Readme.fr.md)

---

## 1. Was das ist

Das BC-250 ist ein Mining-Board mit AMDs Cyan-Skillfish-APU (Zen 2 + GFX1013, RDNA2-Klasse,
16 GB GDDR6 gemeinsam für CPU und GPU). Diese Software macht daraus einen selbst gehosteten
Assistenten mit einem OpenAI-kompatiblen Endpunkt auf `:8080` und einer Chat-Oberfläche.

Es verwendet **kein Ollama**. Der einzige Inferenzweg ist:

```
Chat / Jobs ──> llama-swap (:8080) ──> llama.cpp (Vulkan)
                                   └─> PreonStar (optional, BCQ)
```

Alles andere (Prompts, Tools, Memory, Planung) lebt in `queue-runner.py`.

## 2. Funktionen

- **Chat mit Tools.** Das Modell führt einen begrenzten Satz `EXEC:`-Befehle aus (Dateien,
  Suche, Memory, Medien), schlägt Dateiänderungen und Skripte vor und fragt um Freigabe.
- **Langzeitgedächtnis.** Präferenzen, Lektionen und Korrekturen überleben Sitzungen; der Bot
  fasst sie zusammen, um Kontext zu sparen.
- **Geplante Jobs.** `jobs.json` startet Scraper, Digests, Monitore und Analysen per Cron, mit
  Timeouts, `only_if` und `dedupe`.
- **Medien.** Bilder (stable-diffusion.cpp: Z-Image Turbo, Qwen-Image, HiDream, FLUX), Video
  (WAN), Hochskalierung, Audio (whisper.cpp) und PDF mit Text/OCR.
- **Recherche.** Tiefenrecherche über eine lokale **SearXNG**-Instanz.
- **Zwei Frontends.** Discord (Slash-Befehle, Buttons, Threads, Streaming) und **Signal**
  (Klartext, gleiche Jobs und Berichte), oder beides.
- **Vier Sprachen.** Englisch, Spanisch, Deutsch, Französisch — bei der Installation gewählt.
- **Drei Modi.** assistant, smart und sleep, mit automatischer VRAM/RAM-Bereinigung.

## 3. Voraussetzungen

- AMD BC-250, 16 GB UMA, funktionierendes Vulkan (RADV). ROCm wird nicht verwendet: hier ~2×
  langsamer.
- Alpine Linux (OpenRC) oder Arch/CachyOS/Fedora (systemd).
- ~50 GB freier Platz für Modelle.
- TTM auf `pages_limit=4194304` (macht der Installer; sonst passen große Modelle nicht).

## 4. Installation

```bash
git clone <dieses-repo> bc250-config
cd bc250-config
sudo ./install.sh install      # Pakete, llama.cpp, llama-swap, Dienste
sudo ./install.sh configure    # Sprache, Transport, Token, Modelle, .env
```

Das Engine-Menü bietet außerdem **[4] PreonStar only**: llama.cpp wird komplett übersprungen,
llama-swap proxy't stattdessen `p36-server` (gleiche API auf `:8080`). Nützlich, wenn das
BCQ-Modell die einzige Engine sein soll; llama.cpp lässt sich später mit
`install.sh switch-llama` ergänzen.

`install` **baut** nur die PreonStar-Engine. Das ~23 GB große BCQ-Modell wird später von
`configure` geladen (nach dem Hugging-Face-Token) und mit `configure-models` in llama-swap
eingetragen, wo du den Kontext pro Eintrag wählst.

`install.sh` ist **nur auf Englisch** und stellt zwei Produktfragen:

```
Bot language:     [1] English [2] Deutsch [3] Español [4] Français
Chat transport:  [1] Discord [2] Signal [3] Both
```

Nützliche Befehle:

```bash
sudo ./install.sh configure-models   # nur das llama-swap-Modellmenü
sudo ./install.sh preonstar          # PreonStar + Qwen4 BCQ (optional)
sudo ./install.sh sync               # Skripte + Locales aktualisieren, queue-runner neu starten
sudo ./install.sh update             # Pull + llama.cpp/llama-swap neu bauen
```

## 5. Modelle

GGUFs liegen in `/opt/llama-models`; das Menü schreibt pro Modell einen Eintrag in
`/opt/llama-swap/config.yaml` mit `--port ${PORT}`. Modellwechsel per Name an der API oder
`LLM_MODEL` in `.env` ändern und `queue-runner` neu starten. llama-swap entlädt das aktuelle
Modell vor dem nächsten; zwei Modelle passen nie gleichzeitig in 15,2 GiB.

Gemessen auf einem BC-250 (40 CU, Vulkan):

| Modell | Decode | Prefill | Gewichte |
|---|---:|---:|---:|
| Qwen3.8 27B dense (IQ3) | 17,2 t/s | 112 t/s | 9,7 GiB |
| Gemma 4 12B (Q4) | 34,7 t/s | 320 t/s | 6,9 GiB |
| Qwen3.6 35B-A3B MoE (Q2_K) | 75,8 t/s | 567 t/s | 12,3 GiB |
| PreonStar Qwen4 35B-A3B BCQ | 93–103 t/s (135–143 mit MTP) | ~1.222 t/s | 12,2 GiB |

### PreonStar (optional, eigene Engine)

PreonStar ist **kein** llama.cpp-Fork und liest keine beliebigen GGUFs. Es betreibt
Qwen4-35B-A3B im **BCQ-Verzeichnisformat** (eine Datei pro Experte plus 10,13 GiB
mmap-N-Gramm-Tabelle) und wird als normales llama-swap-Modell registriert.

```bash
sudo ./install.sh preonstar           # Engine + abliterated (unzensiert)
sudo ./install.sh preonstar --base    # Engine + Basisvariante
preonstar-ctl status                  # Engine/Modell/Dienst/Speicher
preonstar-ctl solo                    # Benchmark: llama-swap stoppen, p36 auf :8080
preonstar-ctl swap                    # zurück zu llama-swap
```

Standard: `--ctx 153600` (150K), `-ctk q4_0 -ctv q4_0`, MTP 5. Das ist die praktische Grenze mit
MTP (~150–160K); ohne MTP ~192K. Alpha-Software.

**Anderer Kontext pro Modus.** llama-swap kann `--ctx` nicht an einem laufenden Prozess ändern.
Dasselbe Modell zweimal mit verschiedenen Aliasen und Rollen eintragen:

```text
[p1] alias qwen4-bcq-64k   ctx 65536   Rolle p   (assistant, MTP an)
[p1] alias qwen4-bcq-130k  ctx 130000  Rolle s   (smart,     MTP an)
```

Beide zeigen auf dasselbe BCQ-Verzeichnis (keine doppelten Gewichte). Assistant lädt 64K, smart
lädt 130K; der Wechsel kostet ein Neuladen, keine Kopie. Dasselbe geht mit llama.cpp und zwei
`-c`-Werten auf derselben GGUF.

## 6. RAM-Verbrauch

Der Speicher wird von CPU und GPU geteilt. **Gemessen auf dem BC-250 (2026-12-12)** ohne
geladenes Modell, nur Discord, SearXNG eingeschwungen und einer aktiven SSH-Sitzung:

| Komponente | RAM |
|---|---:|
| Alpine-Basis + Kernel + `sshd`/Netzwerk/OpenRC | ~270–290 MB (abgeleitet) |
| `queue-runner` (Python + discord.py) | **~62 MB** |
| `llama-swap`-Proxy (Go) | **~68 MB** |
| SearXNG-Container + podman/conmon | **~153 MB** |
| **Leerlauf mit SearXNG** (`free -m` used) | **~570 MB** |
| **Leerlauf ohne SearXNG** (Smart-Modus) | **~451 MB** |
| GPU-GTT im Leerlauf | **12 MB** |
| `signal-cli` (hier nicht installiert) | +80–150 MB nativ · +250–400 MB JVM (Schätzung) |

`free -m` zeigt ~14,3 GB verfügbar; `used` enthält keinen Page-Cache (Spalte `buff/cache`,
freigebbar). Ohne SSH-Sitzung ~10–15 MB abziehen.

Das Modell ist der eigentliche Verbraucher: 6,9–12,3 GiB Gewichte plus KV-Cache. Bei 150K mit
`q4_0`-KV sind das ~0,75 GiB mehr. PreonStars 10,13 GiB PLE-Tabelle ist **dateigestütztes
mmap**: Sie zählt als Page-Cache und wird unter Druck freigegeben, keine zweite Kopie.

Smart-Modus stoppt SearXNG und leert Caches; `schlafen` stoppt llama-swap. Page-Cache ist
freigebbar — `free -m` nicht als „belegt“ lesen.

Prüfungen auf dem Board:

```bash
ps -eo pid,rss,comm,args --sort=-rss | head -20
podman stats --no-stream
free -m
```

## 7. Modi

| Modus | Verhalten |
|---|---|
| **assistant** | Alltag. `LLM_MODEL` resident, Cron und Discord aktiv. |
| **smart** | Programmiermodus. Lädt `LLM_SMART_MODEL`, pausiert Discord und Cron, stoppt SearXNG (~160–220 MB) und bietet das Modell auf `:8080` an. Zurück in assistant wird das leichte Modell geladen und SearXNG gestartet, falls es lief. |
| **sleep** | Stoppt llama-swap, gibt VRAM frei. Jobs starten es bei Bedarf. |

Eine Sperrstunde um 01:00 schaltet smart auf sleep (`SMART_MODE_CURFEW_HOUR`). Modus-Stichwörter
funktionieren in allen vier Sprachen; in Signal auch `mode intelligent` / `modus assistent`.

## 8. Sprachen und Befehle

`BOT_LANG` wählt die Oberflächensprache und die Sprache, in der das LLM schreibt. Die
Slash-Befehle folgen ihr:

| | English | Español | Deutsch | Français |
|---|---|---|---|---|
| Status | `/status` | `/estado` | `/status` | `/statut` |
| Modus | `/mode` | `/modo` | `/modus` | `/mode` |
| Bild | `/image` | `/imagen` | `/bild` | `/image` |
| Recherche | `/research` | `/investigar` | `/recherche` | `/recherche` |
| Vergessen | `/forget` | `/olvidar` | `/vergessen` | `/oublier` |
| Hilfe | `/help` | `/ayuda` | `/hilfe` | `/aide` |

Sprachwechsel erfordert einen Neustart von `queue-runner`; Discord synchronisiert die Befehle
neu.

## 9. Chat-Transporte

### Discord

Token und Owner-ID in `.env`. Slash-Befehle, Freigabe-Buttons, Threads und Streaming.

### Signal (optional)

Nutzt einen lokalen **`signal-cli`**-Daemon (verknüpftes Gerät, JSON-RPC auf
`127.0.0.1:7583`). Der Installer legt den Dienst an, verknüpft aber kein Konto:

```bash
signal-cli --data-dir /var/lib/signal-cli -a +DEINE_NUMMER link -n bc250
# QR aus Signal > Verknüpfte Geräte scannen
rc-service signal-cli start        # oder systemctl start signal-cli
```

Signal hat keine Slash-Befehle, Buttons, Threads oder Nachrichtenbearbeitung. Befehle werden zu
Text (`status`, `mode intelligent`, `help`, `forget <key>`, `aprobar <name>`), Freigaben zu
Text, Antworten zu einer Nachricht. Anhänge, Jobs und Berichte funktionieren gleich.

`CHAT_BACKEND=discord|signal|both`. Bei `both` gehen Berichte an beide, Antworten bleiben beim
ursprünglichen Transport.

## 10. Jobs und Berichte

Jobs liegen in `/opt/netscan/data/jobs.json`. Ein Job kann einen Markdown-Digest
(`latest-digest.md`) schreiben und in `report` deklarieren, optional mit `only_if` und `dedupe`.
Berichte gehen über den konfigurierten Transport an den Owner. Jobs pausieren außerhalb von
`USEFUL_HOURS_START`/`END` (09:00–21:00) und während smart.

## 11. API

llama-swap ist OpenAI-kompatibel:

```bash
curl http://localhost:8080/v1/models
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-bcq-abliterated","messages":[{"role":"user","content":"hallo"}]}'
```

## 12. Betrieb

```bash
rc-service llama-swap status          # Alpine
rc-service queue-runner status
tail -f /opt/netscan/data/queue-runner.log

systemctl status llama-swap queue-runner   # Arch/Fedora
```

Meldet ein Dienst einen fehlgeschlagenen Stopp, während er noch arbeitet:
`rc-service llama-swap zap && rc-service llama-swap start`. „Connection reset“ von `sshd` beim
Schlüsselaustausch ist meist Speicherdruck/Fork-Fehler, nicht SSH.

## 13. Danksagung

- Entstanden aus dem BC-250-Projekt von **[akandr](https://github.com/akandr)**. Danke für die
  ursprüngliche Hardware-Arbeit.
- llama.cpp (ggml-org und Forks), llama-swap (mostlygeek), stable-diffusion.cpp (leejet),
  whisper.cpp, SearXNG, PreonStar/q36 (Trecto34/Ninnix), signal-cli (AsamK).
- Modellgewichte behalten ihre Lizenzen; unzensierte/abliterated Varianten liegen in der
  Verantwortung des Betreibers.
