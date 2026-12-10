```
 ██████╗  ██████╗       ██████╗ ███████╗ ██████╗
 ██╔══██╗██╔════╝       ╚════██╗██╔════╝██╔═████╗
 ██████╔╝██║      █████╗ █████╔╝███████╗██║██╔██║
 ██╔══██╗██║      ╚════╝██╔═══╝ ╚════██║████╔╝██║
 ██████╔╝╚██████╗       ███████╗███████║╚██████╔╝
 ╚═════╝  ╚═════╝       ╚══════╝╚══════╝ ╚═════╝
```

<div align="center">

**GPU-beschleunigter KI-Heimserver auf einer obskuren AMD-APU — Discord v10, Llama-Swap, Alpine Linux / CachyOS / Arch Linux**

`Zen 2 · GFX1013 ("RDNA 1.5", informell) · 16 GB unified · Vulkan · v10 Discord Bot · Precise Scheduling`

---

> Hauptdokumentation: [English](Readme.md) · [Deutsch](Readme.de.md) · [Français](Readme.fr.md)
> Dies ist das ausführliche Handbuch auf Deutsch (Hardware, BIOS, Benchmarks, Modellkatalog).

## ░░ v10: Das definitive Handbuch (Die Discord-Ära) 🦞

Willkommen bei Version 10 deines BC-250-Servers. Dieser Abschnitt ist so aufgebaut, dass du alles **Schritt für Schritt** einrichten kannst — auch wenn du noch keine Erfahrung mit Linux oder KI hast.

### 🛠️ SCHRITT 1: Das „Gehirn" von Clawd vorbereiten
Die gesamte Logik deines Servers lebt in `/opt/netscan/`. Stelle sicher, dass du alle deine Dateien dorthin kopierst. Die wichtigsten Dateien sind:
1.  **`.env` (Deine Geheimnisse)**: Hier speichern wir die Discord-Tokens, das KI-Modell und die Bildkonfiguration (Schlüssel `SD_*`). Sie liegt in **`/opt/netscan/.env`**, mit Rechten `600`, und ist **nicht in git**. Eine kommentierte Vorlage mit allen Schlüsseln findest du in [`.env.template`](.env.template).
2.  **`jobs.json` (Dein Zeitplan)**: Hier legst du fest, welche Skripte zu welcher exakten Uhrzeit laufen.
3.  **`profile.json` (Deine Identität)**: Hier sagst du der KI, wer du bist und was dich interessiert.
4.  **`cv_master.md` (Dein Super-Lebenslauf)**: Trage hier alle deine Fähigkeiten ein, damit Clawd dir bei der Jobsuche hilft.

### 🐧 SCHRITT 2: Systeminstallation

Das Installationsskript (`install.sh`) erkennt automatisch, ob du auf **Alpine Linux**, einer **Arch/CachyOS**-basierten Distribution oder auf **Fedora/RHEL** bist, und wendet die passenden Pakete und das richtige Init-System an (OpenRC unter Alpine, systemd unter CachyOS/Arch/Fedora). In jedem Fall genügt:

```bash
sudo ./install.sh install
sudo ./install.sh configure
```

Wenn du es unter **Alpine Linux** lieber manuell machen möchtest:
```bash
# 1. Instalar herramientas de sistema y ddgr para búsquedas
apk update
apk add python3 py3-pip curl ffmpeg bash ddgr ca-certificates git git-lfs

# 2. Crear un entorno seguro para Python (VENV)
mkdir -p /opt/netscan
python3 -m venv /opt/netscan/venv
source /opt/netscan/venv/bin/activate

# 3. Instalar las librerías del Bot
pip install discord.py pillow aiohttp croniter huggingface_hub
```

#### Hinweise für CachyOS / Arch Linux
- Das Installationsskript verwendet `pacman -Sy`, um die Repositories zu synchronisieren, **ohne das gesamte System zu aktualisieren**. Wenn du lieber zuerst das komplette System aktualisieren möchtest, führe `sudo pacman -Syu` vor `install.sh` aus.
- `ddgr` (Websuche) ist im AUR. `install.sh` versucht es automatisch zu installieren, wenn du `yay` oder `paru` hast. Wenn du keinen AUR-Helper hast, installiere es manuell mit `yay -S ddgr` oder lade das PKGBUILD herunter.
- Das Installationsskript erstellt und aktiviert die systemd-Dienste `llama-swap.service` und `queue-runner.service` sowie einen Dienst `bc250-kernel-tune.service`, um die TTM-Einstellungen und den CPU-Governor dauerhaft zu setzen.

Nach der Konfiguration startest du die Dienste unter CachyOS/Arch mit `systemctl`:

```bash
sudo systemctl start llama-swap
sudo systemctl start queue-runner
sudo systemctl status llama-swap queue-runner
```

> 💡 **Tipp:** Die manuellen Schritte weiter unten, die unter Alpine `rc-service` oder `rc-update` verwenden, werden unter CachyOS/Arch durch `systemctl` ersetzt.

#### Hinweise für Fedora / RHEL

- Unter **RHEL** aktivierst du zuerst das EPEL-Repository: `sudo dnf install epel-release` (und bei Bedarf das CRB/PowerTools-Repository).
- `ddgr` (Websuche) ist nicht in den Fedora-Repositories enthalten. Wenn du es brauchst, installiere es manuell oder verwende eine andere Suchmaschine.
- Die Dienste werden mit `systemctl` verwaltet, genau wie unter CachyOS/Arch.

Wenn du die Abhängigkeiten unter **Fedora** oder **RHEL** lieber manuell installierst:

```bash
sudo dnf install -y --skip-unavailable \
    python3 python3-pip python3-pillow curl bash git git-lfs \
    make cmake gcc gcc-c++ vulkan-headers vulkan-loader-devel mesa-vulkan-drivers \
    libshaderc-devel glslc libwebp-devel spirv-headers-devel \
    golang nodejs npm ffmpeg ca-certificates python3-pyyaml poppler-utils \
    pciutils usbutils util-linux psmisc bubblewrap
```

### 🤖 SCHRITT 3: Deinen Discord-Bot konfigurieren
Clawd spricht jetzt über Discord mit dir. So aktivierst du ihn:
1. Erstelle einen Bot im [Discord Developer Portal](https://discord.com/developers/applications).
2. Hole dir dein **Token** und deine **User ID**.
3. Trage diese Informationen in deine Datei `/opt/netscan/.env` ein.

> **Ein erneuter Aufruf von `install.sh` löscht nichts mehr.** Wenn `/opt/netscan/.env` existiert,
> bleiben die aktuellen Werte erhalten und du wirst nur nach dem gefragt, was fehlt: beim Bot-Token
> und bei der User ID behält `Enter` das, was bereits da ist. Schlüssel, die die Vorlage nicht kennt
> (`JAMENDO_CLIENT_ID`, `HASS_TOKEN`, alle, die du von Hand hinzufügst), bleiben am Ende der Datei
> unter `# Kept from the previous .env` erhalten, und die vorherige Datei wird als
> `.env.bak-<Datum>` gesichert. Um nur ein Modell zu ändern, musst du das Token nicht erneut eingeben.

### ⚙️ SCHRITT 4: Modellverwaltung (Llama-Swap)
Das System ist dynamisch. Du musst nichts programmieren, um die KI zu wechseln:
1. Ändere in deiner `.env`-Datei die Zeile `LLM_MODEL="name-deines-modells"`.
2. Dieser Name muss mit dem übereinstimmen, den du in deiner `llama-swap.yaml` konfiguriert hast.
3. **Zum Herunterladen von Modellen:** Verwende `huggingface-cli download <repo> <datei> --local-dir /opt/llama-models`.

#### 🚀 Optionales Extra: PreonStar (alternativer Motor für Qwen4-35B-A3B BCQ)
`install.sh` kann zusätzlich **PreonStar (p36)** installieren, eine separate C99/Vulkan-Engine (kein
llama.cpp) mit eigenem **BCQ**-Format für Qwen4-35B-A3B: **150K Kontext mit MTP**
(KV `q4_0`) und ~1.200 t/s Prefill auf der BC-250. Sie registriert sich als **ein weiteres Modell in
llama-swap**, sodass der Bot sie wie jedes andere nutzt (ohne `LLM_URL` oder Modi anzufassen).
```bash
sudo ./install.sh preonstar          # motor + modelo abliterated (sin censura)
sudo ./install.sh preonstar --base   # motor + modelo base (alineado)
preonstar-ctl status                 # estado del motor y del modelo
preonstar-ctl solo                   # prueba aislada: para llama-swap y usa p36 en :8080
preonstar-ctl swap                   # vuelve a llama-swap
```
Im Bot setzt `install.sh preonstar` den `LLM_SMART_MODEL` auf dieses Modell (falls er leer war), sodass
der **Smart-Modus** es lädt und mit 150K + MTP für das Programmieren resident hält; der **Assistent**
kehrt zum leichten Modell zurück. Du kannst es auch manuell mit `install.sh configure-models` (Rolle `s`) zuweisen.

Achtung: Es ist **Alpha** und jede Variante belegt ~23 GB. BCQ ist **kein** GGUF: Lade es nicht mit
`llama-server` (nur `p36-server` versteht es).

### 🧠 SCHRITT 5: Speicheroptimierung (ZRAM + NVMe)
Deine Platine hat 16 GB GDDR6-RAM. Damit daraus scheinbar **24 GB** werden und deine NVMe geschont wird:
```bash
# Activa ZRAM (RAM comprimida ultra-rápida)
apk add zram-init
echo 'type="devices"\ndevices="zram0"\nsize_zram0="8G"\nalgorithm_zram0="zstd"\npriority_zram0="100"' > /etc/conf.d/zram-init
rc-update add zram-init default
rc-service zram-init start

# Activa Swap en NVMe (Red de seguridad de 16GB con prioridad baja)
# ⚠️ En btrfs (por defecto en Fedora) NO usar fallocate:
sudo btrfs filesystem mkswapfile --size 16G /opt/netscan/data/swapfile   # ← kernel 6.1+
# Alternativa manual (si btrfs mkswapfile no existe):
# truncate -s 16G /opt/netscan/data/swapfile
# chattr +C /opt/netscan/data/swapfile   # ← NOCOW ANTES de escribir datos
# dd if=/dev/zero of=/opt/netscan/data/swapfile bs=1M count=16384 status=progress
chmod 600 /opt/netscan/data/swapfile
mkswap /opt/netscan/data/swapfile
swapon -p -2 /opt/netscan/data/swapfile
```

### 📅 SCHRITT 6: Dein automatisierter Wochenplan
Dank der **Cron**-Präzision weiß Clawd bereits, was an jedem Tag zu tun ist:
*   **Montag:** Generiert 5 Ideen für **Kotlin-Apps** mit technischen Plänen.
*   **Dienstag/Donnerstag/Samstag:** Sucht **Jobs** und passt deinen Lebenslauf individuell an.
*   **Mittwoch:** Schreibt ein im Internet verifiziertes **Geschichts**-Drehbuch.
*   **Freitag:** Gibt dir Ideen für rentable **SaaS**-Geschäftsmodelle.
*   **Samstag:** **Selbstaudit** und Suche nach Software-Verbesserungen für den Server.
*   **Sonntag:** Erstellt deine Liste mit monetarisierbarer **House-Musik** für YouTube.

---

[![Code: AGPL v3](https://img.shields.io/badge/Code-AGPL%20v3-blue.svg)](LICENSE)
[![Docs: CC BY-SA 4.0](https://img.shields.io/badge/Docs-CC%20BY--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-sa/4.0/)

<img src="images/bc250.jpg" width="600" alt="BC-250 test platform">

*Die BC-250, versorgt über ein ATX-Netzteil, gekühlt von einem defekten AIO-Radiator mit 3 Lüftern, der einfach oben drauf liegt. Läuft trotzdem bisher ohne Probleme im 24/7-Betrieb.*

</div>

> Eine vollständige Anleitung zum Betrieb eines **Sprachmodells mit 35 Milliarden Parametern** (Mixture-of-Experts-Architektur), zur **FLUX.2-Bildgenerierung** und zu 330 autonomen Jobs auf der AMD BC-250 — einem Krypto-Mining-Board rund um AMDs Cyan-Skillfish-APU (Zen 2 + GFX1013-GPU, 16 GB GDDR6), das in der Community oft mit der Silizium-Linie der PS5 in Verbindung gebracht wird ([Phoronix](https://www.phoronix.com/news/AMD-RADV-PS5-BC-250), [LLVM AMDGPU](https://llvm.org/docs/AMDGPUUsage.html#processors)) und mit einem von der Community gepatchten BIOS als Headless-KI-Server zweckentfremdet wurde.
>
> 35B MoE mit 37,5 tok/s (Token/Sekunde) bei einer Kontextzuweisungs-Obergrenze von 64K und 32K praktisch gefülltem Kontext, FLUX.2-klein-9B als bevorzugtem Bildmodell aus Seiten-an-Seiten-Tests, hardwarespezifische Treiber-Workarounds, Hinweise zum Speicher-Tuning und praxisnahe Benchmarks auf dieser Nischen-Hardware. Wenn du neu in der LLM-Terminologie bist, sieh dir das Glossar unten an.

> **Was daran ungewöhnlich ist:** Dieses Dokument beschreibt einen öffentlichen, realen LLM-Inferenzbetrieb auf BC-250-/GFX1013-Hardware — Silizium aus der GFX10-Ära, das die Community informell „RDNA 1.5" nennt. Die Userspace-Bibliotheken von ROCm liefern keinen GFX1013-Support. OpenCL/rusticl war in dieser Konfiguration nicht funktionsfähig. Auf diesem Stack aus Fedora 43 / Mesa 25.3.4 war Vulkan der einzige gefundene nutzbare GPU-Compute-Pfad — und selbst dafür mussten zwei Speicher-Engpässe des Kernels umgangen werden (GTT-Limit + TTM `pages_limit`), bevor 14B-Modelle liefen.
>
> **Haftungsausschluss:** Sofern nicht anders angegeben, sind die Leistungszahlen in diesem Dokument lokale Messungen von einer BC-250-Platine mit Fedora 43, Mesa 25.3.4 und Ollama 0.18.0 mit bestimmten Modell-Quantisierungen. Es sind keine Hersteller-Benchmarks und sie sind auf anderen Software-Stacks möglicherweise nicht reproduzierbar.

<details><summary><b>Kurzglossar — in diesem Dokument verwendete Begriffe zur LLM-Inferenz</b></summary>

| Begriff | Bedeutung |
|------|---------------|
| **LLM** | Large Language Model — ein auf Text trainiertes neuronales Netz, das Antworten Token für Token erzeugt. Stell es dir als zustandslose Funktion vor: Prompt rein, Text raus. |
| **Token** | Die grundlegende Einheit, mit der LLMs arbeiten. Ungefähr ¾ eines Wortes im Englischen. „Hello world" ≈ 2 Token. |
| **tok/s** | Token pro Sekunde — der Durchsatz bei der Generierung. Höher = schnellere Antworten. |
| **Parameter (3B, 14B, 35B)** | Die Anzahl der trainierten Gewichte im Modell. Mehr Parameter bedeuten im Allgemeinen bessere Qualität, aber mehr Speicher und langsamere Inferenz. Ein 14B-Modell hat 14 Milliarden Gleitkomma-Gewichte. |
| **Quantisierung (Q4_0, IQ2_M, Q4_K_M)** | Das Komprimieren von Modellgewichten von 16-Bit-Floats auf weniger Bits. Q4 = 4 Bit pro Gewicht (~4× kleiner). IQ2_M ≈ 2,5 Bit (~6× kleiner). Tauscht Präzision gegen Speicher — wie die Wahl zwischen float32 und int8 für eine DSP-Pipeline. |
| **GGUF** | Dateiformat für quantisierte Modelle (aus llama.cpp). Enthält Gewichte + Metadaten. Vergleichbar mit einem Firmware-Binary mit eingebetteter Konfiguration. |
| **Kontextfenster / Kontextlänge** | Wie viele Token das Modell auf einmal „sehen" kann (Prompt + Antwort). Ein 64K-Kontext = ~48K Wörter. Das Modell hat zwischen Aufrufen kein Gedächtnis — alles muss in dieses Fenster passen. |
| **KV-Cache** | Key-Value-Cache — Arbeitsspeicher, der während der Inferenz zugewiesen wird, um den Attention-Zustand für jedes Token im Kontext zu speichern. Wächst linear mit der Kontextlänge. Das ist der größte VRAM-Verbraucher neben den Modellgewichten. |
| **Prefill** | Die Phase, in der das Modell deinen gesamten Prompt verarbeitet, bevor es das erste Ausgabe-Token erzeugt. Geschwindigkeit in tok/s. Bei kurzen Prompts oft rechenintensiv; bei größeren Kontexten wird der Speicherverkehr zum wesentlichen Begrenzer. |
| **Generierung** | Die Phase, in der das Modell Ausgabe-Token nacheinander erzeugt. Jedes neue Token erfordert einmal das Lesen aller Modellgewichte. Begrenzt durch Speicherbandbreite × Parameteranzahl. |
| **TTFT** | Time To First Token — die Wanduhr-Verzögerung vom Senden eines Prompts bis zum Empfang des ersten Ausgabe-Tokens. Enthält die Ladezeit des Modells (falls kalt) + Prefill-Zeit. |
| **MoE (Mixture of Experts)** | Architektur, bei der pro Token nur eine Teilmenge der Parameter aktiviert wird. Ein 35B-MoE mit 3B aktiv bedeutet 35B Gesamtgewichte im Speicher, aber nur 3B werden für die Berechnung jedes Tokens verwendet — schneller als ein dichtes 35B-Modell, mit einer Qualität näher an 35B als an 3B. |
| **Dichtes Modell** | Ein Standardmodell, bei dem alle Parameter für jedes Token aktiviert werden. Ein dichtes 14B-Modell führt 14B Operationen pro Token aus. |
| **Ollama** | Lokaler LLM-Inferenzserver. Umhüllt llama.cpp mit einer HTTP-API. Verwaltet Modellladen, KV-Cache und GPU-Offload. |
| **Think-Modus / Thinking-Token** | Manche Modelle (DeepSeek-R1, Qwen3) erzeugen interne Denk-Token vor der sichtbaren Antwort. Diese verbrauchen das Ausgabebudget und das Kontextfenster, werden dem Nutzer aber nicht angezeigt. |

</details>

---

## ░░ Inhalt

| § | Abschnitt | Was du findest |
|:---:|---------|------------------|
| | **`TEIL I ─ HARDWARE & SETUP`** | |
| [1](#1-hardware-overview) | Hardware-Überblick | Spezifikationen, Speicherarchitektur, Stromversorgung |
| [2](#2-driver--compute-stack) | Treiber & Compute-Stack | Was funktioniert (Vulkan), was nicht (ROCm) |
| [3](#3-ollama--vulkan-setup) | Ollama + Vulkan Setup | Installation, GPU-Speicher-Tuning (GTT + TTM) |
| [4](#4-models--benchmarks) | Modelle & Benchmarks | Modellkompatibilität, Geschwindigkeit, Speicherbudget |
| [4.10](#410-ollama-vs-upstream-llamacpp--vulkan-overhead-analysis) | ↳ Ollama vs llama.cpp | TG: +45% Qwen MoE (HEAD), 32K–64K: b8200 schneller |
| | **`TEIL II ─ KI-STACK`** | |
| [5](#5-discord-chat-bot) | Discord-Chat-Bot | Chat, Streaming, Tools, Vision, Audio, Gedächtnis, Recherche |
| [6](#6-image-generation) | Bildgenerierung | FLUX.2-klein-9B, synchrone Pipeline |
| | **`TEIL III ─ MONITORING & INTEL`** | |
| [7](#7-netscan-ecosystem) | Netscan-Ökosystem | 330 Jobs, queue-runner v7, 130-Seiten-Dashboard |
| [8](#8-career-intelligence) | Career Intelligence | Zweiphasen-Scanner, Gehalt, Patente |
| | **`TEIL IV ─ UMFASSENDE BENCHMARKS`** | |
| [B1](#b1-methodology) | Methodik | 5-Phasen-Suite, Prompt-Standardisierung, Bewertungskriterien |
| [B2](#b2-statistical-validation) | Statistische Validierung | CV < 1,5%, Nachweis der Zuverlässigkeit einzelner Läufe |
| [B3](#b3-generation-speed) | Generierungsgeschwindigkeit | tok/s, Prefill, TTFT, VRAM (31 von 33 Modellen) |
| [B4](#b4-quality-assessment) | Qualitätsbewertung | 5 Aufgaben × 3 Läufe, Aufschlüsselung pro Aufgabe, Stufenanalyse |
| [B5](#b5-context-scaling--filled-context) | Kontext-Skalierung | Filled-Context-Sweep, Degradation, Ceiling-Raster |
| [B6](#b6-long-context-quality) | Langkontext-Qualität | Faktabruf, Multi-Hop-Reasoning, Synthese @ 16K+32K |
| [B7](#b7-cold-start-timing) | Kaltstart-Timing | TTFT, Ladegeschwindigkeit, Chat-Latenzprofil |
| [B8](#b8-quantization-impact) | Auswirkung der Quantisierung | Vergleich Q4_K_M vs Q8_0 |
| [B9](#b9-image-generation-benchmarks) | Bildgenerierung | 8 Modelle, Auflösungsskalierung, Video, Upscaling |
| [B10](#b10-model-recommendations) | Modell-Empfehlungen | Bestes Modell pro Anwendungsfall |
| | **`TEIL V ─ REFERENZ`** | |
| [9](#9-repository-structure) | Repository-Struktur | Dateilayout, Deployment-Pfade |
| [10](#10-troubleshooting) | Fehlerbehebung | Häufige Probleme und Lösungen |
| [11](#11-known-limitations) | Bekannte Einschränkungen | Was kaputt ist, worauf du achten musst |
| [12](#12-software-versions) | Software-Versionen | Fixierte Versionen aller Komponenten |
| [13](#13-references) | Referenzen | Links zu allen Upstream-Projekten und Modellen |
| [A](#appendix-a--openclaw-archive) | OpenClaw-Archiv | Ursprüngliche Architektur, warum sie verworfen wurde |

---

# `PART I` — Hardware & Setup

## 1. Hardware-Überblick

Die AMD BC-250 ist ein Krypto-Mining-Board, das von **ASRock Rack** rund um AMDs Cyan-Skillfish-APU gebaut wurde — Zen-2-CPU (6c/12t) und GFX1013-GPU (24 CUs) mit 16 GB vereinheitlichtem GDDR6-Speicher. Das Cyan-Skillfish-Silizium wird weithin mit derselben Hardware-Familie wie Sonys PS5-APU (Oberon) in Verbindung gebracht, und eine verbreitete Community-Theorie besagt, dass es sich um ausgeschlachtete/gebabbte PS5-Dies handelt, die Sonys Spezifikationen nicht erfüllten. Das ist plausibel, aber von AMD nicht öffentlich bestätigt — behandle es als fundierte Vermutung, nicht als gesicherte Tatsache. Basierend auf Händlerangeboten und Community-Diskussionen wurden diese Boards in Multi-Board-Rack-Mining-Systemen von ASRock Rack eingesetzt. Nach der Außerbetriebnahme der Racks wurden einzelne Boards auf AliExpress verfügbar.

> **GFX1013 vs PS5:** Oberon in der PS5 ist RDNA 2 (GFX10.3, `gfx1030+`). Praktisch verhält sich Cyan Skillfish (`gfx1013`) der BC-250 wie eine Variante aus der GFX10.1-Ära mit weniger CUs als eine vollständige PS5-APU und einer älteren ISA — exakte Vergleiche auf Die-Ebene bleiben ohne offizielle AMD-Dokumentation allerdings spekulativ. Ungewöhnlich für GFX10.1 behält es die Hardware-Raytracing-Erweiterungen (`VK_KHR_ray_tracing_pipeline`, `VK_KHR_ray_query`). Das Community-Label **„RDNA 1.5"** (in diesem Dokument durchgängig verwendet) spiegelt diese hybride Positionierung wider: GFX10.1-Befehlssatz mit Raytracing-Hardware, wie sie eher für RDNA 2 typisch ist. Das ist informelle Kurzschreibweise — keine offizielle AMD-Bezeichnung.

> **Das BIOS ist nicht ab Werk.** Das Board wird mit einem Werks-BIOS für den Rack-Betrieb ausgeliefert, das bereits UEFI-Boot und Lüftersteuerung enthält. Ein von der Community gepatchtes BIOS (aus der [AMD BC-250-Doku](https://elektricm.github.io/amd-bc250-docs/)) schaltet dynamische VRAM-Zuweisung (die 512-MB-Einstellung), benutzerdefinierte VRAM-Aufteilungen und Chipsatz-Konfigurationsmenüs frei.

| Komponente | Details |
|-----------|---------|
| **CPU** | Zen 2 — 6c/12t (laut BIOS 2,0 GHz Basis; die [Community-Doku](https://elektricm.github.io/amd-bc250-docs/) meldet höhere Takte bei manchen Firmware-Versionen) |
| **GPU** | Cyan Skillfish — „RDNA 1.5" (informell), `GFX1013`, 24 CUs (1536 SPs), raytracing-fähig |
| **Speicher** | **16 GB GDDR6 unified** (on-package, 256-Bit-Bus), von CPU/GPU gemeinsam genutzt |
| **VRAM** | 512 MB vom BIOS reservierter Framebuffer (derselbe physische UMA-Pool — siehe Hinweis unten) |
| **GTT** | **16 GiB** (getunt über `ttm.pages_limit=4194304`, Standard 7,4 GiB) |
| **Vulkan gesamt** | **16,5 GiB** nach dem Tuning |
| **Speichermedien** | 475 GB NVMe |
| **OS** | Fedora 43, Kernel 6.18.9, headless |
| **TDP** | 220 W Board (Inferenz: 130–155 W, zwischen Jobs: 55–60 W, echtes Idle ohne Modell: ~35 W) |
| **BIOS** | Community-gepatcht (schaltet dynamische VRAM-Zuweisung, Chipsatz-Menüs frei) — [AMD BC-250-Doku](https://elektricm.github.io/amd-bc250-docs/) |
| **CPU-Governor** | `performance` (Standard-`schedutil` verursacht LLM-Latenzspitzen) |

### Unified Memory ist dein Freund (braucht aber Tuning)

CPU und GPU teilen sich denselben physischen 16-GB-Pool (UMA — Unified Memory Architecture). Die 512 MB „dedizierter Framebuffer", die `mem_info_vram_total` meldet, sind aus dem *selben* physischen Speicher herausgeschnitten — eine BIOS-Reservierung, kein separates Silizium. Der Rest ist als **GTT (Graphics Translation Table)** zugänglich.

> **UMA-Realität:** Bei Unified Memory bedeutet „100 % GPU-Offload", dass die Modellgewichte und der KV-Cache in GTT-gemappten Seiten liegen, auf die die GPU direkt zugreift — es gibt keine PCIe-Kopie. Es ist aber trotzdem derselbe physische RAM, den die CPU nutzt. Ein „Rückfall auf CPU" ist bei UMA nicht so katastrophal wie bei diskreten GPUs (keine Bus-Transfer-Strafe), aber GPU-ALUs sind bei Matrixoperationen schneller als CPU-ALUs.

**Zwei Engpässe mussten in diesem Setup behoben werden:**

1. **GTT-Limit** — der `amdgpu`-Treiber verwendet standardmäßig 50 % des RAM (~7,4 GiB). Der alte Fix war `amdgpu.gttsize=14336` in der Kernel-Cmdline, aber dieser Parameter ist inzwischen zugunsten von `ttm.pages_limit` veraltet ([Kernel-TTM-Doku](https://docs.kernel.org/gpu/drm-mm.html), [Jeff Geerlings Notizen](https://www.jeffgeerling.com/blog/2025/increasing-vram-allocation-on-amd-ai-apus-under-linux/)).
2. **TTM pages_limit** — der TTM-Speichermanager des Kernels begrenzt Zuweisungen unabhängig davon auf ~7,4 GiB. Fix: `ttm.pages_limit=4194304` (16 GiB in 4K-Seiten). **Auf diesem Stack aus Fedora 43 / Kernel 6.18.9 war dies das einzige zusätzlich nötige Tuning.** Andere Kernel oder Distributionen können sich anders verhalten.

> ✅ **GTT-Migration abgeschlossen:** `amdgpu.gttsize` ist veraltet und wurde aus der Kernel-Cmdline dieses Setups entfernt. Allein mit `ttm.pages_limit=4194304` wuchs GTT von 14 auf 16 GiB und das verfügbare Vulkan von 14,0 auf 16,5 GiB. Der veraltete Parameter hat die Zuweisung tatsächlich *begrenzt*.

Nach dem Tuning sieht Vulkan **16,5 GiB** — genug für das **35B-MoE-Primärmodell bei 32K praktisch gefülltem Kontext oder dichte 14B-Modelle bei bis zu 64K gefülltem Kontext (Q4_0 KV), wobei die gesamte getestete Inferenz auf der GPU läuft**. Der 64K-Zuweisungsstandard bleibt bestehen — die meisten Chats nutzen nur einen Bruchteil des Kontextfensters.

---

## 2. Treiber & Compute-Stack

Das `GFX1013` der BC-250 liegt zwischen den unterstützten Treiberstufen. Die BC-250-/Cyan-Skillfish-Unterstützung in Mesa/RADV hat sich schnell entwickelt ([Phoronix-Berichterstattung](https://www.phoronix.com/news/AMD-RADV-PS5-BC-250), [Mesa-RADV-Doku](https://docs.mesa3d.org/drivers/radv.html)) — der folgende Stand spiegelt dieses konkrete Setup wider und kann sich mit neueren Mesa-Versionen ändern.

| Ebene | Status | Hinweise |
|-------|:------:|-------|
| **amdgpu-Kernel-Treiber** | ✅ | Automatisch erkannt, Firmware geladen |
| **Vulkan (RADV/Mesa)** | ✅ | Mesa 25.3.4, Vulkan 1.4.328 |
| **ROCm / HIP** | ❌ | `rocblas_abort()` — GFX1013 nicht in der GPU-Liste |
| **OpenCL (rusticl)** | ⚠️ | In diesem Setup nicht nutzbar (Mesa 25.3.4 / Fedora 43). Community-Berichte deuten auf sich entwickelnde Unterstützung hin. |

**Warum ROCm scheitert:** GFX1013 ist in LLVM als `rocm-amdhsa`-fähig gelistet, aber AMDs ROCm-Userspace (rocBLAS/Tensile) liefert keine GFX1013-Solution-Bibliotheken. In diesem Deployment mit Fedora 43 / Mesa 25.3.4 war **Vulkan der einzige gefundene funktionierende GPU-Compute-Pfad** in dieser Konfiguration, Stand Anfang 2026. OpenCL/rusticl kann in anderen Mesa-Versionen oder Setups funktionieren.

<details>
<summary><b>▸ Was ist mit HSA_OVERRIDE_GFX_VERSION?</b></summary>

Ein verbreiteter Vorschlag für nicht unterstützte AMD-GPUs ist, `HSA_OVERRIDE_GFX_VERSION=10.3.0` zu setzen, um sich als `gfx1030` auszugeben. Das ist **für GFX1013 nicht ratsam**: Die BC-250 hat eine ISA aus der GFX10.1-Ära, während `gfx1030` GFX10.3 ist — die Unterschiede im Befehlssatz riskieren stille Rechenfehler oder Abstürze. Zudem fehlt ROCm auf AMD-APUs (Unified Memory) der Vorteil des Vulkan-Shader-Cache: auf APU-Hardware ist das Vulkan-Backend in llama.cpp beim Kaltstart typischerweise schneller und bei warmen Läufen vergleichbar mit ROCm, weil Vulkan kompilierte Shader auf die Festplatte cached, während ROCm bei jedem Start neu kompiliert. Da Vulkan bereits funktioniert und ROCm die Installation nicht unterstützter Pakete unter Fedora 43 erfordern würde, wurde dieser Weg nicht weiterverfolgt.

</details>

<details>
<summary>▸ Verifikationsbefehle</summary>

```bash
vulkaninfo --summary
# → GPU0: AMD BC-250 (RADV GFX1013), Vulkan 1.4.328, INTEGRATED_GPU

cat /sys/class/drm/card1/device/mem_info_vram_total   # → 536870912 (512 MB)
cat /sys/class/drm/card1/device/mem_info_gtt_total    # → 17179869184 (16 GiB, after TTM tuning — see §3.3)
```

</details>

---

## 3. Ollama + Vulkan Setup

### 3.1 Vulkan installieren und aktivieren

```bash
curl -fsSL https://ollama.com/install.sh | sh

# Enable Vulkan backend for this deployment via OLLAMA_VULKAN=1
sudo mkdir -p /etc/systemd/system/ollama.service.d
cat <<EOF | sudo tee /etc/systemd/system/ollama.service.d/override.conf
[Service]
Environment=OLLAMA_VULKAN=1
Environment=OLLAMA_KEEP_ALIVE=30m
Environment=OLLAMA_MAX_LOADED_MODELS=1
Environment=OLLAMA_FLASH_ATTENTION=1
Environment=OLLAMA_GPU_OVERHEAD=0
Environment=OLLAMA_CONTEXT_LENGTH=65536
Environment=OLLAMA_MAX_QUEUE=4
OOMScoreAdjust=-1000
Environment=OLLAMA_KV_CACHE_TYPE=q4_0
EOF
sudo systemctl daemon-reload && sudo systemctl restart ollama
```

> `OOMScoreAdjust=-1000` schützt Ollama vor dem OOM-Killer — den Modellprozess am Leben zu halten, ist auf einem speicherbeschränkten System die Priorität (siehe §3.4).

> In diesem Deployment schlug die ROCm-Initialisierung beim Start von Ollama fehl; die Runtime lief mit Vulkan weiter.

<details>
<summary><b>▸ Warum Ollama statt llama.cpp direkt zu bauen?</b></summary>

Eine häufige Frage: „Warum nicht llama.cpp lokal mit `-march=native` bauen statt Ollama zu verwenden?"

**Kurze Antwort:** Ollama nutzt bereits AVX2 (über sein mitgeliefertes `libggml-cpu-haswell.so`), und das CPU-Ziel ist ohnehin irrelevant — alle Matrixoperationen laufen auf der Vulkan-GPU. Auf dieser Hardware verifiziert:

| Konfiguration | qwen3:4b gen tok/s | Qwen3.5 MoE 35B-A3B gen tok/s |
|---------------|-------------------:|----------------------:|
| **Ollama 0.18** (Vulkan, 65K ctx, q4_0 KV, FA) | **~74** | **~37,3** |
| **llama-server** (HEAD, gleiche Einstellungen) | **80,7** (+9%) | **65,9** (+77%) |
| llama-bench native, q4_0 KV, FA | 86,2 (kleiner ctx) | 79,2 (kleiner ctx) |
| llama-bench haswell, q4_0 KV, FA | 86,1 (kleiner ctx) | — |
| llama-bench nur CPU (keine GPU) | 14,8 | — |

> 3× reproduziert (llama.cpp-Commits `41361c8`, `6307ec0`). Ollama-Zahlen aus Ollamas eigener eval_duration-Messung. llama-server-Zahlen aus der Wanduhr über 5 Läufe (ohne Warmup-Lauf 1).

**Wichtigste Erkenntnisse:**

- **`-march=native` vs `-march=haswell`: 0,1 % Unterschied** — vernachlässigbar, was darauf hindeutet, dass das CPU-SIMD-Ziel kaum Einfluss hat, wenn die Inferenz auf der Vulkan-GPU läuft.
- **llama.cpp HEAD vs Ollama 0.18: +9 % dicht, +77 % Qwen MoE** — durch verbesserte Vulkan-Shader upstream. Der Qwen-MoE-Gewinn ist besonders groß, was auf erhebliche Shader-Optimierungen für Sparse-Architekturen hindeutet. Ollama wird diese Gewinne mit der nächsten Version übernehmen.
- **Kein Swap-Thrashing** — llama-server mit Qwen3.5 MoE 35B-A3B bei 65K Kontext nutzte 12 GiB RAM mit 1,7 GiB Swap (wie die Baseline). Der frühere Befund „Swap-Thrashing" aus Runde 1 lag am Lauf ohne Flash Attention und q4_0 KV.
- **Praktischer Wert:** Ollama verwaltet Modellladen/-entladen, HTTP-API, systemd-Integration und den Lebenszyklus des KV-Cache. Es durch rohes `llama-server` zu ersetzen, würde bedeuten, all das neu zu implementieren, für Geschwindigkeitsgewinne, die upstream ohnehin kommen. Bestätigt in §4.10b: llama-server b8200 ist bei gefülltem Kontext in der TG 4–18 % schneller, aber der `/v1/chat/completions`-Endpunkt mit `/no_think` stellt die Qualität wieder her (Qwen3-8B 15/15, Llama 13–15/15), während MoE durch das veraltete Template von b8200 begrenzt bleibt (1/15). Der Server reserviert KV vorab (MoE endet bei 16K gegenüber Ollamas 64K).

Die llama-bench-Zahlen, die noch schneller aussehen (79–89 tok/s), verwenden eine **kleine Standard-Kontextzuweisung** (~640 Token gegenüber Ollamas 65K). Größerer Kontext = mehr KV-Cache-Speicher = weniger Bandbreite für die Generierung.

</details>

### 3.2 GTT-Größe anpassen

> ✅ **In diesem Setup nicht mehr nötig.** Der veraltete Parameter `amdgpu.gttsize` wurde aus unserer Kernel-Cmdline entfernt. Allein mit `ttm.pages_limit=4194304` weist GTT 16 GiB zu (mehr als die alten 14 GiB). Prüfen:

```bash
cat /sys/class/drm/card1/device/mem_info_gtt_total  # → 17179869184 (16 GiB)
# If you still have amdgpu.gttsize in cmdline, remove it:
sudo grubby --update-kernel=ALL --remove-args="amdgpu.gttsize=14336"
```

### 3.3 TTM pages_limit anpassen ← *schaltet 14B-Modelle frei*

In diesem Setup war das der entscheidende Fix. Ohne ihn luden 14B-Modelle zwar, erzeugten aber während der Inferenz HTTP 500.

```bash
# Runtime (immediate)
echo 4194304 | sudo tee /sys/module/ttm/parameters/pages_limit
echo 4194304 | sudo tee /sys/module/ttm/parameters/page_pool_size

# Persistent
echo "options ttm pages_limit=4194304 page_pool_size=4194304" | \
  sudo tee /etc/modprobe.d/ttm-gpu-memory.conf
printf "w /sys/module/ttm/parameters/pages_limit - - - - 4194304\n\
w /sys/module/ttm/parameters/page_pool_size - - - - 4194304\n" | \
  sudo tee /etc/tmpfiles.d/gpu-ttm-memory.conf
sudo dracut -f
```

### 3.4 Kontextfenster & KV-Cache — die größte Stolperfalle

Während der Inferenz unterhält das Modell einen KV-Cache (Key-Value) — einen Scratch-Buffer pro Token, der linear mit der Kontextlänge wächst. Auf diesem UMA-System, auf dem CPU und GPU dieselben 16 GB teilen, konkurriert der KV-Cache direkt mit den Modellgewichten um Speicher. Ollama weist den KV-Cache basierend auf dem deklarierten Kontextfenster des Modells zu. Ohne Obergrenze fordern große Modelle mehr KV-Cache an, als die BC-250 bewältigen kann, was zu TTM-Fragmentierung, OOM-Kills oder Deadlocks führt.

**Fix:** Setze `OLLAMA_CONTEXT_LENGTH=65536` im systemd-Override von Ollama (siehe §3.1). Das begrenzt die *Standardzuweisung* auf 64K — die verifizierte Obergrenze, bei der alle Modelle einen vollen Kontext in akzeptabler Zeit verarbeiten können.

**Kritischer Begleit-Fix:** Setze `OLLAMA_KV_CACHE_TYPE=q4_0`. Das quantisiert den KV-Cache auf 4 Bit und reduziert den KV-Speicher um **~4×** gegenüber FP16. Auf dieser Hardware hebt diese eine Einstellung die Kontext-Obergrenze von 16–64K (FP16) auf deutlich größere Zuweisungen — aber siehe den wichtigen Unterschied zwischen *Zuweisung* und *gefülltem Kontext* im erweiterten Benchmark (§4.5).

```bash
# In /etc/systemd/system/ollama.service.d/override.conf:
Environment=OLLAMA_KV_CACHE_TYPE=q4_0
Environment=OLLAMA_CONTEXT_LENGTH=65536
```

**Wie wir auf 65536 kamen:** Begonnen mit FP16-KV bei 40K Kontext — verursachte TTM-Deadlocks. Reduziert auf 24K (Sweet Spot für FP16 bei 14B-Modellen). Der Wechsel zu **Q4_0-KV** schaltete 128K+-Zuweisung für alle Modelle frei, aber das erweiterte Benchmarking (§4.5) zeigte, dass 128K *gefüllter* Kontext in ein Timeout läuft (TTFT >20 min). Die praktische gefüllte Obergrenze liegt bei 96K für das MoE, qwen3.5:9b und phi4-mini; die meisten dichten 8–14B-Modelle enden bei 64K gefüllt. **64K ist der sichere universelle Standard**, bei dem alle Modelle einen vollen Kontext verarbeiten können. Höhere Kontexte funktionieren weiterhin für kurze Prompts (Chat), bei denen nur ein Bruchteil des Fensters gefüllt ist.

### 3.5 Swap — das NVMe-gestützte Sicherheitsnetz

Da das Modell auf einem 16-GB-System 11+ GB belegt, war in diesem Setup Disk-Swap nötig, um Inferenzspitzen zu überleben.

> **Sorge um NVMe-Verschleiß:** Swap ist ein *Sicherheitsnetz*, kein aktives Paging-Ziel. Im Dauerbetrieb liegt die Swap-Nutzung bei ~400 MB (OS-Puffer werden verdrängt, um Platz für Modellgewichte zu schaffen). SMART-Daten nach Monaten im 24/7-Betrieb: **3 % Verschleiß, 25,4 TB insgesamt geschrieben**. Im Dauerbetrieb läuft das Modell im RAM — Swap fängt kurzfristige Spitzen während Modelllade-/Entlade-Übergängen ab. Consumer-NVMe-Laufwerke mit 300–600 TBW Bewertung sollten bei dieser Schreibrate Jahre halten.

```bash
# Create 16 GB swap file (btrfs requires dd, not fallocate)
sudo dd if=/dev/zero of=/swapfile bs=1M count=16384 status=progress
sudo chattr +C /swapfile   # disable btrfs copy-on-write
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon -p 10 /swapfile

# Make permanent
echo '/swapfile none swap sw,pri=10 0 0' | sudo tee -a /etc/fstab
```

**zram deaktivieren/reduzieren** — zram komprimiert Seiten im *physischen* RAM und konkurriert mit dem Modell:

```bash
sudo mkdir -p /etc/systemd/zram-generator.conf.d
echo -e '[zram0]\nzram-size = 2048' | sudo tee /etc/systemd/zram-generator.conf.d/small.conf
# Or disable entirely: zram-size = 0
```

### 3.6 Prüfen

```bash
sudo journalctl -u ollama -n 20 | grep total
# → total="12.3 GiB" available="12.3 GiB"  (GPU detection at startup, before model loading)
free -h
# → Swap: 15Gi total, ~1.4Gi used
```

### 3.7 GUI deaktivieren (spart ~1 GB)

```bash
sudo systemctl set-default multi-user.target && sudo reboot
```

### 3.8 CPU-Governor — auf `performance` festlegen

Der Standard-Governor `schedutil` taktet im Leerlauf herunter und verursacht in diesem Setup beobachtbare Latenzspitzen beim Start der Inferenz. Alle Kerne auf volle Geschwindigkeit festlegen:

```bash
# Runtime (immediate)
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Persistent (systemd-tmpfiles)
echo 'w /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor - - - - performance' | \
  sudo tee /etc/tmpfiles.d/cpu-governor.conf
```

### Speicherlayout nach dem Tuning

**16 GB Unified Memory**

| Bereich | Größe | Hinweise |
|--------|------|-------|
| VRAM-Carveout | 512 MB | Vom BIOS aus dem UMA-Pool reserviert (kein separater Speicher) |
| GTT | **16 GiB** | Getunt über `ttm.pages_limit=4194304` (Standard 7,4 GiB). Veraltetes `amdgpu.gttsize` in diesem Setup entfernt. |
| TTM pages_limit | **16 GiB** | `ttm.pages_limit=4194304` — der primäre Speicher-Tuning-Parameter in diesem Setup |

| Vulkan-Heap | Größe |
|-------------|------|
| Device-local | 8,33 GiB |
| Host-visible | 8,17 GiB |
| **Gesamt** | **16,5 GiB** → 14B-Modelle passen, gesamte getestete Inferenz auf GPU (UMA — derselbe physische Pool) |

> **Hinweis zum UMA-Heap:** Auf diesem Unified-Memory-System meldet Vulkan mehrere Heaps mit insgesamt ~16,5 GiB, aber das sind überlappende logische Sichten auf denselben physischen 16-GB-Speicherpool. Sie dürfen nicht als additiv nutzbare Hardwarekapazität interpretiert werden.

| Verbraucher | Nutzung | Hinweise |
|----------|-------|-------|
| Modellgewichte (qwen3.5-35b-a3b-iq2m) | 10,3 GiB GPU + 0,3 GiB CPU | UD-IQ2_M, 41/41 Schichten auf Vulkan bei 4K ctx (spillt bei höherem ctx — siehe §4.6) |
| KV-Cache (Q4_0 @ 4K) | ~0,4 GiB | Q4_0-KV: ~4× kleiner als FP16. Wächst um ~0,1 GiB pro 1K Token |
| Compute-Graph | ~0,2 GiB | GPU-seitig |
| signal-cli + queue-runner | ~1,0 GiB | System-RAM |
| OS + Dienste | ~0,9 GiB | Headless Fedora 43 |
| NVMe-Swap | 16 GiB (374 MB belegt) | Sicherheitsnetz |
| zram | 0 B (zugewiesen, nicht aktiv) | Gerät existiert, aber disksize=0 |
| **Gesamt geladen** | **~12,3 GiB** (@4K) / **~12,5 GiB** (@16K) | **~4,0–4,2 GiB frei** |

---

## 4. Modelle & Benchmarks

> **Benchmark-Methodik:** Alle Benchmarks unten wurden auf einer einzelnen BC-250-Platine (Fedora 43, Kernel 6.18.9, Mesa 25.3.4 RADV, Ollama 0.20.0) mit **Q4_0-KV-Cache** ausgeführt (KV-Cache auf 4 Bit quantisiert — siehe §4.4). Sechs Messphasen: Performance-Baseline (33 Modelle, einzelner Lauf), statistische Validierung (8 Modelle, je 3 Läufe, CV <1,5 %), Filled-Context-Skalierung (32 versucht, 30 lieferten brauchbare Daten), Qualitätsbewertung (alle Modelle getestet), Kaltstart-TTFT (2 Produktionsmodelle) und Prefill-Skalierung (4 Prompt-Größen pro Modell). Alle Performanzergebnisse verwenden einen **standardisierten Prompt mit ~88 Token** und `num_predict=100` (100 Ausgabe-Token erzeugen). Die Prefill-Spalte spiegelt die Prompt-Verarbeitungsgeschwindigkeit bei warmem Modell wider.
>
> **Zuweisung vs. gefüllter Kontext:** Frühere Benchmarks testeten Kontext-Obergrenzen mit winzigen Prompts und großem `num_ctx` — das misst nur die KV-Cache-*Zuweisung*, nicht die tatsächliche *Nutzung*. Der Filled-Context-Benchmark (§4.5) füllt 80 % von `num_ctx` mit echten Token und prüft `prompt_eval_count`, um stille Kürzung zu erkennen. Dabei zeigte sich, dass Ollama manche Modelle still auf ihr natives Limit begrenzt und dass die TTFT bei gefülltem Kontext bei 128K für jedes getestete Modell 20 Minuten übersteigt. Die Spalte „Filled Ctx" unten spiegelt die verifizierte Obergrenze wider. Die Spalte „Alloc Ctx" zeigt die Zuweisungs-Obergrenze (nützlich für Chat, bei dem nur ein Bruchteil des Kontexts gefüllt ist).

### 4.1 Kompatibilitätstabelle

> Ollama 0.20.0 · Vulkan · RADV Mesa 25.3.4 · 16,5 GiB Vulkan · **Q4_0-KV-Cache**
>
> **Spaltenlegende:** *Params* = Gesamtparameterzahl (35B/3B = 35B gesamt, 3B aktiv bei MoE). *Quant* = Quantisierungsformat der Gewichte. *tok/s* = Ausgabegeschwindigkeit. *Prefill* = Geschwindigkeit der Prompt-Verarbeitung (tok/s). *Alloc Ctx* = maximaler Kontext, der sich erfolgreich *zuweisen* lässt. *Filled Ctx* = maximaler Kontext, verifiziert mit 80 % echten Token. *VRAM @4K* = GPU-Speicher bei 4K-Kontext.

| Modell | Params | Quant | tok/s | Prefill | Alloc Ctx¹ | Filled Ctx² | VRAM @4K | Status |
|-------|:------:|:-----:|:-----:|:-------:|:-------:|:-------:|:--------:|--------|
| **qwen3.5-35b-a3b-iq2m** | **35B/3B** | **UD-IQ2_M** | **38** | **123** | **64K⁷** | **32K⁶** | **12,3 GiB** | **🏆 Fallback >40K — MoE** |
| **qwen3.5:9b** | **9,7B** | **Q4_K_M** | **32** | **146** | **128K** | **96K⁵** | **7,9 GiB** | **🏆 Bester Kontext+Vision** |
| llama3.2:3b | 3,2B | Q4_K_M | **104** | **10479** | **128K** | **64K** | 2,2 GiB | ✅ Schnellstes getestet |
| qwen2.5:3b | 3,1B | Q4_K_M | **102** | **10738** | **128K** | **32K³** | 2,1 GiB | ⚠️ Über 32K gekürzt |
| phi4-mini | 3,8B | Q4_K_M | **88** | **6968** | **128K** | **96K⁵** | 2,5 GiB | ✅ Schnell + leicht |
| gemma3:4b | 4B | Q4_K_M | **76** | **3781** | **128K** | — | 3,8 GiB | ✅ Multimodal |
| qwen3:4b | 4B | Q4_K_M | **74** | **290** | **128K** | — | 2,9 GiB | ✅ Thinking-Modus |
| Qwen3-Coder-30B-A3B | 30,5B/3,3B | UD-IQ2_M | **62** | **2982** | **64K⁷** | **64K** | 10,3 GiB | ✅ Code-fokussiertes MoE |
| Qwen3-30B-A3B (Q2_K) | 30,5B/3B | Q2_K | **60** | **2632** | **256K** | **64K** | 10,7 GiB | ✅ MoE, stark quantisiert |
| qwen2.5:7b | 7,6B | Q4_K_M | **55** | **5830** | **128K** | **32K** | 4,4 GiB | ⚠️ 72 % Ladefehlerquote |
| qwen2.5-coder:7b | 7,6B | Q4_K_M | **55** | **5826** | **128K** | — | 4,4 GiB | ✅ Code-fokussiert |
| llama3.1:8b | 8,0B | Q4_K_M | **51** | **174** | **128K** | — | 4,7 GiB | ✅ Alloc getestet |
| huihui_ai/seed-coder-abliterate | 8,3B | Q4_K_M | **51** | **196** | **128K** | — | 4,8 GiB | ✅ Code-Gen, unzensiert |
| mannix/llama3.1-8b-lexi | 8,0B | Q4_0 | **50** | **959** | **128K** | — | 4,5 GiB | ✅ Unzensiertes 8B |
| granite3.3:8b | 8B | Q4_K_M | **46** | **5762** | **128K** | — | 4,9 GiB | ✅ IBM Granite |
| qwen3-abl-nothink | 8,2B | Q4_K_M | **46** | **166** | **128K** | — | 4,9 GiB | ✅ Abliterated |
| huihui_ai/qwen3-abliterated:8b | 8,2B | Q4_K_M | **46** | **166** | **128K** | — | 4,9 GiB | ✅ Abliterated 8B |
| glm4:9b | 9B | Q4_K_M | **45** | **178** | **128K** | — | 5,1 GiB | ✅ GLM-4 |
| qwen3:8b | 8,2B | Q4_K_M | **44** | **1974** | **128K** | **64K** | 5,1 GiB | ✅ Filled 64K verifiziert |
| qwen3:8b-nothink | 8,2B | Q4_K_M | **43** | **1985** | **128K** | — | 5,1 GiB | ✅ |
| deepseek-r1:8b | 8B | Q4_K_M | **43** | **1824** | **128K** | — | 5,1 GiB | ✅ Reasoning |
| gemma2:9b | 9,2B | Q4_0 | **39** | **3346** | **128K** | **8K³** | 6,9 GiB | ⚠️ Über 8K gekürzt |
| mistral-nemo:12b | 12,2B | Q4_0 | **34** | **140** | **128K** | **64K** | 6,7 GiB | ✅ Filled 64K verifiziert |
| gemma4 | 27B MoE | Q4_0 | **33** | **252** | **256K** | — | 3,0 GiB | ✅ MoE, 31 % GPU⁸ |
| **gemma4-26b-q3** | **26B MoE** | **UD-Q3_K_M** | **39** | **1238** | **48K** | **48K** | **13,5 GiB** | **🏆 Primärer Chat, 100 % GPU⁹** |
| qwen3:8b-q8_0 | 8,2B | Q8_0 | **31** | **196** | **128K** | — | 8,5 GiB | ✅ Qualität Q8 |
| gemma3:12b | 12B | Q4_K_M | **29** | **112** | **128K** | — | 8,7 GiB | ✅ Multimodal 12B |
| deepseek-r1:14b | 14B | Q4_K_M | **29** | **2298** | **128K** | **32K** | 8,5 GiB | ✅ Filled 32K verifiziert |
| phi4:14b | 14,7B | Q4_K_M | **29** | **92** | **128K** | **16K³** | 8,5 GiB | ⚠️ Über 16K gekürzt |
| qwen3-14b-16k | 14,8B | Q4_K_M | **27** | **91** | **128K** | — | 8,7 GiB | ✅ Alloc getestet |
| huihui_ai/qwen3-abliterated:14b | 14,8B | Q4_K_M | **27** | **91** | **128K** | — | 8,7 GiB | ✅ Alloc getestet |
| qwen3:14b | 14,8B | Q4_K_M | **27** | **91** | **128K** | **64K** | 8,9 GiB | ✅ Filled 64K verifiziert (R1) |
| qwen3.5-27b-iq2m | 26,9B | IQ2_M | — | — | — | — | — | ❌ Timeout auf 0.20⁴ |

> ¹ **Alloc Ctx** = maximaler Kontext, bei dem die KV-Cache-*Zuweisung* gelingt (winziger Prompt, großes num_ctx). Das ist, was der frühere Benchmark gemessen hat. Nützlich für Chat mit kurzen Prompts.

> ² **Filled Ctx** = maximaler Kontext, verifiziert mit **tatsächlich zu 80 % mit echten Token gefülltem Kontext** (erweiterter Benchmark). Timeout bei 20 min pro Test. „—" = noch nicht mit gefülltem Kontext getestet. Vollständige Ergebnisse siehe §4.5.

> ⁵ **96K-TTFT-Vorbehalt:** MoE, qwen3.5:9b und phi4-mini liefern bei 96K gefüllt Ausgabe (18,9, 19,6 bzw. 13,2 tok/s), aber die TTFT übersteigt 20 Minuten — für interaktive Nutzung unpraktisch. Die **Produktions-Obergrenze ist 64K** (OLLAMA_CONTEXT_LENGTH=65536). Praktische Empfehlungen siehe B10.

> ³ **Stille Kürzung:** Ollama begrenzt diese Modelle still auf ihr natives Kontextlimit, ohne Fehlermeldung. Der Zuweisungstest besteht immer, aber `prompt_eval_count` zeigt, dass das Modell nur Token bis zu seinem nativen Limit verarbeitet. qwen2.5:3b → 32K nativ, phi4:14b → 16K nativ, gemma2:9b → 8K nativ.

> ⁶ **MoE-64K-Regression (qwen3.5-35b-a3b-iq2m):** Lief in einem ersten Test mit 22,9 tok/s, aber in einem späteren isolierten Retest nur mit 0,7 tok/s (gleiche Konfiguration). Wahrscheinlich durch UMA-Speicherfragmentierung nach langer Laufzeit verursacht. 32K ist die praktische Obergrenze — stabil bei 28,5 tok/s über alle Runden hinweg. Vollständige Analyse siehe B5.2.

> **Alle Modelle außer gemma4 e4b laufen nach dem GTT-Tuning (16 GiB) vollständig auf der GPU** (100 % Offload). Beim Fallback qwen3.5-35b-a3b-iq2m spillen ~0,3 GiB Embeddings auf die CPU, was bei UMA vernachlässigbar ist. Gemma 4 e4b läuft mit 31 % GPU-Offload (siehe ⁸). Das benutzerdefinierte Gemma 4 26B MoE (UD-Q3_K_M, 13,5 GiB) läuft mit 100 % GPU — das größte vollständig ausgelagerte Modell auf der BC-250 (siehe ⁹).

> ⁴ **qwen3.5-27b-iq2m-Regression:** Zuvor funktionsfähig mit 10,5 tok/s auf Ollama 0.18. Läuft auf Ollama 0.20.0 bei 4K-Kontext in ein Timeout — offenbar eine Regression im neuen Vulkan-Backend für dieses stark quantisierte dichte 27B-Modell.

> ⁷ **Alloc-Ctx-Regression auf Ollama 0.20:** qwen3.5-35b-a3b-iq2m und Qwen3-Coder-30B-A3B fielen nach dem Upgrade von 0.18 auf 0.20 von 256K → 64K Zuweisungs-Obergrenze. Das sind stark quantisierte MoE-Modelle. Die Filled-Context-Obergrenze (32K bzw. 64K) bleibt innerhalb des neuen Zuweisungslimits.

> ⁸ **Gemma 4 e4b teilweiser GPU-Offload:** Nur 31 % der Modellgewichte sind auf die GPU ausgelagert (3,0 GiB von ~9,7 GiB). Möglicherweise eine Einschränkung des Vulkan-Backends für die Gemma-4-e4b-Architektur auf GFX1013. Trotz teilweisem GPU-Offload ist die Generierungsgeschwindigkeit (33 tok/s) konkurrenzfähig mit vollständig ausgelagerten 9B-Modellen, was darauf hindeutet, dass die aktiven MoE-Experten in den VRAM passen.

> ⁹ **Gemma 4 26B MoE A4B (benutzerdefiniertes GGUF):** Die 26B-A4B-Variante (128 Experten, 8 aktiv + 1 geteilt, 3,8B aktive Parameter) läuft mit **39,0 tok/s** und **100 % GPU-Offload** (13,5 GiB) unter Verwendung der Unsloth-Quantisierung UD-Q3_K_M (11,6-GiB-Datei). Das ist das größte Modell, das auf der BC-250 erfolgreich vollständig auf der GPU lief. Ollamas offizielles Q4_K_M (18 GB) überschreitet die 16 GB UMA und bringt das System zum Absturz. Die Kontext-Obergrenze ist **48K** (49152 verifiziert bei 33,7 tok/s; 65K läuft nach 5 min in ein Timeout und erschöpft RAM + Swap). Der Prefill erreicht 1238 tok/s bei 4K-Kontext.

> **IQ2_M-Grundfunktionalität verifiziert:** Qualitätsbenchmarks (5 Aufgaben × 3 Läufe) zeigten für das 35B-MoE **14/15 (93 %)** bei Zusammenfassung, JSON-Extraktion, Faktenabruf, Instruktionsbefolgung und Arithmetik — während der 9B-Q4_K_M-Fallback **15/15 (100 %)** erreichte. Die extreme Quantisierung (~2,5 Bit pro Parameter) bricht die Grundfunktionalität bei diesen Aufgaben nicht. Die Benchmark-Aufgaben sind allerdings einfach genug, dass selbst 3B-Modelle 93 % erreichen — sie messen weder Nuancen noch Argumentationstiefe oder Generierungsqualität, wo größere Modelle erwartungsgemäß Vorteile haben. Komplexes mathematisches Reasoning und mehrstufige Logik wurden nicht getestet. Details siehe §4.5a.

### 4.2 Benchmark-Visualisierung

**Generierungsgeschwindigkeit (tok/s) — höher ist besser (Q4_0 KV, alle GPU):**

```
Model                          tok/s   Max Ctx   ██ = 10 tok/s
──────────────────────────────────────────────────────────────────
llama3.2:3b                      104     128K  ██████████▍
qwen2.5:3b                       102     128K  ██████████▏
phi4-mini                         88     128K  ████████▊
gemma3:4b                         76     128K  ███████▋
qwen3:4b                          74     128K  ███████▍
Qwen3-Coder-30B-A3B               62      64K  ██████▏ ← code MoE
Qwen3-30B-A3B (Q2_K)              60     256K  ██████
qwen2.5:7b                        55²    128K  █████▌  ← 72% load failure
qwen2.5-coder:7b                  55     128K  █████▌
llama3.1:8b                       51     128K  █████▏
seed-coder-abl:8b                 51     128K  █████
lexi-8b (uncensored)              50     128K  █████
granite3.3:8b                     46     128K  ████▋
qwen3-abl:8b                      46     128K  ████▋
glm4:9b                           45     128K  ████▌
qwen3:8b                          44     128K  ████▍
deepseek-r1:8b                    43     128K  ████▎
gemma2:9b                         39     128K  ███▉
★ gemma4-26b-q3 (26B MoE)          39      48K  ███▉  ← PRIMARY chat, 100% GPU⁹
★ qwen3.5-35b-a3b-iq2m            38      64K  ███▊  ← FALLBACK >40K (35B/3B)
mistral-nemo:12b                  34     128K  ███▍
gemma4 (27B MoE)                  33     256K  ███▎  ← e4b, 31% GPU⁸
★ qwen3.5:9b                      32     128K  ███▏  ← best ctx + vision
qwen3:8b-q8_0                     31     128K  ███▏  ← quality Q8
gemma3:12b                        29     128K  ██▉
deepseek-r1:14b                   29     128K  ██▉
phi4:14b                          29     128K  ██▉
qwen3-abl:14b                     27     128K  ██▋
qwen3:14b                         27     128K  ██▋
```

> ² qwen2.5:7b-Geschwindigkeit nur aus erfolgreichen Läufen (72 % sporadische Ladefehler; siehe B4).

**Kontext-Obergrenze pro Modell (Q4_0 KV, alle GPU):**

```
Model                      4K  8K  16K  32K  64K  128K  256K
─────────────────────────────────────────────────────────────
qwen2.5:3b                 ✅  ✅   ✅   ✅   ✅    ✅    —
llama3.2:3b                ✅  ✅   ✅   ✅   ✅    ✅    —
phi4-mini                  ✅  ✅   ✅   ✅   ✅    ✅    —
gemma3:4b                  ✅  ✅   ✅   ✅   ✅    ✅    —
qwen3:4b                   ✅  ✅   ✅   ✅   ✅    ✅    —
qwen2.5:7b                 ✅  ✅   ✅   ✅   ✅    ✅    —   ⚠️ 72% load failure
qwen2.5-coder:7b           ✅  ✅   ✅   ✅   ✅    ✅    —
qwen3:8b                   ✅  ✅   ✅   ✅   ✅    ✅    —
qwen3:8b-q8_0              ✅  ✅   ✅   ✅   ✅    ✅    —
qwen3-abl:8b               ✅  ✅   ✅   ✅   ✅    ✅    —
deepseek-r1:8b             ✅  ✅   ✅   ✅   ✅    ✅    —
seed-coder:8b              ✅  ✅   ✅   ✅   ✅    ✅    —
llama3.1:8b                ✅  ✅   ✅   ✅   ✅    ✅    —
lexi-8b                    ✅  ✅   ✅   ✅   ✅    ✅    —
granite3.3:8b              ✅  ✅   ✅   ✅   ✅    ✅    —
glm4:9b                    ✅  ✅   ✅   ✅   ✅    ✅    —
gemma2:9b                  ✅  ✅   ✅   ✅   ✅    ✅    —
★ qwen3.5:9b               ✅  ✅   ✅   ✅   ✅    ✅    —
gemma3:12b                 ✅  ✅   ✅   ✅   ✅    ✅    —
mistral-nemo:12b           ✅  ✅   ✅   ✅   ✅    ✅    —
qwen3:14b                  ✅  ✅   ✅   ✅   ✅    ✅    —
phi4:14b                   ✅  ✅   ✅   ✅   ✅    ✅    —
deepseek-r1:14b            ✅  ✅   ✅   ✅   ✅    ✅    —
★ Qwen3.5 MoE 35B-A3B     ✅  —    ✅   ✅   ✅    ❌    —   ⁷ was 256K on 0.18
Qwen3-Coder-30B-A3B        ✅  —    ✅   ✅   ✅    ❌    —   ⁷ was 256K on 0.18
Qwen3-30B-A3B (Q2_K)       ✅  —    ✅   ✅   ✅    ✅    ✅
gemma4 (27B MoE)           ✅  —    ✅   ✅   ✅    ✅    ✅
★ gemma4-26b-q3 (26B MoE)  ✅  ✅   ✅   ✅   ❌    —    —   ⁹ 48K max, 65K=FAIL
```

> ✅ = funktioniert, 100 % GPU | ❌ = Timeout/Fehler | — = nicht getestet
>
> **Jedes getestete dichte Modell weist 128K zu.** Qwen3-30B-A3B (Q2_K) und gemma4 e4b weisen 256K zu. Das gemma4-26b-q3 (UD-Q3_K_M, 13,5 GiB) erreicht 48K, läuft aber bei 65K in ein Timeout — die großen Modellgewichte lassen nur ein begrenztes KV-Cache-Budget übrig. Zwei MoE-Modelle (35B-A3B, Coder-30B) gingen nach dem Upgrade von Ollama 0.18 auf 0.20 von 256K → 64K zurück (siehe ⁷). Die Filled-Context-Obergrenzen sind niedriger und werden in den Tabellen oben separat gezeigt.

**Grafische Benchmarks** (vollständige Methodik siehe §B):

![Generierungsgeschwindigkeit](images/charts/bench-generation-speed-all.png)

![Prefill-Geschwindigkeit](images/charts/bench-prefill-speed.png)

![Generierung vs Prefill — alle Modelle im Vergleich](images/charts/bench-gen-vs-prefill.png)

> **Anmerkung zum Gemma-4-Prefill-Ausreißer:** Gemma 4 26B erreicht ~1238 tok/s Prefill — weit über allen anderen Modellen im Diagramm. Das spiegelt wahrscheinlich sein ungewöhnliches MoE-Design wider: 128 Experten mit nur 8 aktiven + 1 geteilten pro Token (~3,8B aktiv von 26B gesamt, ~15 % Aktivierung). Während des Prefills (der eher rechengebunden ist) muss der Router möglicherweise nur einen kleinen Bruchteil des Modells pro Token auswerten, was einen viel höheren Durchsatz erlaubt. Die anderen MoE-Modelle hier — Qwen3-Coder-30B (A14B, ~47 % Aktivierung) und Qwen3-30B Q2_K (A3B, aber aggressiv auf ~8 GiB quantisiert) — scheinen weniger von der Sparsity zu profitieren, entweder weil sie einen größeren Expertenanteil aktivieren oder weil ihr kleiner Speicherbedarf den Rechenvorteil bereits reduziert. Das ist allerdings eine plausible Erklärung, keine bestätigte — das tatsächliche Dispatch-Verhalten hängt vom Vulkan-Backend von Ollama ab, das nicht profiliert wurde.

### 4.3 Experimente zum Kontextfenster

> **Historischer Hinweis:** Die folgenden Experimente wurden mit FP16-KV-Cache durchgeführt, bevor Q4_0-KV eingeführt wurde. Mit deploytem Q4_0-KV (siehe §4.4) gelten diese Speicherbeschränkungen nicht mehr — qwen3:14b erreicht jetzt **128K** Kontext ohne Deadlocks. Dieser Abschnitt bleibt erhalten, um das FP16-Verhalten als Referenz zu dokumentieren.

Das Kontextfenster steuert direkt die Größe des KV-Cache, und bei 16 GB Unified Memory zählt jedes Megabyte. Nach v7 (Entfernung von OpenClaw gab ~700 MB frei, GTT getunt — siehe §3.3) wurden alle Kontextgrößen systematisch neu getestet:

**Kontextfenster vs. Speicher (qwen3:14b Q4_K_M, Flash Attention, 16 GB GTT)**

| Kontext | RAM belegt | Frei | Swap | Geschwindigkeit | Status |
|--------:|---------:|-----:|-----:|------:|--------|
| 8192 | ~9,5 GB | 6,5 GB | — | ~27 tok/s | ✅ Sicher |
| 12288 | ~10,3 GB | 5,7 GB | — | ~27 tok/s | ✅ Konservativ |
| 16384 | ~11,1 GB | 4,9 GB | — | ~27 tok/s | ✅ Komfortabel |
| 18432 | ~13,2 GB | 2,7 GB | 0,9 GB | 26,8 tok/s | ✅ Funktioniert |
| 20480 | ~13,7 GB | 2,3 GB | 0,9 GB | 26,8 tok/s | ✅ Funktioniert |
| 22528 | ~14,0 GB | 2,0 GB | 0,9 GB | 26,7 tok/s | ✅ Funktioniert |
| **24576** | **~14,4 GB** | **1,5 GB** | **0,9 GB** | **26,7 tok/s** | **✅ Maximum für qwen3:14b** |
| 26624 | ~14,6 GB | 1,3 GB | 1,0 GB | 23,9 tok/s | ⚠️ 10 % langsamer |
| 28672 | ~14,2 GB | — | 1,7 GB | Timeout | ❌ Deadlocks |
| 32768 | ~15,7 GB | 0,2 GB | 2,1 GB | Timeout | ❌ Deadlocks |
| 40960 | ~16,0 GB | 0 | — | — | 💀 TTM-Fragmentierung¹ |

> **24K ist der Sweet Spot** — volle Geschwindigkeit (~27 tok/s), lässt ~1,5 GB für OS/Dienste bei stabilem Swap von 0,9 GB. 26K funktioniert, aber die Inferenz fällt wegen Swap-Drucks um 10 %. 28K+ führt unter Vulkan zu Deadlocks.
>
> ¹ **Warum 40K scheitert, ist kein reines OOM.** Die Rechnung: 9,3 GB Gewichte + 2 GB KV-Cache + 1 GB OS ≈ 12,3 GB < 16 GB verfügbar. Der Fehler passt zu **TTM-Fragmentierung** — der TTM-Speichermanager des Kernels kann wahrscheinlich keinen zusammenhängenden Block finden, der groß genug für den KV-Cache ist, weil physische Seiten über GPU- und CPU-Verbraucher fragmentiert sind. Das ist ein UMA-spezifisches Problem: bei diskreten GPUs mit dediziertem VRAM überschreitet die Fragmentierung die PCIe-Grenze nicht.

> **Geschichte:** Das ursprüngliche 24K-Experiment führte zu einem Deadlock, weil das OpenClaw-Gateway ~700 MB verbrauchte. Nachdem v7 OpenClaw entfernt und GTT auf 14 GB angehoben hatte, wurde 24K stabil. Flash Attention (`OLLAMA_FLASH_ATTENTION=1`) war in dieser Konfiguration erforderlich — ohne sie passte 24K nicht.

### 4.4 KV-Cache-Quantisierung — die Kontext-Obergrenze durchbrechen

So wie Modellgewichte quantisiert werden können (16 Bit → 4 Bit), um Speicher zu sparen, lässt sich auch der KV-Cache quantisieren. Der KV-Cache speichert den Zwischenzustand der Attention für jedes Token im Kontextfenster — bei FP16 dominiert er den Speicherverbrauch bei großen Kontextgrößen. Die Quantisierung auf Q4_0 (4 Bit) schrumpft den KV-Speicher um ~4× bei vernachlässigbarer Qualitätswirkung auf dieser Hardware.

**Der Q4_0-KV-Cache ist jetzt in Produktion.** Das hob die BC-250 von 16–64K nutzbarem Kontext (FP16) auf **128K+-Zuweisung für alle Modelle**.

| KV-Typ | Kontext-Obergrenze (14B) | Kontext-Obergrenze (Qwen MoE 35B) | KV-Größe @24K | Gen tok/s | Hinweise |
|---------|:---------------------:|:--------------------:|:------------:|:---------:|-------|
| **FP16** (alter Standard) | 24K (40K mit Deadlock) | 16K | ~3,8 GiB | 27,2 | Bisherige Produktion |
| **Q8_0** | 64K+ | 64K+ | ~2,0 GiB | 27,3 | Konservativ |
| **Q4_0** (aktuell) | **128K** | **256K** | **~1,1 GiB** | **27,3** | **← im Einsatz** |

**Skalierung des Q4_0-KV-Cache:** ~45 MiB pro 1K Token (gegenüber ~400 MiB/1K bei FP16). Bei 128K Kontext ist der KV-Cache ~5,8 GiB — passt zusammen mit 8,9 GiB Gewichten des 14B-Modells in den 16,5-GiB-Vulkan-Pool.

**Test der Quantisierungsauswirkung (qwen3:8b):**

| Modell-Quant | KV-Typ | tok/s | Prefill | Max. Ctx | VRAM @4K |
|:-----------:|:-------:|:-----:|:-------:|:-------:|:--------:|
| Q4_K_M | Q4_0 | 43,2 | 158 | 128K | 5,1 GiB |
| Q8_0 | Q4_0 | 30,6 | 184 | 128K | 8,5 GiB |

> Q8_0-Modellgewichte sind 29 % langsamer und brauchen 67 % mehr VRAM, haben aber höhere Präzision. Beide erreichen 128K Kontext mit Q4_0-KV.

<details>
<summary><b>Historisch: FP16-KV-Kontextexperimente (qwen3:14b, vor Q4_0)</b></summary>

Diese früheren Messungen zeigen die FP16-KV-Grenzen, die Q4_0 beseitigt hat:

| Kontext | KV-Typ | Geschwindigkeit | Status |
|--------:|:-------:|------:|--------|
| 24576 | FP16 | 26,7 tok/s | ✅ Maximum für qwen3:14b |
| 28672 | FP16 | Timeout | ❌ Deadlocks |
| 32768 | FP16 | Timeout | ❌ Deadlocks |
| 24576 | Q4_0 | 27,3 tok/s | ✅ |
| 48000 | Q4_0 | 27,3 tok/s | ✅ |
| 128000 | Q4_0 | 27,3 tok/s | ✅ |

</details>

**Die Generierungsgeschwindigkeit sinkt mit zunehmender Kontextfüllung (Q4_0, alle Schichten auf GPU):**

| Token im Kontext | Gen tok/s | Prefill tok/s | Hinweise |
|:-----------------:|:---------:|:-------------:|-------|
| ~100 (leer) | 27,2 | 58 | Referenzwert |
| 3.300 | 24,6 | 113 | Typischer Signal-Chat |
| 10.000 | 20,7 | 70 | Lange Job-Ausgabe |
| 30.000 | **13,4** | 53 | Schwere Dokumentenanalyse |
| 40.960 (max. Füllung) | **~10*** | ~42 | Theoretisch, nahe am KV-Limit |

\* *Geschätzt aus der Degradationskurve. Ein Test bei 41K zeigte 1,2 tok/s, aber das wurde durch teilweises Modell-Offload verursacht (21/41 Schichten auf die CPU gespillt), nicht durch normalen Betrieb.*

```bash
# Production config (in /etc/systemd/system/ollama.service.d/override.conf):
Environment=OLLAMA_KV_CACHE_TYPE=q4_0
Environment=OLLAMA_CONTEXT_LENGTH=65536
# Default 64K — verified filled-context ceiling (see §4.5)
```

### 4.5 Erweiterter Kontext-Benchmark — Verifikation des gefüllten Kontexts

> Frühere Kontext-Obergrenzentests verwendeten winzige Prompts mit großem `num_ctx` — das testet die KV-Cache-*Zuweisung*, nicht die tatsächliche *Nutzung*. Der erweiterte Re-Benchmark füllt den Kontext zu 80 % mit echten Token, prüft, dass `prompt_eval_count` der erwarteten Tokenzahl entspricht, und überwacht die Systemressourcen.

**Methodik:**
- Kontext zu 80 % von `num_ctx` mit wiederholten englischen Textblöcken (~500 Token je Block) gefüllt
- Zwei Phasen pro Kontextgröße: (1) Zuweisungstest (winziger Prompt), (2) Fülltest (80 % echte Token)
- `prompt_eval_count` gegen die erwartete Tokenzahl geprüft, um stille Kürzung zu erkennen
- System-RAM und Swap über `/proc/meminfo` vor/nach jedem Test überwacht
- Timeout: 20 Minuten pro Anfrage. OLLAMA_CONTEXT_LENGTH auf 524288 gesetzt (unbegrenzt)
- Dienste für saubere Messungen gestoppt. Ein Lauf pro Konfiguration.

**Ergebnisse — Generierungsgeschwindigkeit mit gefülltem Kontext (tok/s):**

| Modell | 4K | 8K | 16K | 32K | 64K | 96K | 128K | Hinweise |
|-------|:--:|:--:|:---:|:---:|:---:|:---:|:----:|-------|
| **Qwen3.5 MoE 35B-A3B** | 35,7 | 34,2 | 31,9 | 27,9 | 22,5 | 18,9 | TIMEOUT | Obergrenze bei 96K gefüllt |
| **qwen3.5:9b** | 31,2 | 30,4 | 29,0 | 26,6 | 22,6 | 19,6 | TIMEOUT | Obergrenze bei 96K gefüllt |
| **🏆 gemma4-26b-q3** | 35,2 | 33,3 | 31,1 | 27,7 | TIMEOUT | — | — | Obergrenze bei 48K gefüllt (40K=26,4, 48K=25,0) |
| qwen2.5:3b | 93,6 | 87,9 | 77,8 | 62,0 | **32K³** | **32K³** | **32K³** | Über 32K gekürzt |
| phi4-mini | 72,5 | 61,5 | 46,8 | 31,1 | 18,7 | 13,2 | TIMEOUT | Obergrenze bei 96K gefüllt |
| qwen3:8b | 39,1 | 35,4 | 29,5 | 21,6 | 14,3 | TIMEOUT | — | Obergrenze bei 64K gefüllt |
| qwen3:14b | 24,9 | 23,4 | 20,4 | 15,7 | 11,0 | TIMEOUT | — | Obergrenze bei 64K gefüllt |
| phi4:14b | 25,7 | 23,1 | 19,0 | **16K³** | **16K³** | **16K³** | **16K³** | Über 16K gekürzt |
| mistral-nemo:12b | 31,2 | 28,5 | 24,0 | 18,1 | 12,1 | TIMEOUT | — | Obergrenze bei 64K gefüllt |

> ³ Stille Kürzung: Ollama verarbeitet nur so viele Token, wie das native Kontextlimit des Modells erlaubt, und verwirft den Rest still. Der Zuweisungstest besteht immer.

**Wichtigste Erkenntnisse:**

1. **Stille Kürzung entdeckt:** Ollama begrenzt den Kontext still auf das native Limit des Modells. qwen2.5:3b → 32K, phi4:14b → 16K. Es wird kein Fehler gemeldet — nur `prompt_eval_count` deckt die Begrenzung auf. Der alte Benchmark, der nur die Zuweisung testete, hätte das nie erkannt.

2. **128K Füllung ist auf dieser Hardware unmöglich:** Kein Modell schloss einen gefüllten 128K-Kontext innerhalb von 20 Minuten ab. Die 96K-Füllung des Qwen-MoE (qwen3.5-35b-a3b) dauerte 581 Sekunden (9,7 min TTFT), und die Prefill-Rate sinkt von 234 tok/s (4K) auf 105 tok/s (96K). Bei 128K läge die geschätzte TTFT bei ~17–25 Minuten.

3. **Geschwindigkeit sinkt um 37–63 % von 4K auf 64K gefüllt:** Das Qwen-MoE geht von 35,7 → 22,5 tok/s (37 % Rückgang). Dichte 8B-Modelle fallen um 63 %. Zwischen 4K und 64K verläuft die Degradation grob linear in log(Kontextlänge), was darauf hindeutet, dass die Speicherbandbreite (nicht der quadratische Attention-Rechenaufwand) in diesen Größenordnungen der dominierende Kostenfaktor ist. Der alte Benchmark verdeckte das, weil er den Kontext nicht füllte.

4. **Die praktische Obergrenze liegt bei 32K–64K für interaktive Nutzung:** Bei 32K liegt die TTFT bei 2–3 Minuten (akzeptabel für Batch-Jobs). Bei 64K liegt die TTFT bei 5–12 Minuten. Oberhalb von 64K ist nur Batch-Verarbeitung (kein interaktiver Chat) praktikabel.

5. **OLLAMA_CONTEXT_LENGTH auf 65536 (64K) gesetzt:** Das ist die verifizierte universelle Obergrenze, bei der alle Modelle einen gefüllten Kontext verarbeiten können. Höhere Werte funktionieren weiterhin für Chat mit kurzen Prompts.

6. **Bestätigung durch Re-Benchmark:** Der Mehrfachlauf-Re-Benchmark reproduzierte alle ursprünglichen Kontextskalierungsdaten innerhalb von ±1 tok/s. Qwen MoE bei 64K gefüllt: 22,9 tok/s (initial: 22,5). qwen3:14b bei 32K gefüllt: 16,4 tok/s (initial: 15,7).

### 4.5a Qualität & statistische Validierung

> Folge-Benchmark mit wiederholten Messungen und Qualitätsbewertung.

**Statistische Validierung** — 3 Läufe × 8 Modelle stützen die Zuverlässigkeit einzelner Läufe:

| Modell | Gen-Median | Bereich | CV% |
|-------|:---------:|:-----:|:---:|
| llama3.2:3b | 102,2 | [101,3 – 103,9] | 1,3 % |
| phi4-mini | 86,1 | [85,0 – 87,4] | 1,4 % |
| Qwen3-30B-A3B (Q2_K) | 58,5 | [57,9 – 58,9] | 0,9 % |
| qwen3:8b | 42,8 | [42,8 – 43,0] | 0,3 % |
| qwen3.5-35b-a3b-iq2m (MoE) | 37,5 | [37,3 – 37,6] | 0,4 % |
| mistral-nemo:12b | 34,0 | [33,9 – 34,0] | 0,2 % |
| qwen3.5:9b | 31,7 | [31,7 – 31,9] | 0,4 % |
| qwen3:14b | 26,6 | [26,6 – 26,7] | 0,2 % |

CV <1,5 % bei allen 8 getesteten Modellen. Einzelmessungen sind auf diesem thermisch stabilen UMA-System zuverlässig.

**Qualitätsbewertung** — 5 Aufgaben × 3 Läufe, bewertet durch ein Python-Skript (Keyword-Match, JSON-Parse, Regex):

| Aufgabe | Qwen3.5 MoE 35B-A3B | qwen3.5:9b |
|------|:---:|:---:|
| Zusammenfassung | 3/3 ✅ | 3/3 ✅ |
| JSON-Extraktion | 3/3 ✅ | 3/3 ✅ |
| Faktenabruf | 3/3 ✅ | 3/3 ✅ |
| Instruktionsbefolgung | 2/3 ⚠️ | 3/3 ✅ |
| Arithmetik (17 × 23) | 3/3 ✅ | 3/3 ✅ |
| **Gesamt** | **14/15 (93 %)** | **15/15 (100 %)** |

Der einzige Fehlschlag des MoE war eine Einleitung vor einer nummerierten Liste — die Liste selbst war korrekt. Diese Aufgaben bestätigen die Grundfunktionalität (Textmanipulation, strukturierte Ausgabe, Faktenabruf), sind aber zu einfach, um Modellqualität zu differenzieren — selbst 3B-Modelle erreichen 93 %. Sie testen weder Argumentationstiefe noch Nuancen oder Generierungsqualität, wo größere Modelle echte Vorteile haben sollten.

**Kaltstart-TTFT** — Modell vollständig entladen → erstes Token:

| Modell | Median | Ladezeit |
|-------|:------:|:---------:|
| Qwen3.5 MoE 35B-A3B | **18,0s** | 16,2s (~660 MB/s von NVMe) |
| qwen3.5:9b | **7,0s** | 5,6s (~1,1 GB/s von NVMe) |

Mit `OLLAMA_KEEP_ALIVE=30m` tritt der Kaltstart (18,0s) nur nach 30 Minuten Inaktivität auf. Warme TTFT bei kurzen Prompts: 0,3–1,7s.

### 4.6 Prefill-Benchmarks (Prompt-Evaluierung)

Bei UMA teilen sich Prefill und Generierung die Speicherbandbreite. Prefill ist die Zeit, die das Modell mit dem „Lesen" des Prompts verbringt, bevor es das erste Token erzeugt.

> **Für Embedded-Entwickler:** Stell dir die LLM-Inferenz als zwei Phasen vor — wie ein Bootloader und eine Hauptschleife. **Prefill** ist der „Bootloader": Das Modell verarbeitet den gesamten Eingabe-Prompt in einem Schub (parallel, rechengebunden — wie das DMA-en eines Firmware-Images in den SRAM). **Token-Generierung** ist die „Hauptschleife": Das Modell erzeugt Ausgabe-Token nacheinander, sequenziell (speicherbandbreitengebunden — wie das Polling eines UART mit fester Baudrate). MoE (Mixture of Experts) ist, als hätte man 35 spezialisierte ISRs, aber leitet pro Interrupt nur an 3 davon weiter — man bekommt die Routing-Intelligenz, alle 35 zu kennen, zahlt aber nur die Ausführungskosten von 3. Das ist wahrscheinlich der Grund, warum das 35B-MoE auf dieser Hardware schneller gemessen wurde als das dichte 14B-Modell (Vorbehalte siehe §4.9).

**Prefill-Rate vs. Prompt-Größe — Produktionsmodelle (Q4_0-KV-Cache, warm):**

**qwen3.5-35b-a3b-iq2m (MoE 35B/3B aktiv, UD-IQ2_M):**

| Prompt-Größe | Token | Prefill | Gen tok/s | TTFT (warm) |
|-------------|:------:|--------:|----------:|------------:|
| Winzig | 17 | 53 tok/s | 39,3 | 0,3s |
| Kurz | 42 | 68 tok/s | 39,6 | 0,6s |
| Mittel | 384 | 231 tok/s | 38,5 | 1,7s |
| Lang | 1.179 | 228 tok/s | 38,3 | 5,2s |

**qwen3.5:9b (Q4_K_M, dichtes 9,7B):**

| Prompt-Größe | Token | Prefill | Gen tok/s | TTFT (warm) |
|-------------|:------:|--------:|----------:|------------:|
| Winzig | 17 | 61 tok/s | 33,2 | 0,3s |
| Kurz | 42 | 118 tok/s | 33,0 | 0,4s |
| Mittel | 384 | 229 tok/s | 33,0 | 1,7s |
| Lang | 1.179 | 225 tok/s | 32,5 | 5,2s |

> **Beobachtungen:** Beide Produktionsmodelle konvergierten in diesem Test bei mittleren bis langen Prompts auf ~230 tok/s Prefill — ein beobachtetes Muster, dessen Ursache unklar bleibt (könnte Vulkan-Dispatch-Overhead, Speichercontroller-Bandbreite oder ein anderer Engpass sein; siehe §4.9). Bei winzigen Prompts (<50 Token) dominiert der GPU-Compute-Overhead und der Prefill fällt auf 53–61 tok/s. Die Generierungsrate war in diesem Test über die Prompt-Größen stabil: MoE hielt 38–39 tok/s, 9B hielt 32–33 tok/s. Die TTFT skaliert linear: bei 384 Token ~1,7s, bei 1,2K Token ~5,2s. Für einen echten Signal-Chat (3K System-Prompt + Konversation) erwarte eine TTFT von ~15–20s beim Kaltstart und <2s, wenn das Modell warm ist (Prompt über `OLLAMA_KEEP_ALIVE=30m` gecacht).

<details>
<summary><b>Historisch: qwen3:14b Q4_K_M (früheres Primärmodell, 24K Kontext)</b></summary>

| Prompt-Größe | Token | Prefill | Gen tok/s | TTFT (warm) |
|-------------|:------:|--------:|----------:|------------:|
| Winzig | 86 | 88 tok/s | 27,2 | ~1s |
| Kurz | 353 | 67 tok/s | 27,2 | ~5s |
| Mittel | 1.351 | 128 tok/s | 26,1 | ~11s |
| Lang | 3.354 | 113 tok/s | 24,6 | ~30s |
| XL | 6.686 | 88 tok/s | 22,5 | ~76s |
| Massiv | 10.014 | 70 tok/s | 20,7 | ~143s |

> Die Generierungsrate sinkt mit dem Kontext: 27,2 tok/s bei klein → 20,7 tok/s bei 10K Token.

</details>

**Grafisch: Prefill-Rate und Generierungsrate vs. Prompt-Größe:**

![Prefill- und Generierungsrate vs. Prompt-Größe](images/charts/bench-prefill-vs-prompt-size.png)

**Modell-Landschaft als Bubble-Chart** — Generierungsgeschwindigkeit × Prefill-Geschwindigkeit × max. Kontext (Blasengröße = Kontextfenster, eigene Farbe pro Modell). Einzellauf-Daten; die relativen Positionen sind repräsentativ, aber die absoluten Zahlen können leicht vom Mehrfachlauf-Re-Benchmark abweichen (B2–B3).

![Modell-Landschaft — nummeriert 3D](images/charts/model-landscape-3d.png)

![Modell-Landschaft — Bubble-Chart](images/charts/model-landscape-3d-labeled.png)

### 4.7 Speicherbudget

**qwen3.5-35b-a3b-iq2m · Headless-Server (aus Ollama-Logs)**

| Komponente | Qwen MoE @4K ctx | Qwen MoE @16K ctx | Hinweise |
|-----------|:----------:|:------------:|-------|
| Modellgewichte (GPU) | 10,3 GiB | ~8,2 GiB | 41/41 Schichten auf Vulkan bei 4K; spillt bei höherem ctx auf die CPU |
| Modellgewichte (CPU) | 0,3 GiB | ~0,4 GiB | Gespillte Schichten + Embeddings |
| KV-Cache (GPU) | **1,6 GiB** | **~3,8 GiB** | Aus Ollama-Logs bei jeder ctx-Größe gemessen |
| Compute-Graph | ~0,2 GiB | ~0,2 GiB | GPU-seitig |
| **Ollama gesamt** | **12,3 GiB** | **~12,5 GiB** | Ollama spillt Gewichte dynamisch, um Platz für KV zu schaffen |
| OS + Dienste | ~0,9 GiB | ~0,9 GiB | Headless Fedora 43 |
| **Frei (von 16,5 Vulkan)** | **~4,2 GiB** | **~4,0 GiB** | |
| NVMe-Swap | 16 GiB | | Sicherheitsnetz |

> **Speicherdynamik des Qwen MoE:** Wenn der Kontext wächst, spillt Ollama Gewichtsschichten von der GPU auf die CPU, um insgesamt ~12,5 GiB zu halten. Das Gesamtgewicht von qwen3.5-35b-a3b (11 GB GGUF) ist größer als das von qwen3:14b (9,3 GB), aber pro Token werden nur 3B Parameter aktiviert — nicht ausgewählte Expertenschichten könnten die Strafe relativ zu einem dichten Modell verringern, was aber experimentell nicht isoliert wurde. Bei 24K+ Kontext übersteigt der KV-Cache das, was neben den Gewichten Platz findet, und verursacht OOM oder Timeout.

### 4.8 Modell-Empfehlungen

Das primäre Chat-Modell ist **gemma4-26b-q3** (Gemma 4 26B MoE, UD-Q3_K_M — 26B Gesamtparameter, ~3,8B aktiv pro Token, 39 tok/s, 48K verifizierter gefüllter Kontext, 100 % Qualität). Das ist das größte Modell, das auf der BC-250 mit 100 % GPU-Offload läuft (13,5 GiB). Es erreicht den höchsten Prefill-Durchsatz aller vollständig ausgelagerten Modelle (1238 tok/s bei 4K) — wahrscheinlich weil seine 128-Experten-MoE-Architektur während der rechengebundenen Prefill-Phase nur ~15 % der Gewichte pro Token aktiviert. Filled-Context in allen Größen von 4K bis 48K ohne Kürzung verifiziert: 35,2 tok/s bei 4K → 25,0 tok/s bei 48K (−29 % Degradation). Der Prefill bleibt selbst bei 48K stark (148 tok/s), die TTFT erreicht allerdings 3,2 min. Der Kontext ist auf 48K begrenzt (65K läuft in ein Timeout), und der VRAM-Spielraum ist knapp. Es wird außerdem von allen 25+ automatisierten LLM-Skripten und Scrapern genutzt (typische Prompt-Größen 2–14K Token, deutlich innerhalb der 48K-Obergrenze) — dasselbe Modell wie beim Chat-Bot zu verwenden, vermeidet den Modellwechsel-Overhead von Ollama.

Das Fallback-Modell ist **qwen3.5-35b-a3b-iq2m** (MoE — 35B Gesamtparameter, 3B aktiv pro Token, 37,5 tok/s, 32K praktischer gefüllter Kontext, 93 % Qualität) — genutzt, wenn Prompts 40K Token überschreiten, wo die 48K-Obergrenze von gemma4 zu wenig Spielraum lässt. Gewählt für die größte Wissenskapazität, die in 16 GB UMA passt, bei praktikabler Geschwindigkeit, wahrscheinlich profitierend davon, dass auf dieser skalaren GPU nur 3B Parameter pro Token aktiviert werden (Vorbehalte siehe §4.9). 64K gefüllter Kontext wurde erreicht (22,9 tok/s), zeigte aber bei einem späteren Retest nach langer Laufzeit eine schwere Regression (0,7 tok/s — wahrscheinlich UMA-Speicherfragmentierung; siehe B5.2). Für Vision- und Multimodal-Aufgaben bietet **qwen3.5:9b** (dichtes 9B, 31,7 tok/s, 64K, 100 %) natives Bildverständnis. Für die schnellste Inferenz ist **phi4-mini** (dichtes 3,8B, 86,1 tok/s, 64K, 93 %) das schnellste Modell, das alle grundlegenden Qualitätsprüfungen besteht.

Alle tok/s-Angaben sind Mediane aus Phase 2 (3 Läufe; B3), außer gemma4-26b-q3 (gemessen über den Ollama-Vergleich in §4.9, nicht in Phase 2). Die Obergrenzen für gefüllten Kontext sind mit 80 % Echt-Token-Füllung und Erkennung stiller Kürzung über `prompt_eval_count` verifiziert (B5). Qualitätswerte sind 5 Aufgaben × 3 Läufe mit deterministischer Bewertung (B4).

Die vollständige Empfehlungstabelle — einschließlich Reasoning-, Batch-, geschwindigkeitskritischen und Bildgenerierungs-Empfehlungen — findest du in [B10. Modell-Empfehlungen](#b10-model-recommendations).

**Produktionskonfiguration mit drei Modellen:** `gemma4-26b-q3` als primäres Chat-Modell (≤40K Token, 49152 ctx) mit `qwen3.5-35b-a3b-iq2m` als Fallback für Prompts >40K Token (65536 ctx). Für Vision auf `qwen3.5:9b` wechseln. Alle verwenden `OLLAMA_KV_CACHE_TYPE=q4_0`.

```bash
# Primary chat model (26B MoE, 100% GPU, 48K verified filled ctx) — custom GGUF via Modelfile
ollama create gemma4-26b-q3 -f Modelfile-gemma4-26b-q3

# Fallback model (35B MoE, >40K tokens) — custom GGUF via Modelfile
ollama create qwen3.5-35b-a3b-iq2m -f Modelfile-qwen35-35b-a3b

# Vision model (dense 9B, official Ollama)
ollama pull qwen3.5:9b
```

> **Warum kein größeres MoE?** Alle 35B Parameter müssen im Speicher liegen, obwohl pro Token nur 3B aktiviert werden — der Router entscheidet zur Laufzeit, welche Experten-Subnetze feuern. Bei IQ2_M (~2,5 Bit/Parameter) sind 35B = 11 GB GGUF. Das nächstgrößere MoE — Qwen3-235B-A22B — wäre bei IQ2_M ~44 GB (2,7× zu groß). Unter IQ2_M zu gehen (z. B. IQ1_S bei ~1,5 Bit) verursachte im Test schwere Qualitätseinbußen.

### 4.9 Grenzen der Benchmarks

Die Benchmark-Kampagne misst diese konkrete BC-250-Platine unter einem Software-Stack. Es gelten folgende Einschränkungen:

- **Die Qualitätsabdeckung ist teilweise.** 32 Modelle versucht, 31 lieferten brauchbare Ergebnisse. qwen2.5:7b erreichte 20 % (verfälscht durch den 72-%-Ladefehler; nur der Faktenabruf besteht). qwen3.5-27b-iq2m erreichte 0 % (alle 15 Aufgaben in Timeout). Zwei Modelle schnitten niedrig ab, weil `think:false` nicht beachtet wurde — Thinking-Token verbrauchten das Ausgabebudget.
- **Die Filled-Context-Abdeckung ist teilweise.** 32 Modelle bei 4K–64K mit 80 % Echt-Token-Füllung versucht. 25 erreichen 64K, 5 haben niedrigere native Obergrenzen (32K oder 16K), 1 ist defekt (qwen2.5-coder:7b, pec=0), 1 zu groß zum Laden (qwen3.5-27b-iq2m). Alle 32 wurden getestet; nicht alle lieferten brauchbare Daten.
- **Die Langkontext-Qualität ist im Umfang begrenzt.** Getestet an 4 Produktionsmodellen bei 16K und 32K. Eingebetteter Faktenabruf: 24/24 bestanden. Multi-Hop-Reasoning: 8/32 bestanden. Langstrecken-Synthese: 31/32 bestanden. Nicht bei 64K getestet, nicht an Nicht-Produktionsmodellen getestet.
- **Overhead durch Reasoning-/Thinking-Token nicht gebenchmarkt.** Mehrere Modelle unterstützen einen „Think-Modus" (erweiterte Gedankenkette vor der Antwort), aber kein eigener Benchmark vergleicht Geschwindigkeit mit/ohne Thinking oder misst die Generierungsrate von Thinking-Token. Die wichtigste diesbezügliche Beobachtung: Zwei Modelle schnitten in den Qualitätstests niedrig ab, weil `think:false` nicht beachtet wurde — Thinking-Token verbrauchten das Ausgabebudget. Ein eigener Reasoning-Benchmark würde helfen, die praktische Durchsatzwirkung von Thinking-Token auf dieser Hardware zu quantifizieren.
- **Das Ollama-Backend hinkt hinterher.** Wie in §4.10 dokumentiert, bündelt Ollama ein llama.cpp-Vulkan-Backend, das dem Upstream-HEAD hinterherhinkt. Der Bau von llama.cpp aus HEAD ergibt **+45 % Generierungsgeschwindigkeit beim Qwen MoE bei 4K-Kontext** und **+7 % bei dichten Modellen** (gemessen gegen Ollama 0.18; bei 0.20 wahrscheinlich ähnlich, da die Generierungsgeschwindigkeiten unverändert sind). Die Qwen-MoE-spezifische Lücke deutet darauf hin, dass neuere Vulkan-Shader-Optimierungen noch nicht in Ollamas mitgelieferter Kopie enthalten sind. Neuere llama.cpp-Versionen (b8400+) bringen das System bei 32K-Kontext allerdings zum Absturz, weil der Vulkan-Speicherverbrauch steigt — die Geschwindigkeitsoptimierungen, die die TG etwa verdoppelten, erhöhten auch den Speicherbedarf über das 16-GB-UMA-Limit. Ältere Versionen (b8200) bewältigen den vollen Bereich bis 64K und sind bei großen Kontexten 10–58 % schneller als Ollama, bei 4K aber ~45 % langsamer. Den vollständigen Versionsvergleich siehe §4.10/§4.10a. Alle tok/s-Zahlen in diesem Dokument sind Ollama-Messungen — das tatsächliche Hardwarepotenzial variiert je nach llama.cpp-Version und Kontextgröße.
- **Die Modellunterstützung von llama.cpp b8200 ist begrenzt.** Der b8200-Build stammt aus der Zeit vor der Architekturunterstützung für die Modellfamilien gemma3, gemma4 und qwen3.5. Von den 8 getesteten repräsentativen Modellen ließen sich 3 gar nicht laden. Qualitäts-, Vision-, Kaltstart- und Filled-Context-Tests mit echtem Text sind Ollama-only und lassen sich mit llama-bench (das rohe PP/TG-Geschwindigkeit misst, nicht Chat-Qualität oder API-Verhalten) nicht direkt reproduzieren.

### 4.10 Ollama vs. Upstream-llama.cpp — Analyse des Vulkan-Overheads

Es wurde ein kontrollierter Vergleich zwischen Ollama 0.18.0 und Upstream-llama.cpp HEAD (Commit `6b949d1`) durchgeführt, auf dem Gerät aus dem Quellcode gebaut mit `-DGGML_VULKAN=ON`. Alle Tests nach frischem Neustart mit deaktivierten Diensten, Caches zwischen den Tests geleert, OOM-Schutz aktiviert (`oom_score_adj=-1000`). *Hinweis: Dieser Vergleich stammt aus der Zeit vor dem Upgrade auf Ollama 0.20. Der 0.20-Re-Benchmark (§4.1) zeigt unveränderte Generierungsgeschwindigkeiten gegenüber 0.18 (±0,1 % im Mittel), sodass die Overhead-Lücke wahrscheinlich fortbesteht.* Gemma 4 wurde separat mit llama.cpp HEAD `b7ad48e` getestet (Gemma-4-Architekturunterstützung in #21406 hinzugefügt).

**Update:** Der 32K-Absturz scheint **versionsspezifisch** und keine inhärente Einschränkung zu sein. Tests mit llama.cpp b8200 (`541bf37`) zeigten, dass 32K-Kontext ohne Absturz funktioniert — das System bleibt mit ~300 MiB frei stabil. Zwischen b8200 und b8400 (~85 Commits) verdoppelten Vulkan-Backend-Optimierungen die 4K-Generierungsgeschwindigkeit etwa (43→78 tok/s), erhöhten aber den Speicherverbrauch so weit, dass bei 32K die 16 GB UMA überschritten werden. Das scheint ein Kompromiss zwischen Geschwindigkeit und Speicher zu sein, kein inhärenter Ollama-Vorteil.

**Methodik:** llama-bench mit `-r 1 -fa 1 -ctk q4_0 -ctv q4_0 -ngl 99` (eine Wiederholung, Flash Attention, quantisierter KV-Cache). Ollama mit passenden Einstellungen: `OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q4_0 OLLAMA_CONTEXT_LENGTH=65536`. Dieselben Modelldateien (Hardlinks auf Ollama-Blobs). Frischer Neustart, keine anderen Prozesse.

**Generierungsgeschwindigkeit (tok/s):**

| Modell | Kontext | llama.cpp TG | Ollama TG | Overhead |
|-------|--------:|-------------:|----------:|---------:|
| Qwen3 MoE 30B-A3B IQ2_M (10,1 GB) | 4K | **84,3** | 58,3 | 1,45× |
| Qwen3 MoE 30B-A3B IQ2_M | 16K | **84,7** | 49,0 | 1,73× |
| Qwen3 MoE 30B-A3B IQ2_M | 32K | ☠ Absturz† | 39,2 | — |
| Qwen3 MoE 30B-A3B IQ2_M | 64K | ☠ Absturz† | 28,7 | — |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 4K | **43,0** | 58,3 | 0,74× |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 32K | **43,0** | 39,2 | **1,10×** |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 64K | **43,0** | 28,7 | **1,50×** |
| DeepSeek-R1 14B Q4_K_M (8,4 GB) | 4K | **29,0** | 27,2 | 1,07× |
| DeepSeek-R1 14B | 16K | **29,0** | — | — |
| DeepSeek-R1 14B | 32K | ☠ Absturz† | 20,9 | — |
| Gemma 4 26B Q3_K_M (11,6 GiB) | 4K | 0,07†† | **39,0** | 0,002× |

† Mit llama.cpp HEAD (b8400+) — der 32K-Absturz ist versionsspezifisch. Siehe die b8200-Zeilen und den Update-Hinweis oben.

†† Der Vulkan-GPU-Offload scheint nicht zu funktionieren — llama.cpp liefert 0,07 tok/s TG gegenüber 11,4 tok/s nur auf der CPU (ngl=0). Siehe Befund 6 unten.

**Geschwindigkeit der Prompt-Verarbeitung (tok/s):**

| Modell | Kontext | llama.cpp PP | Ollama PP | Verhältnis |
|-------|--------:|-------------:|----------:|------:|
| Qwen3 MoE 30B-A3B IQ2_M | 4K | 285,0 | **316,4** | 0,90× |
| Qwen3 MoE 30B-A3B IQ2_M | 16K | 152,8 | **228,1** | 0,67× |
| Qwen3 MoE 30B-A3B IQ2_M | 32K | ☠ Absturz† | **157,4** | — |
| Qwen3 MoE 30B-A3B IQ2_M | 64K | ☠ Absturz† | **96,8** | — |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 4K | 306,6 | **316,4** | 0,97× |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 32K | **206,9** | 157,4 | **1,31×** |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 64K | **152,5** | 96,8 | **1,58×** |
| DeepSeek-R1 14B | 4K | **133,9** | 127,5 | 1,05× |
| DeepSeek-R1 14B | 16K | **82,6** | — | — |
| DeepSeek-R1 14B | 32K | ☠ Absturz† | **83,2** | — |
| Gemma 4 26B Q3_K_M | 4K | 1,15†† | **1238** | 0,001× |

**Wichtigste Erkenntnisse:**

| # | Befund | Zusammenfassung |
|:-:|---------|--------|
| 1 | TG-Overhead | b8200: 1–17 % schneller als Ollama. HEAD: 45–73 % schneller (MoE), stürzt aber bei 32K ab |
| 2 | PP-Overhead | Ollama 7–32 % schneller beim Prefill (4K–16K) |
| 3 | Großer Kontext | b8200 bewältigt die vollen 64K; HEAD stürzt bei 32K ab (Kompromiss Geschwindigkeit vs. Speicher) |
| 4 | TG vs. Kontext | llama-bench: <0,3 % TG-Änderung von 128–64K. Ollama: ~51 % Degradation |
| 5 | 64K-Regression | Frischer Neustart: 28,7 tok/s bei 64K (gegenüber 0,7 auf einem gealterten System) |
| 6 | Gemma 4 | llama.cpp Vulkan defekt (0,07 tok/s). Funktioniert nur über Ollama (39 tok/s) |

![llama.cpp vs Ollama — Generierungsgeschwindigkeit](images/charts/bench-llamacpp-vs-ollama.png)

<details><summary><b>Detaillierte Befunde (zum Aufklappen klicken)</b></summary>

1. **Der Generierungs-Overhead ist modell- und versionsabhängig.** HEAD: Qwen MoE 1,45–1,73× (wachsend mit dem Kontext), dicht nur 1,07×. b8200: 1–17 % schneller über 6 Modelle, größere Lücke bei kleineren/schnelleren Modellen (17 % für qwen3:4b vs. 1 % für deepseek-r1:14b). Drei Architekturen (gemma3, gemma4, qwen3.5) lassen sich auf b8200 nicht laden. Das Muster deutet auf feste Vulkan-Dispatch-Kosten hin.

2. **Prompt-Verarbeitung: Ollama ist manchmal schneller.** Bei 4K–16K ist Ollamas PP für Qwen MoE 7–32 % schneller, was auf eine andere Batch-Planung oder Prompt-Caching hindeutet.

3. **32K–64K Kontext: versionsabhängig.** HEAD (b8400+) stürzt bei 32K ab. b8200 bewältigt den vollen Bereich bis 64K: 10–31 % schneller als Ollama bei 32K, ~50 % schneller bei 64K. Die ~85 Commits zwischen b8200 und b8400 verdoppelten die 4K-Geschwindigkeit etwa, drückten den Speicher aber über die 16 GB UMA. Den vollständigen Sweep siehe 4.10a.

4. **llama-bench-TG zeigt minimale Kontextabhängigkeit.** b8200: 42,9–43,0 tok/s von 128 bis 64K Token (Varianz <0,3 %). Dichte Modelle bestätigen das: llama3.2:3b und qwen3:8b zeigen <0,2 % TG-Änderung bei 32K. Ollama degradiert über denselben Bereich um ~51 % (58 auf 29 tok/s), wahrscheinlich weil es unabhängig von der tatsächlichen Nutzung 65K KV-Slots vorab zuweist.

5. **Die 64K-Regression nach frischem Neustart ist aufgelöst.** 28,7 tok/s bei 64K (gegenüber 0,7 auf einem gealterten System). Wahrscheinlich UMA-Speicherfragmentierung, kein Softwarefehler.

6. **Gemma 4 MoE: llama.cpp Vulkan auf GFX1013 nicht funktionsfähig.** 0,07 tok/s TG mit ngl=99 gegenüber 11,4 tok/s nur CPU (ngl=0). Ollama erreicht 39 tok/s über seine mitgelieferten Shader. Gemma 4 ist auf dieser Hardware vorerst Ollama-only.

</details>

**Reproduzierbarkeit:** 3 frische Neustarts, TG-Varianz <1 %, PP-Varianz bis zu 12 % (Vulkan-Shader-Kompilierung). 32K-Abstürze deterministisch mit b8400+, aber nicht auf b8200.

### 4.10a Umfassender b8200-Benchmark — Kontextskalierung und Grenzen

Es wurde ein vollständiger Kontext-Sweep mit llama.cpp b8200 (`541bf37`) durchgeführt, um das ältere Vulkan-Backend über den gesamten Kontextbereich zu charakterisieren. Alle Tests: einzelner Lauf, Flash Attention, Q4_0-KV-Cache, vollständiger GPU-Offload, gestoppte Dienste, frischer Start.

> **Warum llama-bench und nicht die Ollama-API?** Ollama bündelt sein eigenes llama.cpp-Binary — es gibt keinen einfachen Weg, es gegen b8200 zu tauschen. Diese Benchmarks verwenden llama-bench direkt auf denselben GGUF-Modelldateien (hardgelinkt auf Ollamas Blob-Store). llama-bench ist nicht synthetisch: `pp65536` verarbeitet 65.536 echte Token durch den vollständigen Forward-Pass des Modells. Der wesentliche Unterschied zu Ollamas Filled-Context-Tests (§4.5) liegt wahrscheinlich im Speichermanagement: llama-bench weist den KV-Cache pro Test bedarfsgerecht zu, während Ollama offenbar das volle 65K-Slot-KV-Fenster unabhängig von der tatsächlichen Prompt-Größe vorab zuweist. Das könnte erklären, warum llama-bench-TG eine vernachlässigbare Kontextabhängigkeit zeigt (42,9 tok/s bei allen getesteten Größen), während Ollama-TG von 58 auf 29 tok/s degradiert — wenn Ollama die Speicherbandbreitenkosten von 65K KV-Slots auch bei 4K-Kontext zahlt.

**Kontext-Sweep — Qwen3.5 MoE 35B-A3B IQ2_M (10,6 GiB):**

| Kontext | PP (tok/s) | TG (tok/s) | Freier RAM | Zeit |
|--------:|-----------:|-----------:|---------:|-----:|
| 128 | 183,9 | 42,9 | 10 GiB | 21s |
| 256 | 263,7 | 42,9 | 10 GiB | 22s |
| 512 | 325,8 | 42,9 | 11 GiB | 23s |
| 1K | 326,0 | 42,9 | 11 GiB | 26s |
| 2K | 315,7 | 42,9 | 11 GiB | 33s |
| 4K | 306,6 | 42,9 | 11 GiB | 47s |
| 8K | 286,6 | 43,0 | 11 GiB | 77s |
| 16K | 253,8 | 43,0 | 11 GiB | 149s |
| 32K | 206,9 | 43,0 | ~300 MiB | ~2h |
| **48K** | **175,5** | **43,0** | **~200 MiB** | ~3h |
| **64K** | **152,5** | **43,0** | **~190 MiB** | ~4h |
| 80K | ☠ OOM-Absturz | — | — | System-Freeze |

![b8200-Kontext-Sweep](images/charts/bench-b8200-context-sweep.png)

**Wichtigste Beobachtungen:**

| # | Beobachtung | Daten |
|:-:|-------------|------|
| 1 | TG kontextinvariant | 42,9–43,0 tok/s von 128→64K (Varianz <0,3 %) |
| 2 | PP-Peak bei 512–1K | 326 tok/s Peak → 152 bei 64K (−53 %), linear in log(ctx) |
| 3 | 64K = praktische Obergrenze | 80K → OOM-Absturz. Bei 64K: ~190 MiB frei von 14,3 GiB |
| 4 | Kompromiss Geschwindigkeit/Speicher | b8200: langsam, aber stabil bis 64K. HEAD: 2× schneller, stürzt aber bei 32K ab |

**1. TG ist kontextinvariant** — 42,9–43,0 tok/s über alle getesteten Größen, 128 bis 64K. Ollama zeigt über denselben Bereich ~51 % TG-Degradation (58→29 tok/s, gemessen mit 80 % Echt-Token-Füllung in §4.5). Die wahrscheinliche Ursache: llama-bench weist den KV-Cache pro Test zu, während Ollama das volle 65K-Fenster vorab zuweist. Bei 64K nutzen beide ähnliche KV-Cache-Größen, dennoch ist b8200 noch ~50 % schneller (43 vs. 29 tok/s) — was darauf hindeutet, dass Ollamas Overhead nicht allein mit der Zuweisung zusammenhängt.

**2. PP erreicht seinen Peak bei 512–1K Token** (~326 tok/s) und sinkt dann, wenn die Speicherbandbreite zum Engpass wird. PP fällt um 53 % vom Peak auf 64K (326→152 tok/s). Die Kurve ist annähernd linear in log(Kontext).

**3. 64K ist die praktische Obergrenze.** 80K bringt das System zum Absturz (OOM, kompletter Freeze). Bei 64K: ~190 MiB frei — kein Spielraum für die zusätzlichen ~0,7 GiB KV-Cache von 80K. b8200 bei 64K ist bei PP und TG jeweils ~50 % schneller als Ollama.

**4. Kompromiss Geschwindigkeit vs. Speicher:**

| Version | TG @4K | TG @32K | Max. Kontext | PP @4K |
|---------|-------:|--------:|:-----------:|-------:|
| b8200 (5. März) | 43 | 43 | **64K** | 326 |
| HEAD (4. Apr.) | 78 | ☠ Absturz | 16K | 379 |
| Ollama 0.18 | 58 | 39 | 64K | 316 |

b8200 ist die einzige getestete llama.cpp-Version, die große Kontexte auf dieser Hardware bewältigt, bei kleinen Kontexten aber ~45 % langsamer als HEAD.

![Versionsvergleich](images/charts/bench-b8200-version-comparison.png)

![Kompromiss Geschwindigkeit/Speicher](images/charts/bench-b8200-speed-memory-tradeoff.png)

**KV-Cache-Quantisierung — kein Geschwindigkeitseinfluss bei b8200:**

| KV-Typ | PP @512 | TG @128 | PP @32K | TG @32K |
|---------|--------:|--------:|--------:|--------:|
| Q4_0 | 325,8 | 42,9 | 206,9 | 43,0 |
| Q8_0 | 326,7 | 43,0 | **225,2** | 42,9 |
| F16 | 327,4 | 43,2 | — | — |

Q8_0 ist bei 32K etwas *schneller* als Q4_0 (225 vs. 207 PP) — der Dequantisierungs-Overhead von Q4_0 übersteigt die Speichereinsparung. Alle drei KV-Typen liefern identische TG. F16 wurde bei 32K nicht getestet (würde wegen des 4× größeren KV-Cache wahrscheinlich OOM verursachen). **Flash Attention ist Pflicht** — Q4_0-KV kann ohne aktivierte FA keinen Kontext erstellen.

![KV-Vergleich](images/charts/bench-b8200-kv-comparison.png)

**Weitere Befunde:**

- **Nur CPU (ngl=0):** TG=6,1 tok/s — die GPU liefert 7× Beschleunigung.
- **Flash Attention:** Kein messbarer Geschwindigkeitsunterschied in diesem Test (42,9 tok/s mit und ohne FA bei f16-KV). FA ist für die Unterstützung quantisierter KV-Caches erforderlich.
- **Gemma 4:** Lässt sich auf b8200 nicht laden — die Architekturunterstützung kam später (nach #21406).

**Multi-Modell-Vergleich mit b8200 — Ollama vs. llama-bench bei 4K-Kontext:**

Um zu prüfen, ob sich das b8200-Overheadmuster über das Qwen-MoE hinaus verallgemeinern lässt, wurde dieselbe llama-bench-Konfiguration an mehreren weiteren Modellen getestet. Drei Architekturen (gemma3, gemma4, qwen3.5) ließen sich auf b8200 nicht laden — ihr GGUF-Format erfordert Architekturunterstützung, die nach dem Build-Datum von b8200 hinzugefügt wurde.

| Modell | Größe | Ollama TG | b8200 TG | Verhältnis | Hinweise |
|-------|-----:|----------:|---------:|------:|-------|
| llama3.2:3b | 1,9 GiB | 103,8 | 109,5 | 1,05× | Dicht, schnellstes Modell |
| qwen3:4b | 2,3 GiB | 73,6 | 86,4 | 1,17× | Dicht |
| qwen3:8b | 4,9 GiB | 43,1 | 48,3 | 1,12× | Dicht |
| deepseek-r1:8b | 4,9 GiB | 43,2 | 48,4 | 1,12× | Dicht (DeepSeek-R1-Distill) |
| deepseek-r1:14b | 8,4 GiB | 29,0 | 29,2 | 1,01× | Dicht |
| Qwen3.5 MoE 35B-A3B | 10,6 GiB | 37,5 | 42,9 | 1,14× | MoE (aus dem Kontext-Sweep) |
| gemma3:4b | 3,2 GiB | — | — | — | Architektur in b8200 nicht unterstützt |
| qwen3.5:9b | 6,2 GiB | — | — | — | Architektur in b8200 nicht unterstützt |
| gemma3:12b | 7,6 GiB | — | — | — | Architektur in b8200 nicht unterstützt |

b8200 ist 1–17 % schneller als Ollama bei Modellen, die es laden kann. Das Muster — größere Lücke bei kleineren/schnelleren Modellen (17 % für 4B vs. 1 % für 14B) — deutet auf feste Vulkan-Dispatch-Kosten hin. Ollama-TG-Werte aus §4.1 unter vergleichbaren Bedingungen (frischer Start, 4K, einzelner Lauf).

**Kontextskalierung — dichte Modelle bei 32K (b8200):**

| Modell | TG @4K | TG @32K | Änderung | PP @4K | PP @32K |
|-------|-------:|--------:|-------:|-------:|--------:|
| llama3.2:3b (1,9 GiB) | 109,5 | 109,4 | −0,1 % | 702,0 | 201,2 |
| qwen3:8b (4,9 GiB) | 48,3 | 48,4 | +0,1 % | 290,4 | 99,8 |
| deepseek-r1:14b (8,4 GiB) | 29,2 | — | OOM | 154,9 | — |

Die kontextinvariante TG gilt auch für dichte Modelle: <0,2 % TG-Änderung zwischen 4K und 32K. PP degradiert wie erwartet (Rückgang um 66–71 %). deepseek-r1:14b (8,4 GiB) konnte 32K nicht abschließen — die Summe mit KV-Cache überschreitet das UMA-Budget.

![PP-Degradationskurve](images/charts/bench-b8200-pp-curve.png)

### 4.10b llama-server b8200 — Qualität und Verifikation des gefüllten Kontexts

Die Benchmarks in §4.10a verwendeten `llama-bench`, das rohe Inferenzgeschwindigkeit misst, aber weder Ausgabequalität bewerten noch Prompts mit gefülltem Kontext verarbeiten kann. Um diese Lücke zu schließen, wurde `llama-server` (ebenfalls aus b8200, `541bf37`) verwendet, um dieselben Qualitätsaufgaben (§4.5a) und Filled-Context-Tests (§4.5) gegen 3 Modelle auszuführen. Die Qualität wurde sowohl über die rohe `/completion`-API als auch über den OpenAI-kompatiblen `/v1/chat/completions`-Endpunkt getestet.

> **Warum b8200?** Dieser Build wurde fixiert, weil er die letzte llama.cpp-Version ist, die 64K-Kontext auf dieser Hardware ohne Absturz bewältigt (§4.10). Neuere Builds (~b8400+) verdoppelten die Generierungsgeschwindigkeit etwa, überschreiten aber bei 32K die 16 GB UMA. Die Vulkan-Leistung von llama.cpp ändert sich zwischen Versionen deutlich — diese Ergebnisse gelten spezifisch für b8200 und spiegeln möglicherweise nicht das aktuelle Upstream wider.

**Setup:** llama-server auf Port 18080, `-ngl 99 --flash-attn on -ctk q4_0 -ctv q4_0`, einzelner Slot (`-np 1`). Ollama während der Tests gestoppt. Der Server wurde pro Modell und pro Kontextgröße für die Fülltests neu gestartet.

**Qualitätsvergleich — `/completion` (roh, ohne Chat-Template) vs. Ollama-Chat-API:**

| Aufgabe | MoE 35B (Ollama) | MoE 35B (Server) | Qwen3-8B (Ollama) | Qwen3-8B (Server) | Llama3.2-3B (Ollama) | Llama3.2-3B (Server) |
|------|:---:|:---:|:---:|:---:|:---:|:---:|
| Zusammenfassen | 3/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| JSON-Extraktion | 3/3 | 2/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| Faktenabruf | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Instruktion befolgen | 2/3 | 2/3 | 3/3 | 0/3 | 2/3 | 3/3 |
| Arithmetik | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| **Gesamt** | **14/15** | **10/15** | **15/15** | **6/15** | **14/15** | **12/15** |

> Der ursprüngliche Testlauf von Qwen3-8B brachte den Server mitten im Benchmark zum Absturz; die Punkte stammen aus einem separaten erneuten Lauf unter derselben Konfiguration.

**Warum die Qualität sinkt:** Qwen3 und Qwen3.5 sind Thinking-Modelle. Ohne Chat-Template löst der rohe `/completion`-Endpunkt `<think>`-Blöcke aus, die die Satzanzahl aufblähen (Zusammenfassung scheitert mit 11–18 Sätzen statt 3), JSON in eine Reasoning-Einleitung einwickeln (Extraktion lässt sich nicht parsen) und während des Reasonings pseudo-nummerierte Elemente erzeugen (Instruktionsbefolgung zählt falsch). Aufgaben, die auf Keywords oder Zahlen prüfen (Faktenabruf, Arithmetik), bestehen unabhängig davon — die richtige Antwort erscheint in der Ausgabe.

Llama3.2-3B ist kein Thinking-Modell und erreicht 12/15. Der einzige Fehlschlag ist die JSON-Extraktion: Das Modell hängt erklärenden Text an das JSON-Objekt an, wodurch die Antwort nicht parsebar wird.

**Qualitätsvergleich — `/v1/chat/completions` (mit Chat-Template, `/no_think` für Thinking-Modelle):**

Um zu prüfen, ob die Qualitätslücke rein ein Template-Problem ist, wurden dieselben Aufgaben erneut über den `/v1/chat/completions`-Endpunkt ausgeführt. Thinking-Modelle erhielten eine `/no_think`-Systemnachricht, um die Gedankenkette zu unterdrücken.

| Aufgabe | MoE 35B (Ollama) | MoE 35B (Chat) | Qwen3-8B (Ollama) | Qwen3-8B (Chat) | Llama3.2-3B (Ollama) | Llama3.2-3B (Chat) |
|------|:---:|:---:|:---:|:---:|:---:|:---:|
| Zusammenfassen | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| JSON-Extraktion | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Faktenabruf | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Instruktion befolgen | 2/3 | 0/3 | 3/3 | 3/3 | 2/3 | 3/3 |
| Arithmetik | 3/3 | 1/3 | 3/3 | 3/3 | 3/3 | 1/3 |
| **Gesamt** | **14/15** | **1/15** | **15/15** | **15/15** | **14/15** | **13/15** |

Qwen3-8B erreicht 15/15 und entspricht damit genau Ollama. Llama3.2-3B erreicht 13–15/15 (Arithmetik variiert zwischen den Läufen). Das Chat-Template stellt die Qualität für beide vollständig wieder her.

Qwen3.5 MoE 35B-A3B erreicht trotz `/no_think` weiterhin nur 1/15. Das b8200-Binary stammt aus der Zeit vor der Veröffentlichung von Qwen3.5, und sein eingebettetes Chat-Template unterdrückt das Thinking für diese Modellarchitektur nicht. Ollama behandelt MoE korrekt, weil es seine eigene Template-Bibliothek pflegt, die unabhängig vom llama.cpp-Binary aktualisiert wird.

![llama-server b8200 — Qualität nach Endpunkt](images/charts/bench-b8200-quality-comparison.png)

Der rohe `/completion`-Endpunkt scheitert bei Thinking-Modellen wegen fehlender Templates. `/v1/chat/completions` stellt die volle Qualität für Qwen3-8B und Llama3.2-3B wieder her. MoE ist eine Einschränkung des veralteten Templates des b8200-Builds, nicht des Vulkan-Backends selbst.

**Geschwindigkeit bei gefülltem Kontext — llama-server vs. Ollama (TG tok/s, 80 % Füllung, Q4_0 KV):**

| Modell | Ctx | Ollama TG | Server TG | Änderung | Hinweise |
|-------|----:|:---------:|:---------:|:------:|-------|
| Qwen3.5 MoE 35B-A3B | 4K | 35,7 | 39,8 | **+11 %** | |
| Qwen3.5 MoE 35B-A3B | 8K | 34,2 | 39,4 | **+15 %** | |
| Qwen3.5 MoE 35B-A3B | 16K | 31,9 | 37,6 | **+18 %** | Maximum für den Server |
| Qwen3.5 MoE 35B-A3B | 32K | 27,9 | ☠ OOM | — | Server weist KV vorab zu → OOM |
| Qwen3-8B | 4K | 39,1 | 41,8 | **+7 %** | |
| Qwen3-8B | 8K | 35,4 | 37,8 | **+7 %** | |
| Qwen3-8B | 16K | 29,5 | 30,8 | **+4 %** | |
| Qwen3-8B | 32K | 21,6 | 22,7 | **+5 %** | Server bewältigt 32K |

> Alle Server-Werte wurden nach einer Aufwärm-Anfrage gemessen, damit die Vulkan-Shader-Kompilierung beim Kaltstart die Ergebnisse nicht beeinflusst.

![llama-server vs. Ollama — Filled-Context-TG](images/charts/bench-b8200-server-vs-ollama.png)

> Qwen3.5 MoE 35B-A3B: llama-server startet bei 32K/64K Kontext nicht — das 10,6-GiB-Modell plus vorab zugewiesenem 32K-Q4_0-KV-Cache überschreitet das nutzbare UMA-Budget von 14,3 GiB. Ollama schafft 64K mit demselben Modell (§4.5), wahrscheinlich durch lazy KV-Zuweisung. llama-bench (§4.10a) bewältigt ebenfalls 64K — es weist KV pro Test statt im Voraus zu. Das bestätigt die KV-Vorabzuweisungs-Hypothese aus §4.10a.

> Llama3.2-3B ausgelassen: zeigte anomal niedrige TG (~20 tok/s gegenüber Ollamas 88 tok/s bei 4K-Füllung). Während der Qualitätstests auf derselben Serverinstanz startete die TG bei 105 tok/s, degradierte aber nach mehreren Prompts auf ~21 tok/s — wahrscheinlich ein Server-Zustandsproblem im Single-Slot-`/completion`-Endpunkt von b8200. Das Modell selbst ist nicht betroffen (llama-bench zeigt 109,5 tok/s).

**Prefill (PP tok/s) — llama-server vs. Ollama:**

| Modell | 4K-Füllung | 8K-Füllung | 16K-Füllung | 32K-Füllung | Degradation |
|-------|--------:|--------:|---------:|---------:|:-----------:|
| MoE 35B (Server) | 280 | 277 | 261 | — | −7 % (4K→16K) |
| MoE 35B (Ollama) | 239 | — | 215 | 182 | −24 % (4K→32K) |
| Qwen3-8B (Server) | 266 | 238 | 195 | 136 | −49 % (4K→32K) |
| Qwen3-8B (Ollama) | 225 | — | 158 | 111 | −51 % (4K→32K) |

> Ollama-PP-Werte aus §B5.4. MoE-PP über den Server ist bei 4K 17 % höher als bei Ollama (280 vs. 239), konsistent mit dem Overheadmuster in §4.10. Qwen3-8B-Server-PP ist bei 4K 18 % höher (266 vs. 225). Beide degradieren monoton mit der Kontextgröße.

**Wichtigste Erkenntnisse:**

| # | Befund | Auswirkung |
|:-:|---------|--------|
| 1 | llama-server-TG 4–18 % schneller als Ollama | Bestätigt die Overhead-Messung aus §4.10a mit echten Arbeitslasten |
| 2 | MoE-Lücke wächst mit dem Kontext (11 %→18 %) | 3 Datenpunkte; Ollamas Overhead scheint teilweise kontextabhängig |
| 3 | MoE-Maximalkontext ist 16K auf llama-server | Vorab zugewiesener KV-Cache begrenzt große Kontexte. Ollama bewältigt 64K+ |
| 4 | Chat-API stellt Qualität wieder her | `/v1/chat/completions` + `/no_think`: Qwen3-8B 15/15, Llama 13–15/15. MoE durch b8200-Template begrenzt |
| 5 | Qwen3-8B bewältigt 32K auf llama-server | Kleineres Modell (4,9 GiB) lässt Platz für den KV-Cache |

**Sollte llama.cpp Ollama für Skripte und Chats ersetzen?**

Auf dieser Hardware nicht. Der `/v1/chat/completions`-Endpunkt stellt die Qualität für Qwen3-8B (15/15) und Llama3.2-3B (13–15/15) wieder her, aber MoE scheitert weiterhin am veralteten Template von b8200. Ollama bietet:
- **Chat-Template-Verwaltung** — die Templates von b8200 stammen aus der Zeit vor Qwen3.5; Ollama behandelt alle Modelle korrekt
- **Lazy KV-Zuweisung** — ermöglicht 64K-Kontext mit MoE (llama-server endet bei 16K)
- **Modellverwaltung** — automatischer Download, Wechsel, Keep-Alive, Entlade-Timer
- **Daemon-Modus** — systemd-Integration, Health-Monitoring, Hot Reload

Der TG-Geschwindigkeitsvorteil von 11–18 % ist real, reicht aber nicht aus, um diese Funktionen aufzuwiegen. b8200 kann zudem neuere Architekturen (gemma3, gemma4, qwen3.5) nicht laden — jedes llama.cpp-Deployment auf diesem Build wäre auf Modelle beschränkt, die vor ihm veröffentlicht wurden. Der HEAD-Build unterstützt diese Modelle, stürzt aber oberhalb von 16K-Kontext ab (§4.10).

Für Batch-Verarbeitung bei 4K–16K mit unterstützten Modellen bietet llama-server b8200 einen messbaren Geschwindigkeitsvorteil. Für Allzweck-Chat und Skripting bleibt Ollama die praktische Wahl.

> **Diese Benchmarks neu betrachten.** Das Vulkan-Backend von llama.cpp wird aktiv weiterentwickelt. Zwischen b8200 und HEAD (~200 Commits Abstand) verdoppelte sich die Generierungsgeschwindigkeit etwa, während der Speicherverbrauch so weit stieg, dass große Kontexte brachen. Die Leistung auf GFX1013 hat sich über diesen Bereich deutlich verändert. Ein erneutes Benchmarking nach einigen Monaten Upstream-Entwicklung wäre lohnend — besonders wenn neuere Builds den Kompromiss zwischen Speicher und Geschwindigkeit lösen oder die Architekturabdeckung verbessern.

---

# `PART II` — KI-Stack

## 5. Discord-Chat-Bot

Die BC-250 betreibt einen persönlichen KI-Assistenten auf Discord — kein LLM-Gateway, kein Agent-Framework. `queue-runner.py` ist sowohl der Job-Scheduler als auch der Bot: Er hält die Discord-Gateway-Verbindung mit `discord.py` und spricht über HTTP mit llama-swap, sodass jede LLM-Interaktion innerhalb eines Prozesses stattfindet.

```
  Discord --> discord.py (queue-runner) --> llama-swap :8080 --> llama.cpp (Vulkan GPU)
                     |
                     +-- chat worker thread (independent of the cron scheduler)
```

> **Software:** discord.py 2.x · llama-swap + llama.cpp (Vulkan) · queue-runner v10
>
> Signal war bis v9 der Transport; die Migration ist in [`MIGRATION_V7_V9.md`](MIGRATION_V7_V9.md) dokumentiert. Job-*Alerts* (Karriere-Treffer, Digests) können weiterhin über Signal zugestellt werden — siehe `profile.json` und §7.

### 5.1 Warum nicht OpenClaw

OpenClaw war das ursprüngliche Gateway (v2026.2.26, Node.js). Es wurde ersetzt, weil:

| Problem | Auswirkung |
|---------|--------|
| **~700 MB RSS** | Auf einem 16-GB-System sind das 4,4 % des RAMs, verbraucht von einer Routing-Schicht |
| **15+ Sekunden Overhead pro Job** | Agent-Turn-Setup, Tool-Auflösung, System-Prompt-Injektion — für jeden Cron-Job |
| **Unzuverlässiges Modell-Routing** | Fallback-Ketten und Timeout-Kaskaden verursachten 5-Minuten-„fetch failed"-Fehler |
| **Keine Subprozess-Unterstützung** | Konnte Python-/Bash-Skripte nicht direkt ausführen — musste über den Agent shellen |
| **9,6K System-Prompt** | Ließ sich nicht unter ~4K Token kürzen, ohne den Tool-Dispatch zu brechen |
| **Verwaiste Prozesse** | signal-cli-Kinder überlebten OOM-Kills des Gateways und hielten Port 8080 |

Der Ersatz: queue-runner spricht direkt mit Discord und llama-swap, ohne Agent-Framework dazwischen.

> Die ursprüngliche OpenClaw-Konfiguration siehe [Anhang A](#appendix-a--openclaw-archive).

### 5.2 Discord-Einrichtung und Slash-Befehle

Der Bot ist eine Standard-Discord-Anwendung. Erstelle sie im [Developer Portal](https://discord.com/developers/applications), aktiviere **Message Content Intent** und lade sie auf deinen Server ein. Dann fülle `.env` aus:

```ini
DISCORD_TOKEN="..."          # bot token
DISCORD_OWNER_ID="..."       # the ONLY user the bot will listen to
DISCORD_GUILD_ID=""          # optional: sync slash commands to one guild instantly
CHAT_STREAMING="1"           # stream the answer into the message as it is generated
```

`DISCORD_OWNER_ID` ist das gesamte Zugriffskontrollmodell: `on_message` ignoriert jeden anderen Autor, und der Slash-Command-Baum weist sie ebenfalls ab (§5.2.1). Eine Nachricht in einem Hauptkanal bekommt einen eigenen, automatisch erstellten Thread (Archivierung nach 60 min Inaktivität), damit Gespräche getrennt bleiben — wie ein Chatraum pro Thema.

#### 5.2.1 Slash-Befehle

Werden einmal pro Prozess beim Login veröffentlicht. Eine Guild-Synchronisierung (`DISCORD_GUILD_ID`) erscheint sofort; eine globale Synchronisierung kann bis zu einer Stunde zur Verbreitung brauchen.

| Befehl | Was er tut |
|---------|--------------|
| `/estado` | Modus, Chat-Modell, Streaming-Status, aktiver Job, Chat-Queue, zurückgestellte Medien, ausstehende Genehmigungen, llama-swap-Health, verfügbare Modelle |
| `/modo <asistente\|inteligente\|dormir>` | Modus deterministisch wechseln (gleiche Wirkung wie die Keywords in §5.12, ohne Raten) |
| `/imagen <prompt>` | Ein Bild in einem neuen Thread generieren |
| `/investigar <consulta>` | Deep-Research-Sitzung in einem neuen Thread |
| `/olvidar <clave>` | Eine gespeicherte Präferenz löschen |
| `/ayuda` | Befehlsliste |

Schwere Befehle laufen nie im Discord-Event-Loop: `/imagen` und `/investigar` stellen die Interaktion zurück und übergeben die Arbeit an den Chat-Worker-Thread (§5.3), sodass ein einminütiges Bild oder eine dreißigminütige Recherchesitzung den Bot nicht einfrieren kann.

### 5.3 Chat-Architektur

Scheduling und Chatten laufen in **zwei unabhängigen Threads**. Das ist die zentrale Designentscheidung: Der Scheduler muss lange Jobs ausführen, der Bot muss reaktionsfähig bleiben, und keiner darf den anderen blockieren.

```
queue-runner v10 — two threads

  scheduler thread                          chat worker thread
  ────────────────                          ──────────────────
  job N                                     poll msg_queue (1s)
    │                                         │
    │  _job_active = True                     ├─ text  → LLM (streamed) → EXEC tools → reply
    │  run /opt/netscan/<job>                 ├─ photo → vision analysis
    │  _job_active = False                    ├─ voice → whisper.cpp → LLM
    └─ sleep 10s                              └─ pdf   → pdftotext / OCR → LLM
```

- **Ein langer Job kann den Bot nicht mehr stummschalten.** Vor v10 rief der Scheduler die Chat-Schleife *zwischen* den Jobs auf, sodass ein zweistündiger `career-scan` zwei Stunden Stille bedeutete.
- **Ein langsamer Turn kann den Scheduler nicht mehr blockieren.** Eine mehrrundige Tool-Konversation hielt früher die gemeinsame Schleife minutenlang.
- **`_job_active` schützt die GPU.** Die Mediengenerierung muss llama-swap stoppen, um VRAM freizugeben. Während ein Job läuft, werden Bildanfragen in die Warteschlange gestellt statt ausgelöst — früher hätte das die Inferenz des Jobs mitten im Flug getötet.
- **Die Antwort streamt.** Token werden in die Discord-Nachricht geschrieben, während sie ankommen (Edits gedrosselt auf `STREAM_EDIT_INTERVAL_S`, Standard 2 s, um unter Discords Limit von ~5 Edits/5 s pro Nachricht zu bleiben). Wenn mitten im Stream eine `EXEC`-Direktive erscheint, wechselt die Nachricht zu einer kurzen Statuszeile statt rohe Tool-Syntax preiszugeben; bricht der Stream, fällt sie auf eine einzelne Anfrage zurück, sodass eine Antwort nie verloren geht.
- **Reasoning-Modelle sind sichtbar, während sie denken.** gemma-4, qwen3.x und Verwandte streamen ihre Gedankenkette als `reasoning_content`-Deltas *vor* dem ersten Antwort-Token. Diese Deltas sind nicht Teil der Antwort, aber der Platzhalter zeigt jetzt `🧠 pensando… (N chars)`, höchstens alle 2 s aktualisiert, und verschwindet in dem Moment, in dem echter Inhalt beginnt — sonst sieht ein langes Nachdenken genau aus wie ein hängender Bot.
- **Die Historie ist gefenstert.** Die letzten 8 Turns bleiben wörtlich erhalten; ältere werden zu einer kompakten Zusammenfassung verdichtet. Auf einer Kiste, bei der der Prefill der Engpass ist, hält das lange Threads nutzbar.

**Schlüsselparameter:**

| Einstellung | Wert | Zweck |
|---------|:-----:|---------|
| `LLM_MODEL` (.env) | *z. B.* gemma4-12b-q3 | Primäres Chat-Modell — muss einem Namen in `llama-swap`s `config.yaml` entsprechen |
| `CHAT_STREAMING` | 1 | In die Nachricht streamen (0 = ein Senden pro Turn) |
| `STREAM_EDIT_INTERVAL_S` | 2.0 | Mindestsekunden zwischen Nachrichten-Edits |
| `CHAT_HISTORY_MAX_MB` | 100 | Weiche Obergrenze der Chat-Historie; am wenigsten genutzte Threads werden verdrängt |
| `SIGNAL_CHAT_MAX_EXEC` | 15 | Maximale Shell-Befehle pro Turn |
| `SIGNAL_EXEC_TIMEOUT_S` | 30 | Timeout pro Befehl |
| `SIGNAL_MAX_REPLY` | 2000 | Zeichenlimit der Discord-Nachricht |
| `USEFUL_HOURS_START` / `_END` | 9 / 21 | Jobs werden in diesen Stunden pausiert (§5.12) |

### 5.4 Tool-Nutzung — EXEC

Das LLM fordert Shell-Befehle mit einer Zeile der Form `EXEC: <command>` an. queue-runner fängt sie ab, führt sie aus, speist die Ausgabe zurück in die Konversation und lässt das LLM eine abschließende Antwort formulieren:

```
  User: "how's the disk looking?"
  LLM:  EXEC: df -h /opt
  Runner: runs it → feeds the output back
  LLM:  "Root is 67% full — 148G free on the 475GB NVMe."
```

Bis zu 15 Befehle pro Turn (`SIGNAL_CHAT_MAX_EXEC`), je 30 s (`SIGNAL_EXEC_TIMEOUT_S`). Neben der Shell hat das Modell Medienbefehle (§5.5), Gedächtnis- und Skill-Befehle (§5.10) sowie `tool-help <name>` für die Syntax auf Abruf.

**Die Allowlist ist deny-by-default.** Nur gelistete Binaries laufen, Shell-Metazeichen werden abgelehnt, `cat`/`ls` sind auf `/opt/netscan` und `/tmp` beschränkt (sonst würde `cat /proc/self/environ` das Bot-Token leaken), `python3` und `bash` dürfen nur Skripte unter `/opt/netscan` ausführen, und `curl` kann nicht auf die Festplatte schreiben oder Optionen aus einer Datei lesen — was die Kette `curl -o payload.sh <url>` + `bash payload.sh` schließt. Sensible Namen (`.env`, `.git`, `id_rsa`, `chat-history.json`) werden komponentenweise abgelehnt.

**Und jeder Befehl läuft jetzt unter Ressourcenlimits** (`netscan/exec_policy.py`). Die Allowlist entscheidet, *was* laufen darf; dies entscheidet, *wie viel* es verbrauchen darf, was die Allowlist allein nicht kann: Ein genehmigtes Skript mit einer Endlosschleife konnte früher den ganzen 16-GB-Unified-Pool auffressen und llama.cpp mit in den Abgrund ziehen. Jeder `EXEC` läuft durch `prlimit` mit `RLIMIT_AS` (`EXEC_LIMITS_MB`, Standard 2 GB), `RLIMIT_CPU` (`EXEC_CPU_S`, passend zum 30-s-Timeout), `RLIMIT_NPROC` und `RLIMIT_FSIZE`. Fehlt `prlimit`, protokolliert der Bot einmal eine Warnung und arbeitet ohne Obergrenzen weiter.

Zwei weitere Stellschrauben, beide optional: `netscan/exec-policy.json` erweitert die Allowlist **deklarativ** (jeder Eintrag trägt sein `why`, sodass die Erweiterung ohne Codeänderung auditierbar ist), und `EXEC_SANDBOX=1` schickt Interpreter-Befehle stattdessen an podman — read-only Rootfs, `SCRIPT_ROOT` unter `/work` gemountet, kein Netzwerk, unprivilegierter Nutzer, Speicher und CPU begrenzt. Die Sandbox ist standardmäßig aus, weil sie ein Image mit den Abhängigkeiten der Skripte braucht; der Limit-Pfad oben braucht nichts außer `util-linux`. Jede Ausführung kann mit `EXEC_AUDIT_LOG` als JSONL protokolliert werden.

#### 5.4.1 Selbstmodifikation ist genehmigungspflichtig

Das Modell kann Änderungen an seiner eigenen Installation vorschlagen, aber nichts wird ohne einen menschlichen Klick angewendet:

- `propose-script "summary" "why" <code>` — ein neues Skript, syntaxgeprüft, gespeichert in `data/pending-scripts/`.
- `edit-file <path>` — ein chirurgisches SEARCH/REPLACE oder ein vollständiges Umschreiben, als Diff in der Vorschau.

Beides kommt als Discord-Embed mit den Buttons **Aprobar / Rechazar / Preguntar**. Der ausstehende Zustand wird auf die Festplatte persistiert (`data/pending-scripts/`, `data/pending-edits/`) und die Buttons werden bei jedem Login neu registriert, sodass eine Genehmigung einen Neustart oder eine Wiederverbindung überlebt; Vorschläge verfallen nach 24 h. Ein fehlgeschlagenes Anwenden behält den Vorschlag für einen erneuten Versuch, statt ihn zu verwerfen.

### 5.5 Bild, Video und Upscale über den Chat

Frag im Thread oder nutze `/imagen <prompt>`. Das Modell gibt `EXEC: generate-image <prompt>` aus (oder `edit-image`, `upscale-image`, `generate-video`) und queue-runner erledigt das synchron:

1. llama-swap stoppen — das Diffusionsmodell braucht den VRAM
2. `sd-cli` mit dem bevorzugten Bildmodell ausführen (§6.1: Z-Image Turbo, sonst Qwen-Image 2.1, sonst HiDream-O1, sonst FLUX)
3. Das Bild in den Thread senden, plus ein 4×-ESRGAN-Upscale (übersprungen bei Z-Image, das bereits mit 1024 rendert)
4. llama-swap neu starten und warten, bis das LLM wieder antwortet

**Modell pro Anfrage:** `SD_IMAGE_MODEL` (`.env`) setzt den Standard; `auto` bevorzugt **Z-Image Turbo**, wenn dessen Dateien vorhanden sind. `/imagen` nimmt ein optionales `modelo`-Argument (`auto`, `zimage`, `qwen`, `hidream`, `flux2`), und im normalen Chat erzwingt ein führendes `@zimage` / `@qwen` / `@hidream` im Prompt eines. Fragst du nach einem Modell, dessen Dateien fehlen, wird das gemeldet, statt still ein anderes einzuspringen.

Der Bot kann währenddessen nicht chatten, weshalb Medienarbeit abgelehnt oder zurückgestellt wird, wann immer ein Cron-Job aktiv ist (§5.3), statt llama-swap darunter zu stoppen.

**Bildbearbeitung:** Hänge ein Foto zusammen mit einer Bearbeitungsanweisung an („make it cyberpunk", „add a hat") oder nutze `edit-image`. Qwen-Image 2.1 ist der Editor (native Instruktionsbearbeitung); er braucht den Vision-Projektor (`SD_QWEN_VISION`), und ohne ihn fällt der Bot auf HiDream oder FLUX.1-Kontext zurück. Die Referenz behält ihr **eigenes Seitenverhältnis**, skaliert so, dass die lange Seite `SD_QWEN_EDIT_SIZE` entspricht (standardmäßig 512) und auf Vielfache von 32 gerundet; `SD_QWEN_EDIT_SQUARE=1` stellt das alte quadratische Quetschen wieder her. Die Bearbeitung hat eigene `SD_QWEN_EDIT_CFG_SCALE` / `SD_QWEN_EDIT_STEPS`, weil sie nicht die Generierungswerte will. Eine Demo siehe §6.2 (Sonic → Shadow the Hedgehog).

**Video:** `generate-video <prompt>`, optional mit angehängtem Bild für Image-to-Video (WAN 2.2, zweistufig High-Noise + Low-Noise). Modellgrößen, VRAM-Budgets und Timings stehen in §6.

**ESRGAN-Upscale:** Generierte Bilder werden automatisch 4× mit `RealESRGAN_x4plus` hochskaliert und beide Versionen gesendet — Z-Image Turbo ist die Ausnahme (es rendert bereits mit 1024, ein 4×-Durchlauf wäre 4096 px). Jedes angehängte Foto kann auch einzeln hochskaliert werden.

> ⚠️ **GFX1013-Bug:** `sd-cli` hängt, nachdem es das Ausgabebild geschrieben hat (Vulkan-Cleanup). queue-runner pollt auf die Datei und killt den Prozess.

### 5.6 Persönlichkeit — „Clawd"

Der System-Prompt setzt den Ton: ein Senior-Systems-/Embedded-Linux-Kollege — direkt, technisch, knapp, ohne künstliche Höflichkeitsfloskeln —, der auf Spanisch antwortet, sofern nicht anders gefragt. Er kennt AKs beruflichen Kontext und wird — entscheidend — angewiesen, **ihn nicht zu erfinden**: Berufsverlauf und CV-Fakten werden bei Bedarf über `EXEC` aus `profile.json` und `cv_master.md` gelesen, sodass der Bot keine Ausrede hat, eine Jobbezeichnung zu halluzinieren.

Erinnerte Präferenzen, Lektionen und Korrekturen werden als kompaktes Profil injiziert (§5.10). Der Prompt selbst lebt in `queue-runner.py`; der dauerhafte Charakter kommt aus `data/clawd-memory.json`, nicht aus dem Code.

### 5.7 Antwortzeiten

| Szenario | Latenz |
|----------|:-------:|
| Textantwort (warm) | 10–30 s |
| Komplexes Reasoning mit Tool-Nutzung | 1–5 min |
| Kaltstart (Modell neu laden) | 30–60 s |
| Transkription einer Sprachnachricht (≤40 s) | 3–5 s |
| Vision-Analyse (Foto → Beschreibung) | ~40–80 s |
| Bild-/Videogenerierung | siehe §6 |
| ESRGAN-4×-Upscale (auf Abruf) | ~25 s |

Streaming (§5.3) macht die Generierung nicht schneller, aber die ersten Token landen in der Nachricht, sobald das Modell zu sprechen beginnt, sodass die *wahrgenommene* Wartezeit der Prefill ist statt Prefill + vollständige Generierung.

### 5.8 Vision-Analyse

Sende ein Foto **ohne** Bearbeitungs-Keyword (kein „draw", „generate", „create"), und der Bot analysiert es mit dem multimodalen Chat-Modell: Ein einziges Modell bedient Text und Vision (Gemma 4 12B ist nativ multimodal), und das Bild wird base64-kodiert an llama-swaps OpenAI-kompatiblen `/v1/chat/completions`-Endpunkt gesendet.

```
  User: [photo of a circuit board] "what chip is this?"
  Router: image + non-edit text → vision analysis
  Model: "That's an STM32F407 — the LQFP-100 package, 168 MHz Cortex-M4."
```

**Wie zwischen Bearbeitung und Analyse entschieden wird:**

| Eingabe | Erkannte Keywords | Aktion |
|-------|:-----------------:|--------|
| Foto + „make it cyberpunk" | ✓ Bearbeitung | → Bildbearbeitung (§5.5) |
| Foto + „what is this?" | ✗ | → Vision-Analyse |
| Foto (kein Text) | ✗ | → Vision-Analyse |

**Beispiel — echte Vision-Ausgabe des Chatbots:**

![Shadow & Marshall auf einer Diskette](images/shadow-marshall-floppy.jpg)

Dieses Foto wurde ohne Text an den Bot gesendet. Das Modell `qwen3.5:9b` erzeugte die folgende Beschreibung (leicht für die Formatierung bearbeitet):

> Dies ist ein charmantes und nostalgisches Foto mit zwei kleinen Figuren auf einer blauen 3,5-Zoll-Diskette, die auf einem grauen Outdoor-Tisch liegt.
>
> **Figuren:**
> - Links: ein schwarzer Igel mit roten Streifen am Kopf und gelber Schnauze — **Shadow the Hedgehog** aus der Serie *Sonic the Hedgehog*, auf einem kleinen schwarzen runden Sockel stehend.
> - Rechts: ein weißer Dalmatinerwelpe mit rotem Feuerwehrhelm und gelbem Halsband mit rotem Herzanhänger — **Marshall** aus *PAW Patrol*, aufrecht sitzend.
>
> **Diskette:** Eine klassische 3,5-Zoll-Diskette mit der Aufschrift „2HD 1.44 MB" und „INDEX" (im Bild kopfüber). Der Etikettbereich hat horizontale Linien wie liniertes Papier, was die Retro-Ästhetik verstärkt.
>
> **Hintergrund:** Ein verschwommener Garten mit grünem Gras, Büschen und Lichterketten mit klaren Glühbirnen, die darüber hängen.
>
> **Gesamte Stimmung:** Die Kombination aus modernen Popkultur-Figuren (Shadow und Marshall) mit Retro-Technik (Diskette) ergibt ein lustiges, geekiges und leicht verspieltes Arrangement. Eine tolle Mischung aus Nostalgie und Fandom!

Das ist rohe Modellausgabe eines Modells mit ~9,7 Milliarden Parametern, das auf der Vulkan-GPU der BC-250 läuft — keine Cloud-APIs, keine Vorverarbeitung.

**Zweites Beispiel — Vintage-Laptop in einem Garten:**

![Laptop im Garten](images/laptop-garden.jpg)

Gleiches Modell, gleiche Hardware, anderes Foto — gesendet mit „Describe this photo in detail":

> Dies ist eine sorgfältig komponierte, sonnendurchflutete Außenaufnahme mit Vintage-Technik und verspieltem Charme auf einem Balkon oder einer Terrasse.
>
> **Hauptmotiv — der Vintage-Laptop:**
> Im Zentrum des Bildes steht ein **Sharp PC-4600**, ein seltener und sehr sammelwürdiger japanischer Laptop aus den 1980er-Jahren. Er steckt in einem klobigen, rechteckigen Gehäuse mit abgerundeten Ecken in gedämpftem Beige oder Hellbraun — typisch für die Designästhetik dieser Ära. Der Bildschirm ist schwarz und ausgeschaltet, umrahmt von einer dicken Blende. Unter dem Bildschirm steht ein silbernes Etikett mit der Aufschrift „SHARP PC-4600". Die Tastatur hat Standard-QWERTY-Tasten plus Funktionstasten, Ziffernblock und Systemsteuerungen wie POWER, LOW BATTERY, DRIVE A/B.
>
> **Sekundärobjekt — Paw-Patrol-Spielzeugauto:**
> Rechts neben dem Laptop steht ein buntes Spielzeugauto aus der Kindersendung *Paw Patrol*. Es ist Rocky, der grüne Recycling-Welpe, in seinem typischen Müllwagen. Das Spielzeug besteht aus leuchtend grünem und orangem Kunststoff mit grauen Akzenten und kleinen Rädern. Rocky trägt seinen charakteristischen weißen Helm mit Pfotenlogo. Diese Gegenüberstellung erzeugt einen amüsanten Kontrast zwischen Hightech-Nostalgie und Kinderspielzeug.
>
> **Umgebung — Außenbalkon/Terrasse:**
> Die Szene spielt draußen auf einem Holzdeck oder Tisch mit Lattenbrettern. Hinter den Motiven verläuft ein modernes Metallgeländer mit vertikalen Stäben und einem horizontalen Handlauf, an dem klare, kristallartige Glühbirnen hängen — manche leuchten sanft, andere sind aus. Hinter dem Geländer liegt ein üppiger Garten: grünes Gras, belaubte Büsche und hohe immergrüne Bäume unter einem blassblauen Himmel.
>
> **Stimmung & Atmosphäre:**
> Das Bild weckt ein Gefühl stiller Nostalgie gemischt mit unbeschwerter Freude. Der Vintage-Computer erzählt vom Beginn des Personal Computing — klobig, aber wegweisend —, während das Paw-Patrol-Spielzeug Unschuld und Humor einbringt. Die natürliche Kulisse verleiht Gelassenheit und Wärme und lässt es wie einen entspannten Nachmittag wirken, an dem man Kuriositäten bestaunt.

**Wichtiges Detail (9B-Vision-Modell):** Das Modell benötigt `"think": false` im API-Aufruf. Mit aktiviertem Thinking erzeugt es nur verborgene Thinking-Token und liefert eine leere sichtbare Antwort. Entdeckt über 7 iterative Tests (Tests 1–6 lieferten alle leeren Inhalt).

> **Vision auf dem Stack der Ollama-Ära (v7):** Das damals verwendete MoE-Modell (qwen3.5-35b-a3b-iq2m) **verarbeitete keine Bilder über den lokalen Ollama/GGUF-Pfad** — Bildanfragen lieferten in dieser Konfiguration HTTP 500. Obwohl das Upstream-Qwen3.5-35B-A3B als multimodal beschrieben wird ([HuggingFace-Karte](https://huggingface.co/Qwen/Qwen3.5-35B-A3B), [Ollama-Bibliothek](https://ollama.com/library/qwen3.5)), bot das lokale Deployment keine funktionierende Vision, sodass Bildaufgaben an das 9B-Modell geleitet wurden. Das llama-swap-Deployment v10 verwendet ein einziges nativ multimodales Chat-Modell für Text und Vision.

### 5.9 Audiotranskription

Sende eine Sprachnachricht in einen Thread, und der Bot transkribiert sie mit [whisper.cpp](https://github.com/ggml-org/whisper.cpp) mit Vulkan-GPU-Beschleunigung:

```
  User: [voice note, 15 seconds, Polish]
  Router: audio/* → whisper-cli (auto language detection)
  Whisper: "Hej, sprawdź mi pogodę na jutro" (pl, 15.2s audio)
  Router: → feed transcription to LLM for response
  LLM:   "Jutro 18°C, częściowe zachmurzenie..."
```

**Whisper-Setup auf der BC-250:**

| Komponente | Wert |
|-----------|-------|
| Runtime | whisper.cpp (Vulkan, aus dem Quellcode gebaut) |
| Modell | ggml-large-v3-turbo (1,6 GB) |
| Binary | `/opt/whisper.cpp/build/bin/whisper-cli` |
| Threads | 6 (alle Zen-2-Kerne) |
| Sprache | Automatische Erkennung (EN/PL bestätigt) |

#### Warum large-v3-turbo und nicht large-v3?

Beide Modelle wurden mit echter englischer TTS-Sprache (flite) in drei Längen gebenchmarkt. Der Geschwindigkeitsunterschied ist bescheiden (~2×), aber **der Speicher ist der Knackpunkt** — das größere Modell passt nicht neben Ollama in die 16 GB.

**Geschwindigkeitsvergleich:**

![Whisper-Wall-Zeit](images/charts/whisper-wall-time.png)

| Audio | large-v3-turbo | large-v3 | Beschleunigung |
|:-----:|:--------------:|:--------:|:-------:|
| 3,6s | 3,3s | 7,9s | 2,4× |
| 18,2s | 3,5s | 8,9s | 2,6× |
| 39,2s | 4,3s | 8,1s | 1,9× |

**Das Speicherproblem:**

Die BC-250 hat insgesamt 16 GB (UMA — geteilt zwischen CPU und GPU). Das qwen3.5-35b-a3b-iq2m (Qwen MoE) belegt 10,6 GB. OS und Puffer brauchen ~3,5 GB. Damit sieht das Speicherbudget so aus:

![Whisper-Speicherbudget](images/charts/whisper-memory-budget.png)

| Szenario | Ollama | Whisper | OS/Puffer | Gesamt | Passt in 16 GB? |
|----------|:------:|:-------:|:----------:|:-----:|:-----------:|
| Nur Ollama | 10,6 GB | — | 3,5 GB | 14,1 GB | ✅ 1,9 GB frei |
| + large-v3-turbo | 10,6 GB | 1,6 GB | 3,5 GB | 15,7 GB | ✅ 0,3 GB frei |
| + large-v3 | 10,6 GB | 2,9 GB | 3,5 GB | 17,0 GB | ❌ 1,0 GB Überlauf → Swap |

Wenn die Summe 16 GB überschreitet, schiebt der Kernel Seiten in den NVMe-Swap. Das zeigt sich als messbares Swap-Delta:

![Whisper-Speicherwirkung](images/charts/whisper-memory.png)

large-v3 schiebt beim ersten Laden ~1 GB in den Swap. large-v3-turbo verursachte im Test keinen messbaren Swap-Anstieg. Sobald Seiten verdrängt sind, können spätere large-v3-Läufe ein Swap-Delta von 0 zeigen (der 39s-Test), weil diese Seiten schon von früheren Läufen ausgelagert wurden — aber der Schaden (Swap-Druck, Latenzspitzen) ist bereits eingetreten.

**Die Qualität ist vergleichbar.** Beide Modelle wurden an einer 39s-Passage über Embedded-Systeme (flite-TTS) getestet. Beide machten dieselben Syntheseartefakte („kilobots" für „kilobytes", „Wipcomer" für „libcamera"). Beide zeigten vergleichbare Leistung bei roboterhafter TTS.

**Urteil:** large-v3-turbo — 2× schneller, 45 % kleiner, kein beobachtbarer Swap-Druck im Test in diesem Setup. Der Qualitätsunterschied war in diesem Test nicht unterscheidbar.

### 5.10 Gedächtnis, Skills und Selbstverbesserung

Der Bot sammelt Kontext über seinen Besitzer und über sich selbst, in `data/clawd-memory.json`:

| Befehl | Wirkung |
|---------|--------|
| `save-memory <key> <value>` / `forget-memory <key>` / `list-memory` | Dauerhafte Präferenzen („recuerda que…") |
| `add-lesson <text>` | Etwas, das aus einer Konversation gelernt wurde |
| `add-correction <wrong> -> <correct>` | Ein explizites Fehler/Korrektur-Paar |

Lektionen und Korrekturen werden regelmäßig vom LLM zu einem kurzen **Profil** verdichtet, das in jeden System-Prompt injiziert wird — dieselbe Idee „alte Turns komprimieren" wie beim Historienfenster (§5.3), angewendet auf das Gedächtnis. So bleibt der Prompt klein, statt dass eine Liste endlos wächst.

Über das Gedächtnis hinaus kann das Modell sein eigenes Toolset erweitern: `add-function <name> "desc" "cmd"` registriert einen wiederverwendbaren Skill, und `tool-help <name>` liefert die vollständige Syntax für ein Tool auf Abruf, statt die Dokumentation jedes Tools bei jedem Turn in den Prompt zu packen. Neue Skripte und Dateibearbeitungen laufen über den Genehmigungsablauf in §5.4.1.

### 5.11 Modellauswahl

Das Chat-Modell ist `LLM_MODEL` in `.env`, und es muss einem Namen in `llama-swap`s `config.yaml` entsprechen (das Modellmenü des Installers schreibt ihn zurück). queue-runner sendet diesen Namen bei jeder Anfrage und llama-swap lädt das Modell — die Modellwahl ist eine Deployment-Entscheidung, kein Routing-Algorithmus im Bot. Geschwindigkeiten, Kontext-Obergrenzen und Qualitätswerte der auf dieser Platine gebenchmarkten Modelle stehen in §4.

> ⚠️ `LLM_FALLBACK_MODEL` und `LLM_SMART_MODEL` werden zwar noch in `SIGNAL_FALLBACK_MODEL` / `SIGNAL_SMART_MODEL` eingelesen, aber **nichts in v10 verwendet sie** — der automatische Router pro Nachricht, zu dem sie gehörten, wurde entfernt. Sie sind heute tote Konfiguration: Ein Fallback-Modell wird *nicht* automatisch gewählt, verdrahte sie also oder wirf sie raus.

### 5.12 Modi — assistant, smart, sleep

Drei Modi, umschaltbar per Keyword im Chat oder deterministisch mit `/modo`:

| Modus | Wirkung |
|------|--------|
| **assistant** (Standard) | Normalbetrieb: Cron-Jobs laufen, das leichte Modell antwortet |
| **smart** | Pausiert LLM-abhängige Cron-Jobs, damit der VRAM frei ist; danach nutzt du llama-swap direkt von deinem Laptop (es lädt, welches Modell du anforderst) |
| **sleep** | Stoppt llama-swap, um die GPU freizugeben. Cron-Jobs, die das LLM brauchen, starten es selbst und stoppen es danach wieder |

Jobs werden außerdem während `USEFUL_HOURS_START`–`USEFUL_HOURS_END` (Standard 09:00–21:00) pausiert, und eine **Sperrstunde** zwingt den Smart-Modus nach `SMART_MODE_CURFEW_HOUR` zurück in den Sleep-Modus, damit ein vergessener Modus die Kiste nicht die ganze Nacht belegen kann.

### 5.13 Recherche-Agent

`/investigar <consulta>` (oder eine Formulierung wie „investiga…") übergibt die Frage an `research_agent.py`, eine mehrstufige Schleife mit eigenem Toolset: `web_search` (DuckDuckGo über `ddgr`), `web_fetch`, `run_cmd`, `read_file`, `write_file`, `list_dir`. Bis zu 30 Schritte / 30 Minuten, mit Fortschrittsmeldungen in den Thread und einer Schritt-für-Schritt-Zusammenfassung am Ende.

Zwei Schutzmaßnahmen sind hier wichtig. Befehle, die nicht auf der Safe-Liste stehen, laufen in einer [bubblewrap](https://github.com/containers/bubblewrap)-Sandbox — read-only Systemverzeichnisse, ein beschreibbares Arbeitsverzeichnis, isolierte PID/IPC/UTS- und Netzwerk-Namespaces — und jede Sitzung lebt in ihrem eigenen Verzeichnis unter `data/research/`, das nach 24 h aufgeräumt wird. Der Prompt erzwingt zudem Gegenprüfung: Ein Fakt soll nicht aus einer einzigen Quelle behauptet werden, und technische Aussagen müssen an offizieller Dokumentation geprüft werden, nicht an Blogposts.

---

## 6. Bildgenerierung

Stable Diffusion über [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) mit nativem Vulkan-Backend.

<details>
<summary>▸ Aus dem Quellcode bauen</summary>

```bash
sudo dnf install -y vulkan-headers vulkan-loader-devel glslc git cmake gcc g++ make
cd /opt && sudo git clone --recursive https://github.com/leejet/stable-diffusion.cpp.git
sudo chown -R $(whoami) /opt/stable-diffusion.cpp && cd stable-diffusion.cpp
mkdir -p build && cd build
# SD_SERVER_BUILD_FRONTEND=OFF skips the sd-server web UI (pnpm/Corepack), which
# fails on a stock box and is not needed: only sd-cli is used.
cmake .. -DSD_VULKAN=ON -DCMAKE_BUILD_TYPE=Release -DSD_SERVER_BUILD_FRONTEND=OFF
make -j$(nproc) sd-cli
```

</details>

### 6.1 Modelle

> Downloads verwenden die HuggingFace-CLI (`hf`), dasselbe Tool, das `install.sh` nutzt. `sudo ./install.sh configure` automatisiert jeden Block unten und schreibt die resultierenden Pfade in `.env`. Bei einem älteren `huggingface_hub` heißt das Binary noch `huggingface-cli`.

**Z-Image Turbo** — destilliertes DiT und das Standard-Bildmodell hier: 8 Schritte bei cfg 1.0 mit einem 4B-Textencoder, daher mehrere Male schneller als Qwen-Image 2.1 bei ~6 GB insgesamt:

```bash
mkdir -p /opt/stable-diffusion.cpp/models/z_image && cd /opt/stable-diffusion.cpp/models/z_image
# Diffusion model (3.7 GB at Q4_K)
hf download leejet/Z-Image-Turbo-GGUF z_image_turbo-Q4_K.gguf --local-dir .
# Qwen3-4B text encoder (2.4 GB) — NOT the Qwen3-VL-8B that Qwen-Image 2.1 uses
hf download unsloth/Qwen3-4B-Instruct-2507-GGUF Qwen3-4B-Instruct-2507-Q4_K_M.gguf --local-dir .
# VAE: reuses the FLUX ae.safetensors already present for FLUX.1 — nothing to download
```

> Speicher: 3,7 GB (Diffusion) + 2,4 GB (Encoder) + 0,3 GB (VAE) ≈ **6,4 GB**. Bleibt `SD_ZIMAGE_VAE` leer, wird auf `$SD_MODELS_DIR/flux/ae.safetensors` zurückgefallen.
>
> **Turbo ist destilliert:** `SD_ZIMAGE_STEPS=8`, `SD_ZIMAGE_CFG_SCALE=1.0`, `SD_ZIMAGE_SIZE=1024`. Bei cfg 1.0 gibt es keine Guidance, ein negativer Prompt bewirkt also nichts; Qwens cfg 6.0 / 20 Schritte wiederzuverwenden verbrennt das Bild. Nur Text-zu-Bild — keine Bildbearbeitung, kein Alphakanal.

**Qwen-Image 2.1** — hochmodernes einheitliches Text-zu-Bild und native instruktionsbasierte Bildbearbeitung (7B Single-Stream DiT):

```bash
mkdir -p /opt/stable-diffusion.cpp/models/qwen_image && cd /opt/stable-diffusion.cpp/models/qwen_image
# Diffusion model (7B DiT, Q4_K, 3.9 GB)
hf download leejet/Qwen-Image-2.1-GGUF qwen_image_2.1-Q4_K.gguf --local-dir .
# Qwen3-VL-8B text encoder + vision projector (4.7 GB + 1.1 GB)
hf download Qwen/Qwen3-VL-8B-Instruct-GGUF Qwen3VL-8B-Instruct-Q4_K_M.gguf \
  mmproj-Qwen3VL-8B-Instruct-F16.gguf --local-dir .
# Dedicated VAE (~680 MB) — earlier Wan / Qwen VAEs are incompatible!
# NOTE: the path in this repo is vae/… , with no split_files/ prefix.
hf download Comfy-Org/Qwen-Image-2.1 vae/qwen_image_2.1_vae_bf16.safetensors --local-dir .
```

> Speicher: 3,9 GB (Diffusion) + ~4,7 GB (Qwen3-VL-Encoder) + 680 MB (VAE) ≈ **9,3 GB** insgesamt (~10,4 GB mit dem Vision-Projektor während der Bearbeitung). Passt mit `--offload-to-cpu --fa` bequem in den 16-GB-Unified-Pool der BC-250.

**Qwen-Image 2.1 — unzensiert (optional)** — ungefilterte Diffusionsgewichte, quantisiert von derselben Upstream-Basis durch [`abenzerps`](https://huggingface.co/abenzerps/Qwen-Image-2.1-Uncensored-GGUF):

```bash
cd /opt/stable-diffusion.cpp/models/qwen_image
# Q4_K_M, 4.3 GB — the author's recommended balance
hf download abenzerps/Qwen-Image-2.1-Uncensored-GGUF qwen-image-2.1-UC-Q4_K_M.gguf --local-dir .
```

> Es ist ein **Drop-in nur für das Diffusionsmodell**: Es verwendet exakt dieselbe VAE und denselben Textencoder von oben wieder (das unzensierte Repo liefert außerdem eine eigene VAE-Kopie und 9–17 GB große safetensors-Encoder, die du hier nicht brauchst). Um es zum Standard zu machen, zeige `SD_QWEN_MODEL` in `.env` darauf — sonst bleiben die offiziellen Gewichte ausgewählt:
>
> ```ini
> SD_QWEN_MODEL="/opt/stable-diffusion.cpp/models/qwen_image/qwen-image-2.1-UC-Q4_K_M.gguf"
> ```
>
> Ebenfalls verfügbar: `UC-Q4_0` 4,2 GB · `UC-Q5_K_M` 5,2 GB · `UC-Q6_K` 5,9 GB · `UC-Q8_0` 7,6 GB. Das Repo veröffentlicht `SHA256SUMS`, wenn du den Download verifizieren willst.

> **Tuning-Hinweise (aus einem funktionierenden ComfyUI-Graph, mit dem, was sich *nicht* übertragen lässt).**
> Zwei Dinge in diesem Graph sind ComfyUI-spezifisch und sollten **nicht** nach sd.cpp kopiert werden:
>
> - **`CFG 1.5` für die Bearbeitung.** sd.cpps eigene [Qwen-Image-2.1-Doku](https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/qwen_image_2.1.md) verwendet **`--cfg-scale 6.0` auch für die Bearbeitung** — der Knoten `TextEncodeQwenImage21` von ComfyUI speist die visuelle Konditionierung anders ein. Bleibe bei 6.0, bis du das Gegenteil gemessen hast.
> - **`Modify <image1>: …`-Prompts.** `<image1>` ist eine ComfyUI-Token-Konvention, die der Knoten expandiert. Bei sd.cpp kommt die Referenz über `-r` und die Anweisung ist reiner Text (`-p "change the sign to 'sd.cpp'"`).
>
> Was sich *lohnt* zu übernehmen:
>
> | Tipp | Warum | Wie |
> |---|---|---|
> | **Prefix-Cache in 8 Bit** | Der Referenz-/Text-Prefix-Cache kostet bei f16 ~2 GiB; `q8_0` sind ~1,06 GiB und `q4_0` ~0,56 GiB pro Konditionierung — echter Spielraum auf einer 16-GB-UMA-Kiste | `SD_QWEN_MODEL_ARGS="qwen_image_2_1_prefix_cache_type=q8_0"` |
> | **Transparente PNGs** | Das Modell entscheidet die Transparenz anhand des Prompts, und Alpha überlebt in `.png`/`.webp` | `This is an RGBA image with transparency. <desc>. The image has alpha channel and the background is transparent.` |
> | **Sei explizit, was erhalten bleiben soll** | Das ist es, was der Konsistenz-Prompt des Graphs wirklich bringt | `keep the face and identity unchanged, change the background to a Tokyo skyline` |
>
> Schritte, Auflösung und CFG sind ohne Codeänderung einstellbar: `SD_QWEN_STEPS`, `SD_QWEN_SIZE` (Vielfaches von 32) und `SD_QWEN_CFG_SCALE`. Sie über die Standards hinaus zu erhöhen, kostet VRAM, den diese Platine möglicherweise nicht hat. Ein `SD_NEGATIVE_PROMPT` wird ebenfalls unterstützt (standardmäßig leer — sd.cpps eigene Qwen-Beispiele lassen ihn weg, während der ComfyUI-Graph einen mitliefert).

**FLUX.2-klein-9B** — empfohlen, beste visuelle Qualität im Seiten-an-Seiten-Test, Apache 2.0:

```bash
mkdir -p /opt/stable-diffusion.cpp/models/flux2 && cd /opt/stable-diffusion.cpp/models/flux2
# Diffusion model (9B, Q4_0, 5.3 GB)
hf download leejet/FLUX.2-klein-9B-GGUF flux-2-klein-9b-Q4_0.gguf --local-dir .
# Qwen3-8B text encoder (Q4_K_M, 4.7 GB)
