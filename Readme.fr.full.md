```
 ██████╗  ██████╗       ██████╗ ███████╗ ██████╗
 ██╔══██╗██╔════╝       ╚════██╗██╔════╝██╔═████╗
 ██████╔╝██║      █████╗ █████╔╝███████╗██║██╔██║
 ██╔══██╗██║      ╚════╝██╔═══╝ ╚════██║████╔╝██║
 ██████╔╝╚██████╗       ███████╗███████║╚██████╔╝
 ╚═════╝  ╚═════╝       ╚══════╝╚══════╝ ╚═════╝
```

<div align="center">

**Serveur domestique d'IA accéléré par GPU sur un APU AMD obscur — Discord v10, Llama-Swap, Alpine Linux / CachyOS / Arch Linux**

`Zen 2 · GFX1013 (« RDNA 1.5 », informel) · 16 Go unifiés · Vulkan · Bot Discord v10 · Ordonnancement précis`

---

> Documentation principale : [English](Readme.md) · [Deutsch](Readme.de.md) · [Français](Readme.fr.md)
> Ceci est le manuel long en français (matériel, BIOS, benchmarks, catalogue de modèles).

## ░░ v10 : Le Manuel Définitif (L'Ère de Discord) 🦞

Bienvenue dans la version 10 de votre serveur BC-250. Cette section est conçue pour que vous puissiez tout configurer **étape par étape**, même sans expérience préalable de Linux ou de l'IA.

### 🛠️ ÉTAPE 1 : Préparer le « Cerveau » de Clawd
Toute la logique de votre serveur réside dans `/opt/netscan/`. Veillez à y copier tous vos fichiers. Les fichiers les plus importants sont :
1.  **`.env` (Vos secrets)** : c'est ici que nous stockons les jetons Discord, le modèle d'IA et la configuration d'image (clés `SD_*`). Il réside dans **`/opt/netscan/.env`**, avec les permissions `600`, et **n'est pas dans git**. Vous disposez d'un modèle commenté avec toutes les clés dans [`.env.template`](.env.template).
2.  **`jobs.json` (Votre agenda)** : c'est ici que vous programmez quels scripts s'exécutent et à quel horaire exact.
3.  **`profile.json` (Votre identité)** : c'est ici que vous dites à l'IA qui vous êtes et ce qui vous intéresse.
4.  **`cv_master.md` (Votre super CV)** : placez ici toutes vos compétences pour que Clawd vous aide à chercher un emploi.

### 🐧 ÉTAPE 2 : Installation du système

L'installateur (`install.sh`) détecte automatiquement si vous êtes sur **Alpine Linux**, sur une distribution basée sur **Arch/CachyOS**, ou sur **Fedora/RHEL**, et applique les paquets et le système d'init corrects (OpenRC sur Alpine, systemd sur CachyOS/Arch/Fedora). Dans tous les cas, il suffit de :

```bash
sudo ./install.sh install
sudo ./install.sh configure
```

Si vous préférez le faire à la main sur **Alpine Linux** :
```bash
# 1. Installer les outils système et ddgr pour les recherches
apk update
apk add python3 py3-pip curl ffmpeg bash ddgr ca-certificates git git-lfs

# 2. Créer un environnement sûr pour Python (VENV)
mkdir -p /opt/netscan
python3 -m venv /opt/netscan/venv
source /opt/netscan/venv/bin/activate

# 3. Installer les bibliothèques du Bot
pip install discord.py pillow aiohttp croniter huggingface_hub
```

#### Notes pour CachyOS / Arch Linux
- L'installateur utilise `pacman -Sy` pour synchroniser les dépôts **sans mettre à jour tout le système**. Si vous préférez mettre à jour le système complet d'abord, exécutez `sudo pacman -Syu` avant `install.sh`.
- `ddgr` (recherches web) se trouve dans l'AUR. `install.sh` tente de l'installer automatiquement si vous avez `yay` ou `paru`. Si vous n'avez pas d'AUR helper, installez-le manuellement avec `yay -S ddgr` ou téléchargez le PKGBUILD.
- L'installateur crée et active les services systemd `llama-swap.service` et `queue-runner.service`, ainsi qu'un service `bc250-kernel-tune.service` pour persister les réglages de TTM et de gouverneur CPU.

Après la configuration, démarrez les services sur CachyOS/Arch avec `systemctl` :

```bash
sudo systemctl start llama-swap
sudo systemctl start queue-runner
sudo systemctl status llama-swap queue-runner
```

> 💡 **Conseil :** les étapes manuelles plus loin qui utilisent `rc-service` ou `rc-update` sur Alpine sont remplacées par `systemctl` sur CachyOS/Arch.

#### Notes pour Fedora / RHEL

- Sur **RHEL**, activez d'abord le dépôt EPEL : `sudo dnf install epel-release` (et le dépôt CRB/PowerTools si nécessaire).
- `ddgr` (recherches web) n'est pas dans les dépôts de Fedora. Si vous en avez besoin, installez-le manuellement ou utilisez un autre moteur de recherche.
- Les services se gèrent avec `systemctl`, comme sur CachyOS/Arch.

Si vous préférez installer manuellement les dépendances sur **Fedora** ou **RHEL** :

```bash
sudo dnf install -y --skip-unavailable \
    python3 python3-pip python3-pillow curl bash git git-lfs \
    make cmake gcc gcc-c++ vulkan-headers vulkan-loader-devel mesa-vulkan-drivers \
    libshaderc-devel glslc libwebp-devel spirv-headers-devel \
    golang nodejs npm ffmpeg ca-certificates python3-pyyaml poppler-utils \
    pciutils usbutils util-linux psmisc bubblewrap
```

### 🤖 ÉTAPE 3 : Configurer votre bot Discord
Clawd vous parle désormais via Discord. Pour l'activer :
1. Créez un bot sur le [Discord Developer Portal](https://discord.com/developers/applications).
2. Récupérez votre **Token** et votre **User ID**.
3. Éditez votre fichier `/opt/netscan/.env` avec ces informations.

> **Réexécuter `install.sh` n'efface plus rien.** Si `/opt/netscan/.env` existe, les valeurs
> actuelles sont conservées et on ne vous demande que ce qui manque : pour le token du bot et le
> User ID, `Entrée` conserve ce qui existe déjà. Les clés que le modèle ne connaît pas
> (`JAMENDO_CLIENT_ID`, `HASS_TOKEN`, celles que vous ajoutez à la main) sont conservées à la fin du
> fichier sous `# Kept from the previous .env`, et l'ancien est copié sous
> `.env.bak-<date>`. Pour changer seulement un modèle, pas besoin de ressaisir le token.

### ⚙️ ÉTAPE 4 : Gestion des modèles (Llama-Swap)
Le système est dynamique. Vous n'avez rien à programmer pour changer d'IA :
1. Dans votre fichier `.env`, modifiez la ligne `LLM_MODEL="nom-de-votre-modèle"`.
2. Ce nom doit être le même que celui configuré dans votre `llama-swap.yaml`.
3. **Pour télécharger des modèles :** utilisez `huggingface-cli download <repo> <fichier> --local-dir /opt/llama-models`.

#### 🚀 Extra optionnel : PreonStar (moteur alternatif pour Qwen4-35B-A3B BCQ)
`install.sh` peut en outre installer **PreonStar (p36)**, un moteur C99/Vulkan distinct (ce n'est pas
llama.cpp) avec son propre format **BCQ** pour Qwen4-35B-A3B : **150K de contexte avec MTP**
(KV `q4_0`) et ~1 200 t/s de prefill sur la BC-250. Il s'enregistre comme **un modèle de plus dans
llama-swap**, si bien que le bot l'utilise comme n'importe quel autre (sans toucher à `LLM_URL` ni aux modes).
```bash
sudo ./install.sh preonstar          # moteur + modèle abliterated (sans censure)
sudo ./install.sh preonstar --base   # moteur + modèle de base (aligné)
preonstar-ctl status                 # état du moteur et du modèle
preonstar-ctl solo                   # test isolé : arrête llama-swap et utilise p36 sur :8080
preonstar-ctl swap                   # revient à llama-swap
```
Dans le bot, `install.sh preonstar` met `LLM_SMART_MODEL` sur ce modèle (s'il était vide), donc le
**mode intelligent** le charge et le garde résident avec 150K + MTP pour programmer ; le mode **assistant**
revient au modèle léger. Vous pouvez aussi l'assigner à la main avec `install.sh configure-models` (rôle `s`).

Attention : c'est **alpha** et chaque variante occupe ~23 Go. Le BCQ **n'est pas** un GGUF : ne le chargez pas avec
`llama-server` (seul `p36-server` le comprend).

### 🧠 ÉTAPE 5 : Optimisation de la mémoire (ZRAM + NVMe)
Votre carte possède 16 Go de RAM GDDR6. Pour qu'ils ressemblent à **24 Go** et protéger votre disque NVMe :
```bash
# Activez ZRAM (RAM compressée ultra-rapide)
apk add zram-init
echo 'type="devices"\ndevices="zram0"\nsize_zram0="8G"\nalgorithm_zram0="zstd"\npriority_zram0="100"' > /etc/conf.d/zram-init
rc-update add zram-init default
rc-service zram-init start

# Activez le swap sur NVMe (filet de sécurité de 16 Go à faible priorité)
# ⚠️ Sur btrfs (par défaut sur Fedora), ne PAS utiliser fallocate :
sudo btrfs filesystem mkswapfile --size 16G /opt/netscan/data/swapfile   # ← kernel 6.1+
# Alternative manuelle (si btrfs mkswapfile n'existe pas) :
# truncate -s 16G /opt/netscan/data/swapfile
# chattr +C /opt/netscan/data/swapfile   # ← NOCOW AVANT d'écrire des données
# dd if=/dev/zero of=/opt/netscan/data/swapfile bs=1M count=16384 status=progress
chmod 600 /opt/netscan/data/swapfile
mkswap /opt/netscan/data/swapfile
swapon -p -2 /opt/netscan/data/swapfile
```

### 📅 ÉTAPE 6 : Votre agenda hebdomadaire automatisé
Clawd sait désormais quoi faire chaque jour grâce à la précision de **Cron** :
*   **Lundi :** génère 5 idées d'**apps Kotlin** avec des plans techniques.
*   **Mardi/Jeudi/Samedi :** cherche des **emplois** et adapte votre CV de façon personnalisée.
*   **Mercredi :** écrit un scénario d'**Histoire** vérifié sur internet.
*   **Vendredi :** vous donne des idées d'affaires **SaaS** rentables.
*   **Samedi :** s'**auto-audite** et cherche des améliorations logicielles pour le serveur.
*   **Dimanche :** crée votre liste de **musique House** monétisable pour YouTube.

---

[![Code: AGPL v3](https://img.shields.io/badge/Code-AGPL%20v3-blue.svg)](LICENSE)
[![Docs: CC BY-SA 4.0](https://img.shields.io/badge/Docs-CC%20BY--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-sa/4.0/)

<img src="images/bc250.jpg" width="600" alt="BC-250 test platform">

*La BC-250 alimentée par une alimentation ATX, refroidie par un radiateur AIO cassé avec 3 ventilateurs simplement posés dessus. Elle tourne malgré tout 24 h/24 sans problème jusqu'ici.*

</div>

> Un guide complet pour faire tourner un **modèle de langage de 35 milliards de paramètres** (architecture Mixture-of-Experts), la **génération d'images FLUX.2** et 330 tâches autonomes sur l'AMD BC-250 — une carte de minage de cryptomonnaies construite autour de l'APU Cyan Skillfish d'AMD (Zen 2 + GPU GFX1013, 16 Go GDDR6), souvent associée par la communauté à la lignée du silicium de la PS5 ([Phoronix](https://www.phoronix.com/news/AMD-RADV-PS5-BC-250), [LLVM AMDGPU](https://llvm.org/docs/AMDGPUUsage.html#processors)), reconvertie en serveur d'IA headless avec un BIOS patché par la communauté.
>
> 35B MoE à 37,5 tok/s (tokens/seconde) avec un plafond d'allocation de contexte de 64K et un contexte pratique rempli de 32K, FLUX.2-klein-9B comme modèle d'image préféré après des tests comparatifs, des contournements de pilotes spécifiques au matériel, des notes de réglage mémoire et des benchmarks réels sur ce matériel de niche. Si vous débutez avec la terminologie LLM, consultez le glossaire ci-dessous.

> **Ce qui rend ce cas inhabituel :** ce document décrit un déploiement public et réel d'inférence LLM sur du matériel BC-250 / GFX1013 — un silicium de l'ère GFX10 que la communauté appelle informellement « RDNA 1.5 ». Les bibliothèques userspace de ROCm ne fournissent pas le support GFX1013. OpenCL/rusticl n'était pas fonctionnel dans cette configuration. Sur cette pile Fedora 43 / Mesa 25.3.4, Vulkan a été la seule voie de calcul GPU jugée utilisable — et même celle-ci a exigé de contourner deux goulots d'étranglement mémoire du noyau (plafond GTT + `pages_limit` TTM) avant que les modèles 14B ne tournent.
>
> **Avertissement :** sauf mention contraire, les chiffres de performance de ce document sont des mesures locales issues d'une seule carte BC-250 tournant sous Fedora 43, Mesa 25.3.4 et Ollama 0.18.0 avec des quantifications de modèles spécifiques. Ce ne sont pas des benchmarks de constructeur et ils peuvent ne pas être reproductibles sur d'autres piles logicielles.

<details><summary><b>Glossaire rapide — termes d'inférence LLM utilisés dans ce document</b></summary>

| Terme | Signification |
|------|---------------|
| **LLM** | Large Language Model — un réseau de neurones entraîné sur du texte qui génère des réponses token par token. Voyez-le comme une fonction sans état : une invite en entrée, du texte en sortie. |
| **Token** | L'unité de base sur laquelle opèrent les LLM. Environ ¾ d'un mot en anglais. « Hello world » ≈ 2 tokens. |
| **tok/s** | Tokens par seconde — le débit de génération. Plus élevé = réponses plus rapides. |
| **Paramètres (3B, 14B, 35B)** | Le nombre de poids entraînés du modèle. Plus de paramètres signifie généralement une meilleure qualité, mais plus de mémoire et une inférence plus lente. Un modèle 14B possède 14 milliards de poids en virgule flottante. |
| **Quantification (Q4_0, IQ2_M, Q4_K_M)** | Compression des poids du modèle de flottants 16 bits vers moins de bits. Q4 = 4 bits par poids (~4× plus petit). IQ2_M ≈ 2,5 bits (~6× plus petit). Échange de la précision contre de la mémoire — comme choisir entre float32 et int8 pour un pipeline DSP. |
| **GGUF** | Format de fichier pour les modèles quantifiés (issu de llama.cpp). Contient les poids + les métadonnées. Analogue à un binaire de firmware avec sa configuration intégrée. |
| **Fenêtre de contexte / longueur de contexte** | Le nombre de tokens que le modèle peut « voir » à la fois (invite + réponse). Un contexte de 64K = ~48K mots. Le modèle n'a aucune mémoire entre les appels — tout doit tenir dans cette fenêtre. |
| **Cache KV** | Key-Value cache — mémoire de travail allouée pendant l'inférence pour stocker l'état d'attention de chaque token du contexte. Croît linéairement avec la longueur du contexte. C'est le principal consommateur de VRAM en dehors des poids du modèle. |
| **Prefill** | La phase où le modèle traite l'intégralité de votre invite avant de générer le premier token de sortie. Vitesse mesurée en tok/s. Souvent gourmande en calcul sur les invites courtes ; sur les contextes plus grands, le trafic mémoire devient un limiteur majeur. |
| **Génération** | La phase où le modèle produit les tokens de sortie un par un. Chaque nouveau token nécessite de lire une fois tous les poids du modèle. Goulot d'étranglement : bande passante mémoire × nombre de paramètres. |
| **TTFT** | Time To First Token — délai réel entre l'envoi d'une invite et la réception du premier token de sortie. Inclut le temps de chargement du modèle (si à froid) + le temps de prefill. |
| **MoE (Mixture of Experts)** | Architecture où seul un sous-ensemble des paramètres s'active par token. Un MoE 35B avec 3B actifs signifie 35B de poids totaux en mémoire, mais seulement 3B utilisés pour le calcul de chaque token — plus rapide qu'un modèle dense 35B, avec une qualité plus proche de 35B que de 3B. |
| **Modèle dense** | Un modèle standard où tous les paramètres s'activent pour chaque token. Un modèle dense 14B effectue 14B d'opérations par token. |
| **Ollama** | Serveur d'inférence LLM local. Enveloppe llama.cpp avec une API HTTP. Gère le chargement des modèles, le cache KV et le déport GPU. |
| **Mode réflexion / tokens de réflexion** | Certains modèles (DeepSeek-R1, Qwen3) génèrent des tokens de raisonnement internes avant la réponse visible. Ils consomment le budget de sortie et la fenêtre de contexte mais ne sont pas montrés à l'utilisateur. |

</details>

---

## ░░ Sommaire

| § | Section | Ce que vous trouverez |
|:---:|---------|------------------|
| | **`PARTIE I ─ MATÉRIEL & INSTALLATION`** | |
| [1](#1-hardware-overview) | Vue d'ensemble du matériel | Caractéristiques, architecture mémoire, alimentation |
| [2](#2-driver--compute-stack) | Pile de pilotes & calcul | Ce qui fonctionne (Vulkan), ce qui ne fonctionne pas (ROCm) |
| [3](#3-ollama--vulkan-setup) | Installation d'Ollama + Vulkan | Installation, réglage mémoire GPU (GTT + TTM) |
| [4](#4-models--benchmarks) | Modèles & benchmarks | Compatibilité des modèles, vitesse, budget mémoire |
| [4.10](#410-ollama-vs-upstream-llamacpp--vulkan-overhead-analysis) | ↳ Ollama vs llama.cpp | TG : +45 % Qwen MoE (HEAD), 32K–64K : b8200 plus rapide |
| | **`PARTIE II ─ PILE IA`** | |
| [5](#5-discord-chat-bot) | Bot de chat Discord | Chat, streaming, outils, vision, audio, mémoire, recherche |
| [6](#6-image-generation) | Génération d'images | FLUX.2-klein-9B, pipeline synchrone |
| | **`PARTIE III ─ SUPERVISION & RENSEIGNEMENT`** | |
| [7](#7-netscan-ecosystem) | Écosystème Netscan | 330 tâches, queue-runner v7, tableau de bord de 130 pages |
| [8](#8-career-intelligence) | Intelligence de carrière | Scanner en deux phases, salaires, brevets |
| | **`PARTIE IV ─ BENCHMARKS COMPLETS`** | |
| [B1](#b1-methodology) | Méthodologie | Suite en 5 phases, standardisation des invites, critères de notation |
| [B2](#b2-statistical-validation) | Validation statistique | CV < 1,5 %, preuve de fiabilité en une seule exécution |
| [B3](#b3-generation-speed) | Vitesse de génération | tok/s, prefill, TTFT, VRAM (31 des 33 modèles) |
| [B4](#b4-quality-assessment) | Évaluation de la qualité | 5 tâches × 3 exécutions, détail par tâche, analyse par niveau |
| [B5](#b5-context-scaling--filled-context) | Mise à l'échelle du contexte | Balayage du contexte rempli, dégradation, grille de plafonds |
| [B6](#b6-long-context-quality) | Qualité sur contexte long | Récupération de faits, raisonnement multi-sauts, synthèse @ 16K+32K |
| [B7](#b7-cold-start-timing) | Temps de démarrage à froid | TTFT, vitesse de chargement, profil de latence du chat |
| [B8](#b8-quantization-impact) | Impact de la quantification | Comparaison Q4_K_M vs Q8_0 |
| [B9](#b9-image-generation-benchmarks) | Génération d'images | 8 modèles, mise à l'échelle de la résolution, vidéo, upscaling |
| [B10](#b10-model-recommendations) | Recommandations de modèles | Meilleur modèle par cas d'usage |
| | **`PARTIE V ─ RÉFÉRENCE`** | |
| [9](#9-repository-structure) | Structure du dépôt | Arborescence des fichiers, chemins de déploiement |
| [10](#10-troubleshooting) | Dépannage | Problèmes courants et solutions |
| [11](#11-known-limitations) | Limitations connues | Ce qui est cassé, ce à quoi il faut faire attention |
| [12](#12-software-versions) | Versions logicielles | Versions figées de tous les composants |
| [13](#13-references) | Références | Liens vers tous les projets et modèles amont |
| [A](#appendix-a--openclaw-archive) | Archive OpenClaw | Architecture d'origine, pourquoi elle a été abandonnée |

---

# `PARTIE I` — Matériel & installation

## 1. Vue d'ensemble du matériel

L'AMD BC-250 est une carte de minage de cryptomonnaies construite par **ASRock Rack** autour de l'APU Cyan Skillfish d'AMD — CPU Zen 2 (6c/12t) et GPU GFX1013 (24 CU) avec 16 Go de mémoire unifiée GDDR6. Le silicium Cyan Skillfish est largement associé à la même famille matérielle que l'APU de la PS5 de Sony (Oberon), et une théorie répandue dans la communauté veut qu'il s'agisse de dies de PS5 récupérés/triés qui ne répondaient pas aux spécifications de Sony. C'est plausible, mais non confirmé publiquement par AMD — traitez cela comme une spéculation éclairée, pas comme un fait établi. D'après les annonces de revendeurs et les discussions de la communauté, ces cartes étaient déployées dans des systèmes de minage en rack multi-cartes par ASRock Rack. Après le déclassement des racks, des cartes individuelles sont apparues sur AliExpress.

> **GFX1013 vs PS5 :** l'Oberon de la PS5 est RDNA 2 (GFX10.3, `gfx1030+`). En pratique, le Cyan Skillfish de la BC-250 (`gfx1013`) se comporte comme une variante de l'ère GFX10.1 avec moins de CU qu'un APU PS5 complet et un ISA plus ancien — même si les comparaisons exactes au niveau du die restent spéculatives sans documentation officielle d'AMD. Fait inhabituel pour du GFX10.1, il conserve les extensions matérielles de ray tracing (`VK_KHR_ray_tracing_pipeline`, `VK_KHR_ray_query`). L'étiquette communautaire **« RDNA 1.5 »** (utilisée dans tout ce document) reflète ce positionnement hybride : jeu d'instructions GFX10.1 avec un matériel de ray tracing plus typique de RDNA 2. C'est un raccourci informel — pas une désignation officielle d'AMD.

> **Le BIOS n'est pas d'origine.** La carte est livrée avec un BIOS d'usine destiné à l'exploitation en rack, qui inclut déjà le démarrage UEFI et le contrôle des ventilateurs. Un BIOS patché par la communauté (issu de [AMD BC-250 docs](https://elektricm.github.io/amd-bc250-docs/)) débloque l'allocation dynamique de VRAM (le réglage à 512 Mo), des découpages VRAM personnalisés et des menus de configuration du chipset.

| Composant | Détails |
|-----------|---------|
| **CPU** | Zen 2 — 6c/12t (fréquence de base rapportée par le BIOS : 2,0 GHz ; [la documentation communautaire](https://elektricm.github.io/amd-bc250-docs/) rapporte des fréquences plus élevées sur certaines versions de firmware) |
| **GPU** | Cyan Skillfish — « RDNA 1.5 » (informel), `GFX1013`, 24 CU (1536 SP), compatible ray tracing |
| **Mémoire** | **16 Go GDDR6 unifiés** (sur le package, bus 256 bits), partagés CPU/GPU |
| **VRAM** | Framebuffer de 512 Mo découpé par le BIOS (même pool physique UMA — voir la note ci-dessous) |
| **GTT** | **16 GiB** (réglé via `ttm.pages_limit=4194304`, 7,4 GiB par défaut) |
| **Total Vulkan** | **16,5 GiB** après réglage |
| **Stockage** | 475 Go NVMe |
| **OS** | Fedora 43, noyau 6.18.9, headless |
| **TDP** | Carte 220 W (inférence : 130–155 W, entre les tâches : 55–60 W, veille réelle sans modèle : ~35 W) |
| **BIOS** | Patché par la communauté (débloque l'allocation dynamique de VRAM, les menus chipset) — [AMD BC-250 docs](https://elektricm.github.io/amd-bc250-docs/) |
| **Gouverneur CPU** | `performance` (le `schedutil` d'origine provoque des pics de latence LLM) |

### La mémoire unifiée est votre amie (mais il faut la régler)

Le CPU et le GPU partagent le même pool physique de 16 Go (UMA — Unified Memory Architecture). Le « framebuffer dédié » de 512 Mo rapporté par `mem_info_vram_total` est découpé dans la *même* mémoire physique — c'est une réservation BIOS, pas un silicium séparé. Le reste est accessible en tant que **GTT (Graphics Translation Table)**.

> **Réalité de l'UMA :** sur mémoire unifiée, « 100 % de déport GPU » signifie que les poids du modèle et le cache KV vivent dans des pages mappées en GTT auxquelles le GPU accède directement — il n'y a pas de copie PCIe. Cependant, il s'agit toujours de la même RAM physique que celle utilisée par le CPU. Le « repli sur le CPU » en UMA n'est pas catastrophique comme sur les GPU discrets (pas de pénalité de transfert de bus), mais les ALU du GPU sont plus rapides que celles du CPU pour les opérations matricielles.

**Deux goulots d'étranglement ont dû être corrigés dans cette installation :**

1. **Plafond GTT** — le pilote `amdgpu` se limite par défaut à 50 % de la RAM (~7,4 GiB). Le correctif historique était `amdgpu.gttsize=14336` dans la ligne de commande du noyau, mais ce paramètre est désormais obsolète au profit de `ttm.pages_limit` ([doc TTM du noyau](https://docs.kernel.org/gpu/drm-mm.html), [notes de Jeff Geerling](https://www.jeffgeerling.com/blog/2025/increasing-vram-allocation-on-amd-ai-apus-under-linux/)).
2. **`pages_limit` TTM** — le gestionnaire de mémoire TTM du noyau plafonne indépendamment les allocations à ~7,4 GiB. Correctif : `ttm.pages_limit=4194304` (16 GiB en pages de 4K). **Sur cette pile Fedora 43 / noyau 6.18.9, c'était le seul réglage supplémentaire nécessaire.** D'autres noyaux ou distributions peuvent se comporter différemment.

> ✅ **Migration GTT terminée :** `amdgpu.gttsize` est obsolète et a été retiré de la ligne de commande du noyau de cette installation. Avec `ttm.pages_limit=4194304` seul, le GTT est passé de 14 à 16 GiB et la mémoire Vulkan disponible de 14,0 à 16,5 GiB. Le paramètre obsolète *limitait* en réalité l'allocation.

Après réglage : Vulkan voit **16,5 GiB** — assez pour le **MoE 35B principal avec 32K de contexte pratique rempli, ou les modèles denses 14B jusqu'à 64K de contexte rempli (KV Q4_0), toute l'inférence testée s'exécutant sur le GPU**. Le défaut d'allocation à 64K reste en place — la plupart des conversations n'utilisent qu'une fraction de la fenêtre de contexte.

---

## 2. Pile de pilotes & calcul

Le `GFX1013` de la BC-250 se situe entre les niveaux de prise en charge des pilotes. Le support de la BC-250/Cyan Skillfish dans Mesa/RADV a évolué rapidement ([couverture Phoronix](https://www.phoronix.com/news/AMD-RADV-PS5-BC-250), [doc RADV de Mesa](https://docs.mesa3d.org/drivers/radv.html)) — l'état ci-dessous reflète cette installation précise et peut changer avec des versions plus récentes de Mesa.

| Couche | État | Notes |
|-------|:------:|-------|
| **Pilote noyau amdgpu** | ✅ | Détecté automatiquement, firmware chargé |
| **Vulkan (RADV/Mesa)** | ✅ | Mesa 25.3.4, Vulkan 1.4.328 |
| **ROCm / HIP** | ❌ | `rocblas_abort()` — GFX1013 absent de la liste GPU |
| **OpenCL (rusticl)** | ⚠️ | Inutilisable dans cette installation (Mesa 25.3.4 / Fedora 43). Des retours de la communauté suggèrent un support en évolution. |

**Pourquoi ROCm échoue :** GFX1013 est listé dans LLVM comme supportant `rocm-amdhsa`, mais le userspace ROCm d'AMD (rocBLAS/Tensile) ne fournit pas de bibliothèques de solutions GFX1013. Sur ce déploiement Fedora 43 / Mesa 25.3.4, **Vulkan a été la seule voie de calcul GPU jugée fonctionnelle** dans cette configuration au début de 2026. OpenCL/rusticl peut fonctionner avec d'autres versions de Mesa ou d'autres installations.

<details>
<summary><b>▸ Et HSA_OVERRIDE_GFX_VERSION ?</b></summary>

Une suggestion courante pour les GPU AMD non pris en charge consiste à définir `HSA_OVERRIDE_GFX_VERSION=10.3.0` pour se faire passer pour `gfx1030`. Ce n'est **pas conseillé pour GFX1013** : la BC-250 est de l'ère ISA GFX10.1, tandis que `gfx1030` est GFX10.3 — les différences de jeu d'instructions risquent des erreurs de calcul silencieuses ou des plantages. De plus, ROCm sur les APU AMD (mémoire unifiée) n'a pas l'avantage du cache de shaders de Vulkan : sur matériel APU, le backend Vulkan de llama.cpp est généralement plus rapide à froid et comparable à chaud par rapport à ROCm, car Vulkan met en cache les shaders compilés sur disque tandis que ROCm recompile à chaque lancement. Comme Vulkan fonctionne déjà et que ROCm exigerait d'installer des paquets non pris en charge sur Fedora 43, cette voie n'a pas été explorée.

</details>

<details>
<summary>▸ Commandes de vérification</summary>

```bash
vulkaninfo --summary
# → GPU0: AMD BC-250 (RADV GFX1013), Vulkan 1.4.328, INTEGRATED_GPU

cat /sys/class/drm/card1/device/mem_info_vram_total   # → 536870912 (512 MB)
cat /sys/class/drm/card1/device/mem_info_gtt_total    # → 17179869184 (16 GiB, after TTM tuning — see §3.3)
```

</details>

---

## 3. Installation d'Ollama + Vulkan

### 3.1 Installer et activer Vulkan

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

> `OOMScoreAdjust=-1000` protège Ollama du tueur OOM — garder le processus du modèle en vie est la priorité sur un système à mémoire contrainte (voir §3.4).

> Sur ce déploiement, l'initialisation de ROCm a échoué au démarrage d'Ollama ; le runtime a poursuivi avec Vulkan.

<details>
<summary><b>▸ Pourquoi Ollama plutôt que compiler llama.cpp directement ?</b></summary>

Une question fréquente : « Pourquoi ne pas compiler llama.cpp localement avec `-march=native` au lieu d'utiliser Ollama ? »

**Réponse courte :** Ollama utilise déjà AVX2 (via son `libggml-cpu-haswell.so` embarqué), et la cible CPU n'a de toute façon aucune importance — toutes les opérations matricielles tournent sur le GPU Vulkan. Vérifié sur ce matériel :

| Configuration | qwen3:4b gen tok/s | Qwen3.5 MoE 35B-A3B gen tok/s |
|---------------|-------------------:|----------------------:|
| **Ollama 0.18** (Vulkan, 65K ctx, KV q4_0, FA) | **~74** | **~37,3** |
| **llama-server** (HEAD, mêmes réglages) | **80,7** (+9 %) | **65,9** (+77 %) |
| llama-bench natif, KV q4_0, FA | 86,2 (petit ctx) | 79,2 (petit ctx) |
| llama-bench haswell, KV q4_0, FA | 86,1 (petit ctx) | — |
| llama-bench CPU seul (sans GPU) | 14,8 | — |

> Reproduit 3× (commits llama.cpp `41361c8`, `6307ec0`). Chiffres Ollama issus du timing `eval_duration` d'Ollama. Chiffres llama-server mesurés au chrono sur 5 exécutions (hors exécution de préchauffage).

**Principaux constats :**

- **`-march=native` vs `-march=haswell` : 0,1 % d'écart** — négligeable, ce qui suggère que la cible SIMD du CPU a peu d'impact quand l'inférence tourne sur le GPU Vulkan.
- **llama.cpp HEAD vs Ollama 0.18 : +9 % dense, +77 % Qwen MoE** — grâce à des shaders Vulkan améliorés en amont. Le gain sur le Qwen MoE est particulièrement important, ce qui suggère une optimisation substantielle des shaders pour les architectures creuses. Ollama héritera de ces gains dans sa prochaine version.
- **Pas de thrashing de swap** — llama-server avec Qwen3.5 MoE 35B-A3B en contexte 65K utilisait 12 GiB de RAM avec 1,7 GiB de swap (identique à la référence). Le « thrashing de swap » constaté au round 1 venait d'une exécution sans flash attention ni KV q4_0.
- **Valeur pratique :** Ollama gère le chargement/déchargement des modèles, l'API HTTP, l'intégration systemd et le cycle de vie du cache KV. Le remplacer par un `llama-server` brut exigerait de réimplémenter tout cela, pour des gains de vitesse que l'amont livrera de toute façon. Confirmé au §4.10b : llama-server b8200 est 4 à 18 % plus rapide en TG sur contexte rempli, mais le point de terminaison `/v1/chat/completions` avec `/no_think` restaure la qualité (Qwen3-8B 15/15, Llama 13–15/15), tandis que le MoE reste limité par le template obsolète de b8200 (1/15). Le serveur pré-alloue le KV (le MoE plafonne à 16K contre 64K pour Ollama).

Les chiffres llama-bench qui semblent encore plus rapides (79–89 tok/s) utilisent une **allocation de contexte par défaut réduite** (~640 tokens contre 65K pour Ollama). Un contexte plus grand = plus de mémoire pour le cache KV = moins de bande passante disponible pour la génération.

</details>

### 3.2 Régler la taille du GTT

> ✅ **Plus nécessaire sur cette installation.** Le paramètre obsolète `amdgpu.gttsize` a été retiré de la ligne de commande du noyau. Avec `ttm.pages_limit=4194304` seul, le GTT alloue 16 GiB (plus que les 14 GiB d'avant). Vérification :

```bash
cat /sys/class/drm/card1/device/mem_info_gtt_total  # → 17179869184 (16 GiB)
# If you still have amdgpu.gttsize in cmdline, remove it:
sudo grubby --update-kernel=ALL --remove-args="amdgpu.gttsize=14336"
```

### 3.3 Régler `pages_limit` de TTM ← *débloque les modèles 14B*

Dans cette installation, c'était le correctif clé. Sans lui, les modèles 14B se chargeaient bien mais produisaient une erreur HTTP 500 pendant l'inférence.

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

### 3.4 Fenêtre de contexte & cache KV — le principal piège

Pendant l'inférence, le modèle maintient un cache KV (Key-Value) — un tampon de travail par token qui croît linéairement avec la longueur du contexte. Sur ce système UMA où CPU et GPU partagent les mêmes 16 Go, le cache KV entre directement en concurrence avec les poids du modèle pour la mémoire. Ollama alloue le cache KV en fonction de la fenêtre de contexte déclarée par le modèle. Sans plafond, les grands modèles demandent plus de cache KV que la BC-250 ne peut en gérer, ce qui provoque de la fragmentation TTM, des tués par OOM ou des blocages.

**Correctif :** définir `OLLAMA_CONTEXT_LENGTH=65536` dans l'override systemd d'Ollama (voir §3.1). Cela plafonne l'allocation *par défaut* à 64K — le plafond vérifié où tous les modèles peuvent réellement traiter un contexte complet dans un temps acceptable.

**Correctif complémentaire critique :** définir `OLLAMA_KV_CACHE_TYPE=q4_0`. Cela quantifie le cache KV en 4 bits, réduisant la mémoire KV d'environ **4×** par rapport au FP16. Sur ce matériel, ce seul réglage fait passer le plafond de contexte de 16–64K (FP16) à des allocations bien plus grandes — mais voyez l'importante distinction entre *allocation* et *contexte rempli* dans le benchmark étendu (§4.5).

```bash
# In /etc/systemd/system/ollama.service.d/override.conf:
Environment=OLLAMA_KV_CACHE_TYPE=q4_0
Environment=OLLAMA_CONTEXT_LENGTH=65536
```

**Comment nous sommes arrivés à 65536 :** nous avons commencé avec un KV FP16 à 40K de contexte — ce qui provoquait des blocages TTM. Nous sommes descendus à 24K (le point d'équilibre du FP16 sur les modèles 14B). Le passage au **KV Q4_0** a débloqué des allocations de 128K+ pour tous les modèles, mais le benchmark étendu (§4.5) a montré que 128K de contexte *rempli* expire (TTFT > 20 min). Le plafond pratique rempli est de 96K pour le MoE, qwen3.5:9b et phi4-mini ; la plupart des modèles denses 8–14B plafonnent à 64K rempli. **64K est le défaut universel sûr** où tous les modèles peuvent traiter un contexte complet. Des contextes plus élevés fonctionnent encore pour les invites courtes (chat) où seule une fraction de la fenêtre est remplie.

### 3.5 Swap — filet de sécurité sur NVMe

Avec le modèle consommant plus de 11 Go sur un système de 16 Go, le swap disque était nécessaire dans cette installation pour survivre aux pics d'inférence.

> **Préoccupation liée à l'usure du NVMe :** le swap est un *filet de sécurité*, pas une cible de pagination active. En régime stable, l'utilisation du swap est d'environ 400 Mo (tampons de l'OS évincés pour faire de la place aux poids du modèle). Données SMART après des mois de fonctionnement 24 h/24 : **3 % d'usure, 25,4 To écrits au total**. En régime stable, le modèle tourne en RAM — le swap absorbe les pics transitoires lors des transitions de chargement/déchargement. Les SSD NVMe grand public notés pour 300–600 TBW devraient durer des années à ce rythme d'écriture.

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

**Désactiver/réduire zram** — zram compresse les pages dans la RAM *physique*, en concurrence avec le modèle :

```bash
sudo mkdir -p /etc/systemd/zram-generator.conf.d
echo -e '[zram0]\nzram-size = 2048' | sudo tee /etc/systemd/zram-generator.conf.d/small.conf
# Or disable entirely: zram-size = 0
```

### 3.6 Vérifier

```bash
sudo journalctl -u ollama -n 20 | grep total
# → total="12.3 GiB" available="12.3 GiB"  (GPU detection at startup, before model loading)
free -h
# → Swap: 15Gi total, ~1.4Gi used
```

### 3.7 Désactiver l'interface graphique (économise ~1 Go)

```bash
sudo systemctl set-default multi-user.target && sudo reboot
```

### 3.8 Gouverneur CPU — verrouiller sur `performance`

Le gouverneur `schedutil` d'origine réduit la fréquence au repos, ce qui provoque des pics de latence observables au début de l'inférence sur cette installation. Verrouillez tous les cœurs à pleine vitesse :

```bash
# Runtime (immediate)
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Persistent (systemd-tmpfiles)
echo 'w /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor - - - - performance' | \
  sudo tee /etc/tmpfiles.d/cpu-governor.conf
```

### Organisation de la mémoire après réglage

**16 Go de mémoire unifiée**

| Région | Taille | Notes |
|--------|------|-------|
| Réserve VRAM | 512 Mo | Réservée par le BIOS dans le pool UMA (pas une mémoire séparée) |
| GTT | **16 GiB** | Réglé via `ttm.pages_limit=4194304` (7,4 GiB par défaut). `amdgpu.gttsize`, obsolète, retiré de cette installation. |
| `pages_limit` TTM | **16 GiB** | `ttm.pages_limit=4194304` — le principal paramètre de réglage mémoire de cette installation |

| Tas Vulkan | Taille |
|-------------|------|
| Device-local | 8,33 GiB |
| Host-visible | 8,17 GiB |
| **Total** | **16,5 GiB** → les modèles 14B tiennent, toute l'inférence testée sur GPU (UMA — même pool physique) |

> **Note sur les tas UMA :** sur ce système à mémoire unifiée, Vulkan rapporte plusieurs tas totalisant ~16,5 GiB, mais ce sont des vues logiques qui se chevauchent, adossées au même pool physique de 16 Go. Il ne faut pas les interpréter comme une capacité matérielle additive.

| Consommateur | Utilisation | Notes |
|----------|-------|-------|
| Poids du modèle (qwen3.5-35b-a3b-iq2m) | 10,3 GiB GPU + 0,3 GiB CPU | UD-IQ2_M, 41/41 couches sur Vulkan en ctx 4K (déborde en ctx plus élevé — voir §4.6) |
| Cache KV (Q4_0 @ 4K) | ~0,4 GiB | KV Q4_0 : ~4× plus petit que FP16. Croît d'environ 0,1 GiB par 1K tokens |
| Graphe de calcul | ~0,2 GiB | Côté GPU |
| signal-cli + queue-runner | ~1,0 GiB | RAM système |
| OS + services | ~0,9 GiB | Fedora 43 headless |
| Swap NVMe | 16 GiB (374 Mo utilisés) | Filet de sécurité |
| zram | 0 o (alloué, non actif) | Le périphérique existe mais disksize=0 |
| **Total chargé** | **~12,3 GiB** (@4K) / **~12,5 GiB** (@16K) | **~4,0–4,2 GiB libres** |

---

## 4. Modèles & benchmarks

> **Méthodologie des benchmarks :** tous les benchmarks ci-dessous ont été exécutés sur une seule carte BC-250 (Fedora 43, noyau 6.18.9, Mesa 25.3.4 RADV, Ollama 0.20.0) avec un **cache KV Q4_0** (cache KV quantifié en 4 bits — voir §4.4). Six phases de mesure : référence de performance (33 modèles, une exécution), validation statistique (8 modèles, 3 exécutions chacun, CV < 1,5 %), mise à l'échelle du contexte rempli (32 tentatives, 30 données exploitables), évaluation de la qualité (tous les modèles testés), TTFT à froid (2 modèles de production) et mise à l'échelle du prefill (4 tailles d'invite par modèle). Tous les résultats de performance utilisent une **invite standardisée d'environ 88 tokens** avec `num_predict=100` (générer 100 tokens de sortie). La colonne Prefill reflète la vitesse de traitement de l'invite à chaud.
>
> **Allocation vs contexte rempli :** les benchmarks précédents testaient les plafonds de contexte avec des invites minuscules et un `num_ctx` élevé — cela ne mesure que l'*allocation* du cache KV, pas son *utilisation* réelle. Le benchmark de contexte rempli (§4.5) remplit 80 % de `num_ctx` avec de vrais tokens et vérifie `prompt_eval_count` pour détecter une troncature silencieuse. Cela a révélé qu'Ollama plafonne silencieusement certains modèles à leur limite native et que le TTFT en contexte rempli dépasse 20 minutes à 128K pour tous les modèles testés. La colonne « Filled Ctx » ci-dessous reflète le plafond vérifié. La colonne « Alloc Ctx » indique le plafond d'allocation (utile pour le chat où seule une fraction du contexte est remplie).

### 4.1 Tableau de compatibilité

> Ollama 0.20.0 · Vulkan · RADV Mesa 25.3.4 · 16,5 GiB Vulkan · **cache KV Q4_0**
>
> **Guide des colonnes :** *Params* = nombre total de paramètres (35B/3B = 35B au total, 3B actifs pour le MoE). *Quant* = format de quantification des poids. *tok/s* = vitesse de génération en sortie. *Prefill* = vitesse de traitement de l'invite (tok/s). *Alloc Ctx* = contexte maximal qui s'*alloue* avec succès. *Filled Ctx* = contexte maximal vérifié avec 80 % de vrais tokens. *VRAM @4K* = mémoire GPU en contexte 4K.

| Modèle | Paramètres | Quant | tok/s | Prefill | Alloc Ctx¹ | Filled Ctx² | VRAM @4K | État |
|-------|:------:|:-----:|:-----:|:-------:|:-------:|:-------:|:--------:|--------|
| **qwen3.5-35b-a3b-iq2m** | **35B/3B** | **UD-IQ2_M** | **38** | **123** | **64K⁷** | **32K⁶** | **12,3 GiB** | **🏆 Repli >40K — MoE** |
| **qwen3.5:9b** | **9,7B** | **Q4_K_M** | **32** | **146** | **128K** | **96K⁵** | **7,9 GiB** | **🏆 Meilleur contexte + vision** |
| llama3.2:3b | 3,2B | Q4_K_M | **104** | **10479** | **128K** | **64K** | 2,2 GiB | ✅ Le plus rapide testé |
| qwen2.5:3b | 3,1B | Q4_K_M | **102** | **10738** | **128K** | **32K³** | 2,1 GiB | ⚠️ Tronqué au-delà de 32K |
| phi4-mini | 3,8B | Q4_K_M | **88** | **6968** | **128K** | **96K⁵** | 2,5 GiB | ✅ Rapide + léger |
| gemma3:4b | 4B | Q4_K_M | **76** | **3781** | **128K** | — | 3,8 GiB | ✅ Multimodal |
| qwen3:4b | 4B | Q4_K_M | **74** | **290** | **128K** | — | 2,9 GiB | ✅ Mode réflexion |
| Qwen3-Coder-30B-A3B | 30,5B/3,3B | UD-IQ2_M | **62** | **2982** | **64K⁷** | **64K** | 10,3 GiB | ✅ MoE orienté code |
| Qwen3-30B-A3B (Q2_K) | 30,5B/3B | Q2_K | **60** | **2632** | **256K** | **64K** | 10,7 GiB | ✅ MoE, quantification lourde |
| qwen2.5:7b | 7,6B | Q4_K_M | **55** | **5830** | **128K** | **32K** | 4,4 GiB | ⚠️ 72 % d'échecs au chargement |
| qwen2.5-coder:7b | 7,6B | Q4_K_M | **55** | **5826** | **128K** | — | 4,4 GiB | ✅ Orienté code |
| llama3.1:8b | 8,0B | Q4_K_M | **51** | **174** | **128K** | — | 4,7 GiB | ✅ Alloc testée |
| huihui_ai/seed-coder-abliterate | 8,3B | Q4_K_M | **51** | **196** | **128K** | — | 4,8 GiB | ✅ Génération de code, sans censure |
| mannix/llama3.1-8b-lexi | 8,0B | Q4_0 | **50** | **959** | **128K** | — | 4,5 GiB | ✅ 8B sans censure |
| granite3.3:8b | 8B | Q4_K_M | **46** | **5762** | **128K** | — | 4,9 GiB | ✅ IBM Granite |
| qwen3-abl-nothink | 8,2B | Q4_K_M | **46** | **166** | **128K** | — | 4,9 GiB | ✅ Abliterated |
| huihui_ai/qwen3-abliterated:8b | 8,2B | Q4_K_M | **46** | **166** | **128K** | — | 4,9 GiB | ✅ Abliterated 8B |
| glm4:9b | 9B | Q4_K_M | **45** | **178** | **128K** | — | 5,1 GiB | ✅ GLM-4 |
| qwen3:8b | 8,2B | Q4_K_M | **44** | **1974** | **128K** | **64K** | 5,1 GiB | ✅ 64K rempli vérifié |
| qwen3:8b-nothink | 8,2B | Q4_K_M | **43** | **1985** | **128K** | — | 5,1 GiB | ✅ |
| deepseek-r1:8b | 8B | Q4_K_M | **43** | **1824** | **128K** | — | 5,1 GiB | ✅ Raisonnement |
| gemma2:9b | 9,2B | Q4_0 | **39** | **3346** | **128K** | **8K³** | 6,9 GiB | ⚠️ Tronqué au-delà de 8K |
| mistral-nemo:12b | 12,2B | Q4_0 | **34** | **140** | **128K** | **64K** | 6,7 GiB | ✅ 64K rempli vérifié |
| gemma4 | 27B MoE | Q4_0 | **33** | **252** | **256K** | — | 3,0 GiB | ✅ MoE, 31 % GPU⁸ |
| **gemma4-26b-q3** | **26B MoE** | **UD-Q3_K_M** | **39** | **1238** | **48K** | **48K** | **13,5 GiB** | **🏆 Chat principal, 100 % GPU⁹** |
| qwen3:8b-q8_0 | 8,2B | Q8_0 | **31** | **196** | **128K** | — | 8,5 GiB | ✅ Qualité Q8 |
| gemma3:12b | 12B | Q4_K_M | **29** | **112** | **128K** | — | 8,7 GiB | ✅ Multimodal 12B |
| deepseek-r1:14b | 14B | Q4_K_M | **29** | **2298** | **128K** | **32K** | 8,5 GiB | ✅ 32K rempli vérifié |
| phi4:14b | 14,7B | Q4_K_M | **29** | **92** | **128K** | **16K³** | 8,5 GiB | ⚠️ Tronqué au-delà de 16K |
| qwen3-14b-16k | 14,8B | Q4_K_M | **27** | **91** | **128K** | — | 8,7 GiB | ✅ Alloc testée |
| huihui_ai/qwen3-abliterated:14b | 14,8B | Q4_K_M | **27** | **91** | **128K** | — | 8,7 GiB | ✅ Alloc testée |
| qwen3:14b | 14,8B | Q4_K_M | **27** | **91** | **128K** | **64K** | 8,9 GiB | ✅ 64K rempli vérifié (R1) |
| qwen3.5-27b-iq2m | 26,9B | IQ2_M | — | — | — | — | — | ❌ Expiré sur 0.20⁴ |

> ¹ **Alloc Ctx** = contexte maximal où l'*allocation* du cache KV réussit (invite minuscule, `num_ctx` élevé). C'est ce que mesurait le benchmark précédent. Utile pour le chat avec des invites courtes.

> ² **Filled Ctx** = contexte maximal vérifié avec un **contexte réellement rempli à 80 % de vrais tokens** (benchmark étendu). Délai d'expiration de 20 min par test. « — » = pas encore testé en contexte rempli. Voir §4.5 pour les résultats complets.

> ⁵ **Réserve sur le TTFT à 96K :** le MoE, qwen3.5:9b et phi4-mini produisent de la sortie à 96K rempli (18,9, 19,6 et 13,2 tok/s respectivement), mais le TTFT dépasse 20 minutes — inutilisable en interactif. Le **plafond de production est 64K** (`OLLAMA_CONTEXT_LENGTH=65536`). Voir B10 pour les recommandations pratiques.

> ³ **Troncature silencieuse :** Ollama plafonne silencieusement ces modèles à leur limite de contexte native, sans aucune erreur. Le test d'allocation réussit toujours, mais `prompt_eval_count` révèle que le modèle ne traite les tokens que jusqu'à sa limite native. qwen2.5:3b → 32K natif, phi4:14b → 16K natif, gemma2:9b → 8K natif.

> ⁶ **Régression du MoE à 64K (qwen3.5-35b-a3b-iq2m) :** tournait à 22,9 tok/s lors d'un test initial, mais seulement 0,7 tok/s lors d'un retest isolé ultérieur (même configuration). Probablement causé par la fragmentation de la mémoire UMA après une longue durée de fonctionnement. 32K est le plafond pratique — stable à 28,5 tok/s sur tous les rounds. Voir B5.2 pour l'analyse complète.

> **Tous les modèles sauf gemma4 e4b tournent entièrement sur GPU** (100 % de déport) après le réglage du GTT (16 GiB). Le repli qwen3.5-35b-a3b-iq2m déporte ~0,3 GiB d'embeddings vers le CPU, avec un impact négligeable en UMA. Gemma 4 e4b tourne à 31 % de déport GPU (voir ⁸). Le Gemma 4 26B MoE personnalisé (UD-Q3_K_M, 13,5 GiB) tourne à 100 % sur GPU — le plus grand modèle entièrement déporté sur BC-250 (voir ⁹).

> ⁴ **Régression de qwen3.5-27b-iq2m :** fonctionnait auparavant à 10,5 tok/s sur Ollama 0.18. Expire en contexte 4K sur Ollama 0.20.0 — cela ressemble à une régression du nouveau backend Vulkan pour ce modèle dense 27B fortement quantifié.

> ⁷ **Régression d'Alloc Ctx sur Ollama 0.20 :** qwen3.5-35b-a3b-iq2m et Qwen3-Coder-30B-A3B sont passés d'un plafond d'allocation de 256K à 64K après la mise à niveau 0.18 → 0.20. Ce sont des modèles MoE fortement quantifiés. Le plafond en contexte rempli (32K et 64K respectivement) reste dans la nouvelle limite d'allocation.

> ⁸ **Déport GPU partiel de Gemma 4 e4b :** seuls 31 % des poids du modèle sont déportés sur le GPU (3,0 GiB sur ~9,7 GiB). Probablement une limitation du backend Vulkan pour l'architecture Gemma 4 e4b sur GFX1013. Malgré le déport partiel, la vitesse de génération (33 tok/s) est compétitive avec des modèles 9B entièrement déportés, ce qui suggère que les experts MoE actifs tiennent en VRAM.

> ⁹ **Gemma 4 26B MoE A4B (GGUF personnalisé) :** la variante 26B A4B (128 experts, 8 actifs + 1 partagé, 3,8B de paramètres actifs) tourne à **39,0 tok/s** avec **100 % de déport GPU** (13,5 GiB) en quantification Unsloth UD-Q3_K_M (fichier de 11,6 GiB). C'est le plus grand modèle exécuté entièrement sur GPU sur BC-250. Le Q4_K_M officiel d'Ollama (18 Go) dépasse les 16 Go d'UMA et fait planter le système. Le plafond de contexte est de **48K** (49152 vérifié à 33,7 tok/s ; 65K expire après 5 min, épuise la RAM + le swap). Le prefill atteint 1238 tok/s en contexte 4K.

> **Fonctionnalité de base d'IQ2_M vérifiée :** les benchmarks de qualité (5 tâches × 3 exécutions) montrent que le MoE 35B obtient **14/15 (93 %)** en résumé, extraction JSON, rappel de faits, suivi d'instructions et arithmétique — tandis que le repli 9B Q4_K_M obtient **15/15 (100 %)**. La quantification extrême (~2,5 bits par paramètre) ne casse pas les fonctionnalités de base sur ces tâches. Cependant, les tâches du benchmark sont assez simples pour que même des modèles 3B obtiennent 93 % — elles ne mesurent ni la nuance, ni la profondeur de raisonnement, ni la qualité de génération, domaines où les grands modèles sont censés avoir l'avantage. Le raisonnement mathématique complexe et la logique multi-étapes n'ont pas été testés. Voir §4.5a pour les détails.

### 4.2 Visualisation des benchmarks

**Vitesse de génération (tok/s) — plus élevé est mieux (KV Q4_0, tout GPU) :**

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

> ² Vitesse de qwen2.5:7b issue des seules exécutions réussies (72 % d'échecs de chargement intermittents ; voir B4).

**Plafond de contexte par modèle (KV Q4_0, tout GPU) :**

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

> ✅ = fonctionne à 100 % sur GPU | ❌ = expiration/échec | — = non testé
>
> **Tous les modèles denses testés allouent 128K.** Qwen3-30B-A3B (Q2_K) et gemma4 e4b allouent 256K. Le gemma4-26b-q3 (UD-Q3_K_M, 13,5 GiB) atteint 48K mais expire à 65K — les poids imposants du modèle laissent un budget de cache KV limité. Deux modèles MoE (35B-A3B, Coder-30B) ont régressé de 256K → 64K après la mise à niveau Ollama 0.18 → 0.20 (voir ⁷). Les plafonds en contexte rempli sont plus bas et présentés séparément dans les tableaux ci-dessus.

**Benchmarks graphiques** (voir §B pour la méthodologie complète) :

![Generation speed](images/charts/bench-generation-speed-all.png)

![Prefill speed](images/charts/bench-prefill-speed.png)

![Generation vs Prefill — all models side by side](images/charts/bench-gen-vs-prefill.png)

> **Note sur le cas atypique du prefill de Gemma 4 :** Gemma 4 26B atteint ~1238 tok/s en prefill — bien au-dessus de tout autre modèle du graphique. Cela reflète probablement sa conception MoE inhabituelle : 128 experts avec seulement 8 actifs + 1 partagé par token (~3,8B actifs sur 26B au total, ~15 % d'activation). Pendant le prefill (plutôt limité par le calcul), le routeur n'a peut-être besoin d'évaluer qu'une petite fraction du modèle par token, ce qui permet un débit bien plus élevé. Les autres modèles MoE ici — Qwen3-Coder-30B (A14B, ~47 % d'activation) et Qwen3-30B Q2_K (A3B mais quantifié agressivement à ~8 GiB) — semblent moins profiter de la parcimonie, soit parce qu'ils activent une part plus grande d'experts, soit parce que leur faible empreinte mémoire réduit déjà l'avantage de calcul. Cela dit, il s'agit d'une explication plausible plutôt que confirmée — le comportement réel de dispatch dépend du backend Vulkan d'Ollama, qui n'a pas été profilé.

### 4.3 Expériences sur la fenêtre de contexte

> **Note historique :** les expériences ci-dessous ont été menées avec un cache KV FP16 avant le déploiement du KV Q4_0. Avec le KV Q4_0 déployé (voir §4.4), ces contraintes mémoire ne s'appliquent plus — qwen3:14b atteint désormais **128K** de contexte sans blocage. Cette section est conservée pour documenter le comportement en FP16 à titre de référence.

La fenêtre de contexte contrôle directement la taille du cache KV et, sur 16 Go de mémoire unifiée, chaque mégaoctet compte. Après la v7 (le retrait d'OpenClaw a libéré ~700 Mo, GTT réglé — voir §3.3), toutes les tailles de contexte ont été retestées systématiquement :

**Fenêtre de contexte vs mémoire (qwen3:14b Q4_K_M, flash attention, GTT 16 Go)**

| Contexte | RAM utilisée | Libre | Swap | Vitesse | État |
|--------:|---------:|-----:|-----:|------:|--------|
| 8192 | ~9,5 Go | 6,5 Go | — | ~27 tok/s | ✅ Sûr |
| 12288 | ~10,3 Go | 5,7 Go | — | ~27 tok/s | ✅ Conservateur |
| 16384 | ~11,1 Go | 4,9 Go | — | ~27 tok/s | ✅ Confortable |
| 18432 | ~13,2 Go | 2,7 Go | 0,9 Go | 26,8 tok/s | ✅ Fonctionne |
| 20480 | ~13,7 Go | 2,3 Go | 0,9 Go | 26,8 tok/s | ✅ Fonctionne |
| 22528 | ~14,0 Go | 2,0 Go | 0,9 Go | 26,7 tok/s | ✅ Fonctionne |
| **24576** | **~14,4 Go** | **1,5 Go** | **0,9 Go** | **26,7 tok/s** | **✅ Maximum pour qwen3:14b** |
| 26624 | ~14,6 Go | 1,3 Go | 1,0 Go | 23,9 tok/s | ⚠️ 10 % plus lent |
| 28672 | ~14,2 Go | — | 1,7 Go | expiration | ❌ Blocages |
| 32768 | ~15,7 Go | 0,2 Go | 2,1 Go | expiration | ❌ Blocages |
| 40960 | ~16,0 Go | 0 | — | — | 💀 Fragmentation TTM¹ |

> **24K est le point d'équilibre** — pleine vitesse (~27 tok/s), laisse ~1,5 Go pour l'OS/les services avec un swap stable à 0,9 Go. 26K fonctionne mais l'inférence chute de 10 % à cause de la pression du swap. 28K et plus provoquent des blocages sous Vulkan.
>
> ¹ **Pourquoi 40K échoue n'est pas un simple OOM.** Le calcul : 9,3 Go de poids + 2 Go de cache KV + 1 Go d'OS ≈ 12,3 Go < 16 Go disponibles. L'échec est cohérent avec une **fragmentation TTM** — le gestionnaire de mémoire TTM du noyau ne parvient probablement pas à allouer un bloc contigu assez grand pour le cache KV, car les pages physiques sont fragmentées entre les consommateurs GPU et CPU. C'est un problème spécifique à l'UMA : sur les GPU discrets à VRAM dédiée, la fragmentation ne traverse pas la frontière PCIe.

> **Historique :** l'expérience initiale à 24K se bloquait parce que la passerelle OpenClaw consommait ~700 Mo. Après que la v7 a retiré OpenClaw et porté le GTT à 14 Go, 24K est devenu stable. La flash attention (`OLLAMA_FLASH_ATTENTION=1`) était nécessaire dans cette configuration — sans elle, 24K ne tenait pas.

### 4.4 Quantification du cache KV — briser le plafond de contexte

Tout comme les poids du modèle peuvent être quantifiés (16 bits → 4 bits) pour économiser de la mémoire, le cache KV peut l'être aussi. Le cache KV stocke l'état d'attention intermédiaire de chaque token de la fenêtre de contexte — en FP16, il domine la consommation mémoire aux grandes tailles de contexte. Le quantifier en Q4_0 (4 bits) réduit la mémoire KV d'environ 4× avec un impact négligeable sur la qualité de ce matériel.

**Le cache KV Q4_0 est désormais déployé en production.** Cela a fait passer la BC-250 d'un contexte utilisable de 16–64K (FP16) à **une allocation de 128K+ pour tous les modèles**.

| Type KV | Plafond de contexte (14B) | Plafond de contexte (Qwen MoE 35B) | Taille KV @24K | Gen tok/s | Notes |
|---------|:---------------------:|:--------------------:|:------------:|:---------:|-------|
| **FP16** (ancien défaut) | 24K (40K bloquait) | 16K | ~3,8 GiB | 27,2 | Production précédente |
| **Q8_0** | 64K+ | 64K+ | ~2,0 GiB | 27,3 | Conservateur |
| **Q4_0** (actuel) | **128K** | **256K** | **~1,1 GiB** | **27,3** | **← déployé** |

**Mise à l'échelle du cache KV Q4_0 :** ~45 MiB par 1K tokens (contre ~400 MiB/1K pour le FP16). En contexte 128K, le cache KV fait ~5,8 GiB — il tient à côté des 8,9 GiB de poids du modèle 14B dans le pool Vulkan de 16,5 GiB.

**Test d'impact de la quantification (qwen3:8b) :**

| Quant modèle | Type KV | tok/s | Prefill | Ctx max | VRAM @4K |
|:-----------:|:-------:|:-----:|:-------:|:-------:|:--------:|
| Q4_K_M | Q4_0 | 43,2 | 158 | 128K | 5,1 GiB |
| Q8_0 | Q4_0 | 30,6 | 184 | 128K | 8,5 GiB |

> Les poids Q8_0 sont 29 % plus lents avec 67 % de VRAM en plus, mais une précision supérieure. Les deux atteignent 128K de contexte avec le KV Q4_0.

<details>
<summary><b>Historique : expériences de contexte avec KV FP16 (qwen3:14b, avant Q4_0)</b></summary>

Ces mesures antérieures montrent les limitations du KV FP16 que Q4_0 a éliminées :

| Contexte | Type KV | Vitesse | État |
|--------:|:-------:|------:|--------|
| 24576 | FP16 | 26,7 tok/s | ✅ Maximum pour qwen3:14b |
| 28672 | FP16 | expiration | ❌ Blocages |
| 32768 | FP16 | expiration | ❌ Blocages |
| 24576 | Q4_0 | 27,3 tok/s | ✅ |
| 48000 | Q4_0 | 27,3 tok/s | ✅ |
| 128000 | Q4_0 | 27,3 tok/s | ✅ |

</details>

**La vitesse de génération se dégrade avec le remplissage du contexte (Q4_0, toutes les couches sur GPU) :**

| Tokens dans le contexte | Gen tok/s | Prefill tok/s | Notes |
|:-----------------:|:---------:|:-------------:|-------|
| ~100 (vide) | 27,2 | 58 | Chiffre d'affichage |
| 3 300 | 24,6 | 113 | Chat Signal typique |
| 10 000 | 20,7 | 70 | Sortie de tâche longue |
| 30 000 | **13,4** | 53 | Analyse de document lourde |
| 40 960 (remplissage max) | **~10*** | ~42 | Théorique, proche de la limite KV |

\* *Estimé à partir de la courbe de dégradation. Un test à 41K a montré 1,2 tok/s, mais cela venait d'un déport partiel du modèle (21/41 couches débordées sur le CPU), pas d'un fonctionnement normal.*

```bash
# Production config (in /etc/systemd/system/ollama.service.d/override.conf):
Environment=OLLAMA_KV_CACHE_TYPE=q4_0
Environment=OLLAMA_CONTEXT_LENGTH=65536
# Default 64K — verified filled-context ceiling (see §4.5)
```

### 4.5 Benchmark de contexte étendu — vérification du contexte rempli

> Les tests précédents de plafond de contexte utilisaient des invites minuscules avec un `num_ctx` élevé — cela teste l'*allocation* du cache KV, pas son *utilisation* réelle. Le re-benchmark étendu remplit le contexte à 80 % avec de vrais tokens, vérifie que `prompt_eval_count` correspond au nombre de tokens attendu et surveille les ressources système.

**Méthodologie :**
- Contexte rempli à 80 % de `num_ctx` avec des blocs de texte anglais répétés (~500 tokens chacun)
- Deux phases par taille de contexte : (1) test d'allocation (invite minuscule), (2) test rempli (80 % de vrais tokens)
- `prompt_eval_count` vérifié par rapport au nombre de tokens attendu pour détecter une troncature silencieuse
- RAM système et swap surveillés via `/proc/meminfo` avant/après chaque test
- Délai d'expiration : 20 minutes par requête. `OLLAMA_CONTEXT_LENGTH` fixé à 524288 (sans plafond)
- Services arrêtés pour des mesures propres. Une exécution par configuration.

**Résultats — vitesse de génération en contexte rempli (tok/s) :**

| Modèle | 4K | 8K | 16K | 32K | 64K | 96K | 128K | Notes |
|-------|:--:|:--:|:---:|:---:|:---:|:---:|:----:|-------|
| **Qwen3.5 MoE 35B-A3B** | 35,7 | 34,2 | 31,9 | 27,9 | 22,5 | 18,9 | EXPIRATION | Plafond à 96K rempli |
| **qwen3.5:9b** | 31,2 | 30,4 | 29,0 | 26,6 | 22,6 | 19,6 | EXPIRATION | Plafond à 96K rempli |
| **🏆 gemma4-26b-q3** | 35,2 | 33,3 | 31,1 | 27,7 | EXPIRATION | — | — | Plafond à 48K rempli (40K=26,4, 48K=25,0) |
| qwen2.5:3b | 93,6 | 87,9 | 77,8 | 62,0 | **32K³** | **32K³** | **32K³** | Tronqué au-delà de 32K |
| phi4-mini | 72,5 | 61,5 | 46,8 | 31,1 | 18,7 | 13,2 | EXPIRATION | Plafond à 96K rempli |
| qwen3:8b | 39,1 | 35,4 | 29,5 | 21,6 | 14,3 | EXPIRATION | — | Plafond à 64K rempli |
| qwen3:14b | 24,9 | 23,4 | 20,4 | 15,7 | 11,0 | EXPIRATION | — | Plafond à 64K rempli |
| phi4:14b | 25,7 | 23,1 | 19,0 | **16K³** | **16K³** | **16K³** | **16K³** | Tronqué au-delà de 16K |
| mistral-nemo:12b | 31,2 | 28,5 | 24,0 | 18,1 | 12,1 | EXPIRATION | — | Plafond à 64K rempli |

> ³ Troncature silencieuse : Ollama ne traite que le nombre de tokens correspondant à la limite de contexte native du modèle, en ignorant silencieusement le reste. Le test d'allocation réussit toujours.

**Principaux constats :**

1. **Troncature silencieuse découverte :** Ollama plafonne silencieusement le contexte à la limite native du modèle. qwen2.5:3b → 32K, phi4:14b → 16K. Aucune erreur signalée — seul `prompt_eval_count` révèle le plafond. L'ancien benchmark limité à l'allocation ne l'aurait jamais détecté.

2. **Remplissage de 128K impossible sur ce matériel :** aucun modèle n'a terminé un contexte rempli de 128K en 20 minutes. Le remplissage à 96K du Qwen MoE (qwen3.5-35b-a3b) a pris 581 secondes (TTFT de 9,7 min), et le débit de prefill passe de 234 tok/s (4K) à 105 tok/s (96K). À 128K, le TTFT estimé serait d'environ 17 à 25 minutes.

3. **La vitesse chute de 37 à 63 % entre 4K et 64K rempli :** le Qwen MoE passe de 35,7 → 22,5 tok/s (chute de 37 %). Les modèles denses 8B chutent de 63 %. Entre 4K et 64K, la dégradation suit à peu près linéairement log(longueur de contexte), ce qui suggère que la bande passante mémoire (et non le calcul d'attention quadratique) est le coût dominant à ces échelles. L'ancien benchmark masquait cela en ne remplissant pas le contexte.

4. **Le plafond pratique est de 32K à 64K pour l'usage interactif :** à 32K, le TTFT est de 2 à 3 minutes (acceptable pour des tâches par lots). À 64K, le TTFT est de 5 à 12 minutes. Au-delà de 64K, seul le traitement par lots (pas le chat interactif) est praticable.

5. **`OLLAMA_CONTEXT_LENGTH` fixé à 65536 (64K) :** c'est le plafond universel vérifié où tous les modèles peuvent traiter un contexte rempli. Des valeurs plus élevées fonctionnent encore pour le chat avec des invites courtes.

6. **Confirmation du re-benchmark :** le re-benchmark multi-exécutions a reproduit toutes les données initiales de mise à l'échelle du contexte à ±1 tok/s près. Qwen MoE à 64K rempli : 22,9 tok/s (initial : 22,5). qwen3:14b à 32K rempli : 16,4 tok/s (initial : 15,7).

### 4.5a Qualité & validation statistique

> Benchmark de suivi avec mesures répétées et évaluation de la qualité.

**Validation statistique** — 3 exécutions × 8 modèles confirment la fiabilité d'une exécution unique :

| Modèle | Médiane Gen | Plage | CV % |
|-------|:---------:|:-----:|:---:|
| llama3.2:3b | 102,2 | [101,3 – 103,9] | 1,3 % |
| phi4-mini | 86,1 | [85,0 – 87,4] | 1,4 % |
| Qwen3-30B-A3B (Q2_K) | 58,5 | [57,9 – 58,9] | 0,9 % |
| qwen3:8b | 42,8 | [42,8 – 43,0] | 0,3 % |
| qwen3.5-35b-a3b-iq2m (MoE) | 37,5 | [37,3 – 37,6] | 0,4 % |
| mistral-nemo:12b | 34,0 | [33,9 – 34,0] | 0,2 % |
| qwen3.5:9b | 31,7 | [31,7 – 31,9] | 0,4 % |
| qwen3:14b | 26,6 | [26,6 – 26,7] | 0,2 % |

CV < 1,5 % sur les 8 modèles testés. Les mesures uniques sont fiables sur ce système UMA thermiquement stable.

**Évaluation de la qualité** — 5 tâches × 3 exécutions, notées par un script Python (correspondance de mots-clés, analyse JSON, regex) :

| Tâche | Qwen3.5 MoE 35B-A3B | qwen3.5:9b |
|------|:---:|:---:|
| Résumé | 3/3 ✅ | 3/3 ✅ |
| Extraction JSON | 3/3 ✅ | 3/3 ✅ |
| Rappel de faits | 3/3 ✅ | 3/3 ✅ |
| Suivi d'instructions | 2/3 ⚠️ | 3/3 ✅ |
| Arithmétique (17 × 23) | 3/3 ✅ | 3/3 ✅ |
| **Total** | **14/15 (93 %)** | **15/15 (100 %)** |

Le seul échec du MoE a consisté à ajouter un préambule avant une liste numérotée — la liste elle-même était correcte. Ces tâches confirment les fonctionnalités de base (manipulation de texte, sortie structurée, rappel factuel) mais sont trop simples pour différencier la qualité des modèles — même des modèles 3B obtiennent 93 %. Elles ne testent ni la profondeur de raisonnement, ni la nuance, ni la qualité de génération, où les grands modèles sont censés avoir de réels avantages.

**TTFT à froid** — modèle entièrement déchargé → premier token :

| Modèle | Médiane | Temps de chargement |
|-------|:------:|:---------:|
| Qwen3.5 MoE 35B-A3B | **18,0 s** | 16,2 s (~660 Mo/s depuis le NVMe) |
| qwen3.5:9b | **7,0 s** | 5,6 s (~1,1 Go/s depuis le NVMe) |

Avec `OLLAMA_KEEP_ALIVE=30m`, le démarrage à froid (18,0 s) n'intervient qu'après 30 minutes d'inactivité. TTFT à chaud sur invites courtes : 0,3–1,7 s.

### 4.6 Benchmarks de prefill (évaluation de l'invite)

En UMA, le prefill et la génération partagent la bande passante mémoire. Le prefill est le temps que le modèle passe à « lire » l'invite avant de générer le premier token.

> **Pour les ingénieurs embarqués :** voyez l'inférence LLM comme deux phases — comme un bootloader et une boucle principale. Le **prefill** est le « bootloader » : le modèle traite toute l'invite d'entrée en une seule rafale (parallèle, limité par le calcul — comme un transfert DMA d'une image de firmware vers la SRAM). La **génération de tokens** est la « boucle principale » : le modèle produit les tokens de sortie un par un, séquentiellement (limitée par la bande passante mémoire — comme interroger un UART à un débit fixe). Le MoE (Mixture of Experts) revient à avoir 35 ISR spécialisées mais à n'en router que 3 par interruption — vous obtenez l'intelligence de routage consistant à connaître les 35, mais vous ne payez que le coût d'exécution de 3. C'est probablement pourquoi le MoE 35B s'est révélé plus rapide que le modèle dense 14B sur ce matériel (voir §4.9 pour les réserves).

**Débit de prefill vs taille de l'invite — modèles de production (cache KV Q4_0, à chaud) :**

**qwen3.5-35b-a3b-iq2m (MoE 35B/3B actifs, UD-IQ2_M) :**

| Taille d'invite | Tokens | Prefill | Gen tok/s | TTFT (à chaud) |
|-------------|:------:|--------:|----------:|------------:|
| Minuscule | 17 | 53 tok/s | 39,3 | 0,3 s |
| Courte | 42 | 68 tok/s | 39,6 | 0,6 s |
| Moyenne | 384 | 231 tok/s | 38,5 | 1,7 s |
| Longue | 1 179 | 228 tok/s | 38,3 | 5,2 s |

**qwen3.5:9b (Q4_K_M, dense 9,7B) :**

| Taille d'invite | Tokens | Prefill | Gen tok/s | TTFT (à chaud) |
|-------------|:------:|--------:|----------:|------------:|
| Minuscule | 17 | 61 tok/s | 33,2 | 0,3 s |
| Courte | 42 | 118 tok/s | 33,0 | 0,4 s |
| Moyenne | 384 | 229 tok/s | 33,0 | 1,7 s |
| Longue | 1 179 | 225 tok/s | 32,5 | 5,2 s |

> **Observations :** les deux modèles de production convergeaient vers ~230 tok/s de prefill sur les invites moyennes à longues lors de ces tests — un schéma observé dont la cause profonde reste incertaine (surcoût de dispatch Vulkan, bande passante du contrôleur mémoire, ou autre goulot d'étranglement ; voir §4.9). Sur les invites minuscules (< 50 tokens), le surcoût de calcul GPU domine et le prefill tombe à 53–61 tok/s. Le débit de génération est resté stable sur toutes les tailles d'invite lors de ces tests : le MoE tenait 38–39 tok/s, le 9B tenait 32–33 tok/s. Le TTFT évolue linéairement : ~1,7 s à 384 tokens, ~5,2 s à 1,2K tokens. Pour un chat Signal réel (invite système de 3K + conversation), comptez un TTFT de ~15–20 s à froid, < 2 s quand le modèle est chaud (invite mise en cache via `OLLAMA_KEEP_ALIVE=30m`).

<details>
<summary><b>Historique : qwen3:14b Q4_K_M (ancien modèle principal, contexte 24K)</b></summary>

| Taille d'invite | Tokens | Prefill | Gen tok/s | TTFT (à chaud) |
|-------------|:------:|--------:|----------:|------------:|
| Minuscule | 86 | 88 tok/s | 27,2 | ~1 s |
| Courte | 353 | 67 tok/s | 27,2 | ~5 s |
| Moyenne | 1 351 | 128 tok/s | 26,1 | ~11 s |
| Longue | 3 354 | 113 tok/s | 24,6 | ~30 s |
| XL | 6 686 | 88 tok/s | 22,5 | ~76 s |
| Massive | 10 014 | 70 tok/s | 20,7 | ~143 s |

> Le débit de génération se dégrade avec le contexte : 27,2 tok/s @petit → 20,7 tok/s @10K tokens.

</details>

**Graphique : débit de prefill et débit de génération vs taille de l'invite :**

![Prefill and generation rate vs prompt size](images/charts/bench-prefill-vs-prompt-size.png)

**Carte à bulles du paysage des modèles** — vitesse de génération × vitesse de prefill × contexte max (taille de bulle = fenêtre de contexte, couleur unique par modèle). Données d'une seule exécution ; les positions relatives sont représentatives mais les chiffres absolus peuvent différer légèrement du re-benchmark multi-exécutions (B2–B3).

![Model landscape — numbered 3D](images/charts/model-landscape-3d.png)

![Model landscape — bubble chart](images/charts/model-landscape-3d-labeled.png)

### 4.7 Budget mémoire

**qwen3.5-35b-a3b-iq2m · serveur headless (d'après les journaux Ollama)**

| Composant | Qwen MoE @4K ctx | Qwen MoE @16K ctx | Notes |
|-----------|:----------:|:------------:|-------|
| Poids du modèle (GPU) | 10,3 GiB | ~8,2 GiB | 41/41 couches sur Vulkan en 4K ; débordent vers le CPU en ctx plus élevé |
| Poids du modèle (CPU) | 0,3 GiB | ~0,4 GiB | Couches débordées + embeddings |
| Cache KV (GPU) | **1,6 GiB** | **~3,8 GiB** | Mesuré dans les journaux Ollama à chaque taille de ctx |
| Graphe de calcul | ~0,2 GiB | ~0,2 GiB | Côté GPU |
| **Total Ollama** | **12,3 GiB** | **~12,5 GiB** | Ollama déporte dynamiquement des poids pour faire de la place au KV |
| OS + services | ~0,9 GiB | ~0,9 GiB | Fedora 43 headless |
| **Libre (sur 16,5 Vulkan)** | **~4,2 GiB** | **~4,0 GiB** | |
| Swap NVMe | 16 GiB | | Filet de sécurité |

> **Dynamique mémoire du Qwen MoE :** à mesure que le contexte grandit, Ollama déporte des couches de poids du GPU vers le CPU pour maintenir un total d'environ 12,5 GiB. Le poids total de qwen3.5-35b-a3b (GGUF de 11 Go) est supérieur à celui de qwen3:14b (9,3 Go), mais seuls 3B de paramètres s'activent par token — les couches d'experts non sélectionnées peuvent donc réduire la pénalité par rapport à un modèle dense, bien que cela n'ait pas été isolé expérimentalement. À partir de 24K de contexte, le cache KV dépasse ce qui peut tenir à côté des poids, provoquant OOM ou expiration.

### 4.8 Recommandations de modèles

Le modèle de chat principal est **gemma4-26b-q3** (Gemma 4 26B MoE, UD-Q3_K_M — 26B de paramètres au total, ~3,8B actifs par token, 39 tok/s, 48K de contexte rempli vérifié, 100 % de qualité). C'est le plus grand modèle qui tourne à 100 % de déport GPU sur BC-250 (13,5 GiB). Il atteint le meilleur débit de prefill de tous les modèles entièrement déportés (1238 tok/s en 4K) — probablement parce que son architecture MoE à 128 experts n'active qu'environ 15 % des poids par token pendant la phase de prefill limitée par le calcul. Contexte rempli vérifié à toutes les tailles de 4K à 48K sans troncature : 35,2 tok/s en 4K → 25,0 tok/s en 48K (−29 % de dégradation). Le prefill reste solide même à 48K (148 tok/s), bien que le TTFT atteigne 3,2 min. Le contexte est limité à 48K (65K expire) et la marge de VRAM est serrée. Il est aussi utilisé par les 25+ scripts et scrapers LLM automatisés (tailles d'invite typiques de 2 à 14K tokens, bien dans le plafond de 48K) — partager le même modèle avec le bot de chat évite le surcoût de changement de modèle d'Ollama.

Le modèle de repli est **qwen3.5-35b-a3b-iq2m** (MoE — 35B de paramètres au total, 3B actifs par token, 37,5 tok/s, 32K de contexte pratique rempli, 93 % de qualité) — utilisé lorsque les invites dépassent 40K tokens, là où le plafond de 48K de gemma4 laisse une marge insuffisante. Choisi pour la plus grande capacité de connaissances tenant dans 16 Go d'UMA tout en gardant une vitesse pratique, profitant probablement du fait que seuls 3B de paramètres s'activent par token sur ce GPU scalaire (voir §4.9 pour les réserves). Un contexte rempli de 64K a été atteint (22,9 tok/s) mais a montré une grave régression lors d'un retest ultérieur après une longue durée de fonctionnement (0,7 tok/s — probablement une fragmentation mémoire UMA ; voir B5.2). Pour les tâches de vision et multimodales, **qwen3.5:9b** (dense 9B, 31,7 tok/s, 64K, 100 %) offre une compréhension native des images. Pour l'inférence la plus rapide, **phi4-mini** (dense 3,8B, 86,1 tok/s, 64K, 93 %) est le modèle le plus rapide qui passe tous les contrôles de qualité de base.

Tous les chiffres de tok/s sont des médianes de la phase 2 (3 exécutions ; B3), sauf gemma4-26b-q3 (mesuré via la comparaison Ollama du §4.9, hors phase 2). Les plafonds de contexte rempli sont vérifiés avec un remplissage de 80 % de vrais tokens et une détection de troncature via `prompt_eval_count` (B5). Les scores de qualité correspondent à 5 tâches × 3 exécutions, avec une notation déterministe (B4).

Le tableau complet des recommandations — incluant les choix pour le raisonnement, le traitement par lots, les cas critiques en vitesse et la génération d'images — se trouve dans [B10. Recommandations de modèles](#b10-model-recommendations).

**Configuration de production à trois modèles :** `gemma4-26b-q3` comme modèle de chat principal (≤ 40K tokens, ctx 49152) avec `qwen3.5-35b-a3b-iq2m` en repli pour les invites > 40K tokens (ctx 65536). Pour la vision, basculez sur `qwen3.5:9b`. Tous utilisent `OLLAMA_KV_CACHE_TYPE=q4_0`.

```bash
# Primary chat model (26B MoE, 100% GPU, 48K verified filled ctx) — custom GGUF via Modelfile
ollama create gemma4-26b-q3 -f Modelfile-gemma4-26b-q3

# Fallback model (35B MoE, >40K tokens) — custom GGUF via Modelfile
ollama create qwen3.5-35b-a3b-iq2m -f Modelfile-qwen35-35b-a3b

# Vision model (dense 9B, official Ollama)
ollama pull qwen3.5:9b
```

> **Pourquoi pas un MoE plus gros ?** Les 35B de paramètres doivent tous résider en mémoire même si seulement 3B s'activent par token — le routeur décide à l'exécution quels sous-réseaux d'experts déclencher. En IQ2_M (~2,5 bits/paramètre), 35B = 11 Go de GGUF. Le MoE suivant — Qwen3-235B-A22B — ferait ~44 Go en IQ2_M (2,7× trop gros). Descendre sous IQ2_M (par exemple IQ1_S à ~1,5 bit) a provoqué une grave dégradation de la qualité lors des tests.

### 4.9 Limites des benchmarks

La campagne de benchmarks mesure cette carte BC-250 précise sur une seule pile logicielle. Les limites suivantes s'appliquent :

- **La couverture de la qualité est partielle.** 32 modèles tentés, 31 ont produit des résultats exploitables. qwen2.5:7b a obtenu 20 % (corrompu par un bug de chargement à 72 % ; seul le rappel de faits passe). qwen3.5-27b-iq2m a obtenu 0 % (les 15 tâches ont expiré). Deux modèles ont obtenu un score faible parce que `think:false` n'était pas respecté — les tokens de réflexion consommaient le budget de sortie.
- **La couverture du contexte rempli est partielle.** 32 modèles tentés de 4K à 64K avec un remplissage de 80 % de vrais tokens. 25 atteignent 64K, 5 ont des plafonds natifs plus bas (32K ou 16K), 1 est cassé (qwen2.5-coder:7b, pec=0), 1 est trop gros pour se charger (qwen3.5-27b-iq2m). Les 32 ont été testés ; tous n'ont pas produit de données exploitables.
- **La qualité sur contexte long a une portée limitée.** Testée sur 4 modèles de production en 16K et 32K. Récupération de faits intégrés : 24/24 réussis. Raisonnement multi-sauts : 8/32 réussis. Synthèse longue portée : 31/32 réussis. Non testée en 64K, non testée sur des modèles hors production.
- **Le surcoût des tokens de raisonnement/réflexion n'est pas benchmarké.** Plusieurs modèles prennent en charge le « mode réflexion » (chaîne de pensée étendue avant de répondre), mais aucun benchmark dédié ne compare la vitesse réflexion activée/désactivée ni ne mesure les débits de génération des tokens de réflexion. L'observation connexe principale : deux modèles ont obtenu un score faible aux tests de qualité parce que `think:false` n'était pas respecté — les tokens de réflexion consommaient le budget de sortie. Un benchmark de raisonnement dédié aiderait à quantifier l'impact pratique des tokens de réflexion sur ce matériel.
- **Retard du backend Ollama.** Comme documenté au §4.10, Ollama embarque un backend Vulkan llama.cpp en retard sur le HEAD amont. Compiler llama.cpp depuis HEAD donne **+45 % de vitesse de génération sur le Qwen MoE en contexte 4K** et **+7 % sur les modèles denses** (mesuré face à Ollama 0.18 ; probablement similaire sur 0.20 puisque les vitesses de génération sont inchangées). L'écart spécifique au Qwen MoE suggère que les optimisations récentes de shaders Vulkan ne sont peut-être pas encore dans la copie vendue par Ollama. Cependant, les versions récentes de llama.cpp (b8400+) font planter le système en contexte 32K à cause de l'augmentation de l'usage mémoire Vulkan — les optimisations qui ont à peu près doublé la TG ont aussi augmenté l'empreinte mémoire au-delà de la limite de 16 Go d'UMA. Les versions plus anciennes (b8200) gèrent toute la plage jusqu'à 64K et sont 10 à 58 % plus rapides qu'Ollama sur les grands contextes, mais ~45 % plus lentes en 4K. Voir §4.10/§4.10a pour la comparaison complète des versions. Tous les chiffres de tok/s de ce document sont des mesures Ollama — le potentiel réel du matériel varie selon la version de llama.cpp et la taille du contexte.
- **Le support des modèles par llama.cpp b8200 est limité.** La compilation b8200 précède le support des architectures gemma3, gemma4 et qwen3.5. Sur les 8 modèles représentatifs testés, 3 n'ont pas pu se charger du tout. Les tests de qualité, de vision, de démarrage à froid et de contexte rempli avec du texte réel sont propres à Ollama et ne peuvent pas être reproduits directement avec llama-bench (qui mesure la vitesse brute PP/TG, pas la qualité du chat ni le comportement de l'API).

### 4.10 Ollama vs llama.cpp amont — analyse du surcoût Vulkan

Une comparaison contrôlée a été réalisée entre Ollama 0.18.0 et le HEAD amont de llama.cpp (commit `6b949d1`) compilé depuis les sources sur l'appareil avec `-DGGML_VULKAN=ON`. Tous les tests sont exécutés après un redémarrage à froid, services désactivés, caches vidés entre les tests, protection OOM activée (`oom_score_adj=-1000`). *Note : cette comparaison précède la mise à niveau vers Ollama 0.20. Le re-benchmark 0.20 (§4.1) montre des vitesses de génération inchangées par rapport à 0.18 (±0,1 % en moyenne), donc l'écart de surcoût persiste probablement.* Gemma 4 a été testé séparément avec llama.cpp HEAD `b7ad48e` (support de l'architecture Gemma 4 ajouté dans #21406).

**Mise à jour :** le plantage à 32K semble être **spécifique à une version** plutôt qu'une limitation intrinsèque. Les tests de llama.cpp b8200 (`541bf37`) montrent que le contexte 32K fonctionne sans plantage — le système reste stable avec ~300 MiB libres. Entre b8200 et b8400 (~85 commits), les optimisations du backend Vulkan ont à peu près doublé la vitesse de génération en 4K (43→78 tok/s) mais augmenté l'usage mémoire assez pour dépasser les 16 Go d'UMA en 32K. Cela ressemble à un compromis vitesse-mémoire plutôt qu'à un avantage intrinsèque d'Ollama.

**Mise à jour :** le plantage à 32K semble être **spécifique à une version** plutôt qu'une limitation intrinsèque. Les tests de llama.cpp b8200 (`541bf37`) montrent que le contexte 32K fonctionne sans plantage — le système reste stable avec ~300 MiB libres. Entre b8200 et b8400 (~85 commits), les optimisations du backend Vulkan ont à peu près doublé la vitesse de génération en 4K (43→78 tok/s) mais augmenté l'usage mémoire assez pour dépasser les 16 Go d'UMA en 32K. Cela ressemble à un compromis vitesse-mémoire plutôt qu'à un avantage intrinsèque d'Ollama.

**Méthodologie :** llama-bench avec `-r 1 -fa 1 -ctk q4_0 -ctv q4_0 -ngl 99` (une seule répétition, flash attention, cache KV quantifié). Ollama avec les réglages correspondants : `OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q4_0 OLLAMA_CONTEXT_LENGTH=65536`. Mêmes fichiers de modèles (liens physiques vers les blobs d'Ollama). Redémarrage à froid, aucun autre processus en cours.

**Vitesse de génération (tok/s) :**

| Modèle | Contexte | llama.cpp TG | Ollama TG | Surcoût |
|-------|--------:|-------------:|----------:|---------:|
| Qwen3 MoE 30B-A3B IQ2_M (10,1 Go) | 4K | **84,3** | 58,3 | 1,45× |
| Qwen3 MoE 30B-A3B IQ2_M | 16K | **84,7** | 49,0 | 1,73× |
| Qwen3 MoE 30B-A3B IQ2_M | 32K | ☠ plantage† | 39,2 | — |
| Qwen3 MoE 30B-A3B IQ2_M | 64K | ☠ plantage† | 28,7 | — |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 4K | **43,0** | 58,3 | 0,74× |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 32K | **43,0** | 39,2 | **1,10×** |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 64K | **43,0** | 28,7 | **1,50×** |
| DeepSeek-R1 14B Q4_K_M (8,4 Go) | 4K | **29,0** | 27,2 | 1,07× |
| DeepSeek-R1 14B | 16K | **29,0** | — | — |
| DeepSeek-R1 14B | 32K | ☠ plantage† | 20,9 | — |
| Gemma 4 26B Q3_K_M (11,6 GiB) | 4K | 0,07†† | **39,0** | 0,002× |

† Avec llama.cpp HEAD (b8400+) — le plantage à 32K est spécifique à la version. Voir les lignes b8200 et la note de mise à jour ci-dessus.

†† Le déport GPU Vulkan semble non fonctionnel — llama.cpp produit 0,07 tok/s de TG contre 11,4 tok/s en CPU seul (ngl=0). Voir le constat 6 ci-dessous.

**Vitesse de traitement de l'invite (tok/s) :**

| Modèle | Contexte | llama.cpp PP | Ollama PP | Ratio |
|-------|--------:|-------------:|----------:|------:|
| Qwen3 MoE 30B-A3B IQ2_M | 4K | 285,0 | **316,4** | 0,90× |
| Qwen3 MoE 30B-A3B IQ2_M | 16K | 152,8 | **228,1** | 0,67× |
| Qwen3 MoE 30B-A3B IQ2_M | 32K | ☠ plantage† | **157,4** | — |
| Qwen3 MoE 30B-A3B IQ2_M | 64K | ☠ plantage† | **96,8** | — |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 4K | 306,6 | **316,4** | 0,97× |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 32K | **206,9** | 157,4 | **1,31×** |
| Qwen3.5 MoE 35B-A3B IQ2_M (b8200) | 64K | **152,5** | 96,8 | **1,58×** |
| DeepSeek-R1 14B | 4K | **133,9** | 127,5 | 1,05× |
| DeepSeek-R1 14B | 16K | **82,6** | — | — |
| DeepSeek-R1 14B | 32K | ☠ plantage† | **83,2** | — |
| Gemma 4 26B Q3_K_M | 4K | 1,15†† | **1238** | 0,001× |

**Principaux constats :**

| # | Constat | Résumé |
|:-:|---------|--------|
| 1 | Surcoût TG | b8200 : 1-17 % plus rapide qu'Ollama. HEAD : 45-73 % plus rapide (MoE) mais plante à 32K |
| 2 | Surcoût PP | Ollama 7-32 % plus rapide en prefill (4K-16K) |
| 3 | Grand contexte | b8200 gère les 64K complets ; HEAD plante à 32K (compromis vitesse-mémoire) |
| 4 | TG vs contexte | llama-bench : < 0,3 % de variation TG entre 128 et 64K. Ollama : ~51 % de dégradation |
| 5 | Régression à 64K | Redémarrage à froid : 28,7 tok/s à 64K (contre 0,7 sur un système dégradé) |
| 6 | Gemma 4 | Vulkan de llama.cpp cassé (0,07 tok/s). Ne fonctionne que via Ollama (39 tok/s) |

![llama.cpp vs Ollama — generation speed](images/charts/bench-llamacpp-vs-ollama.png)

<details><summary><b>Constats détaillés (cliquez pour développer)</b></summary>

1. **Le surcoût de génération dépend du modèle et de la version.** HEAD : Qwen MoE 1,45-1,73× (croissant avec le contexte), dense seulement 1,07×. b8200 : 1-17 % plus rapide sur 6 modèles, écart plus grand sur les modèles plus petits/rapides (17 % pour qwen3:4b contre 1 % pour deepseek-r1:14b). Trois architectures (gemma3, gemma4, qwen3.5) ne peuvent pas se charger sur b8200. Le schéma suggère un coût fixe de dispatch Vulkan.

2. **Traitement de l'invite : Ollama est parfois plus rapide.** En 4K-16K, le PP d'Ollama est 7-32 % plus rapide pour le Qwen MoE, ce qui suggère un ordonnancement de lots ou une mise en cache d'invite différent.

3. **Contexte 32K-64K : dépend de la version.** HEAD (b8400+) plante à 32K. b8200 gère toute la plage jusqu'à 64K : 10-31 % plus rapide qu'Ollama à 32K, ~50 % plus rapide à 64K. Les ~85 commits entre b8200 et b8400 ont à peu près doublé la vitesse en 4K mais poussé la mémoire au-delà des 16 Go d'UMA. Voir 4.10a pour le balayage complet.

4. **La TG de llama-bench montre une sensibilité minimale au contexte.** b8200 : 42,9-43,0 tok/s de 128 à 64K tokens (variance < 0,3 %). Les modèles denses confirment : llama3.2:3b et qwen3:8b montrent < 0,2 % de variation de TG à 32K. Ollama se dégrade d'environ 51 % sur la même plage (58 à 29 tok/s), probablement à cause de la pré-allocation de 65K emplacements KV indépendamment de l'usage réel.

5. **Régression à 64K après redémarrage résolue.** 28,7 tok/s à 64K (contre 0,7 sur un système dégradé). Probablement une fragmentation mémoire UMA, pas un bug logiciel.

6. **Gemma 4 MoE : Vulkan de llama.cpp non fonctionnel sur GFX1013.** 0,07 tok/s de TG avec ngl=99 contre 11,4 tok/s en CPU seul (ngl=0). Ollama atteint 39 tok/s grâce à ses shaders embarqués. Gemma 4 est pour l'instant réservé à Ollama sur ce matériel.

</details>

**Reproductibilité :** 3 démarrages à froid, variance TG < 1 %, variance PP jusqu'à 12 % (compilation des shaders Vulkan). Les plantages à 32K sont déterministes avec b8400+ mais absents sur b8200.

### 4.10a Benchmark complet b8200 — mise à l'échelle et limites du contexte

Un balayage complet du contexte a été réalisé avec llama.cpp b8200 (`541bf37`) pour caractériser l'ancien backend Vulkan sur toute la plage de contextes. Tous les tests : une seule exécution, flash attention, cache KV Q4_0, déport GPU complet, services arrêtés, démarrage à froid.

> **Pourquoi llama-bench et non l'API Ollama ?** Ollama embarque son propre binaire llama.cpp — il n'y a pas de moyen simple de le remplacer par b8200. Ces benchmarks utilisent llama-bench directement sur les mêmes fichiers GGUF (liés physiquement au magasin de blobs d'Ollama). llama-bench n'est pas synthétique : `pp65536` traite 65 536 vrais tokens à travers la passe avant complète du modèle. La différence clé avec les tests de contexte rempli d'Ollama (§4.5) est probablement la gestion mémoire : llama-bench alloue le cache KV à la demande pour chaque test, tandis qu'Ollama semble pré-allouer la fenêtre KV complète de 65K emplacements indépendamment de la taille réelle de l'invite. Cela peut expliquer pourquoi la TG de llama-bench montre une sensibilité négligeable au contexte (42,9 tok/s à toutes les tailles testées) tandis que celle d'Ollama se dégrade de 58→29 tok/s — si Ollama paie le coût de bande passante mémoire des 65K emplacements KV même en contexte 4K.

**Balayage du contexte — Qwen3.5 MoE 35B-A3B IQ2_M (10,6 GiB) :**

| Contexte | PP (tok/s) | TG (tok/s) | RAM libre | Temps |
|--------:|-----------:|-----------:|---------:|-----:|
| 128 | 183,9 | 42,9 | 10 GiB | 21 s |
| 256 | 263,7 | 42,9 | 10 GiB | 22 s |
| 512 | 325,8 | 42,9 | 11 GiB | 23 s |
| 1K | 326,0 | 42,9 | 11 GiB | 26 s |
| 2K | 315,7 | 42,9 | 11 GiB | 33 s |
| 4K | 306,6 | 42,9 | 11 GiB | 47 s |
| 8K | 286,6 | 43,0 | 11 GiB | 77 s |
| 16K | 253,8 | 43,0 | 11 GiB | 149 s |
| 32K | 206,9 | 43,0 | ~300 MiB | ~2 h |
| **48K** | **175,5** | **43,0** | **~200 MiB** | ~3 h |
| **64K** | **152,5** | **43,0** | **~190 MiB** | ~4 h |
| 80K | ☠ plantage OOM | — | — | gel du système |

![b8200 context sweep](images/charts/bench-b8200-context-sweep.png)

**Principales observations :**

| # | Observation | Données |
|:-:|-------------|------|
| 1 | TG invariante au contexte | 42,9–43,0 tok/s de 128→64K (variance < 0,3 %) |
| 2 | PP culmine à 512–1K | Pic à 326 tok/s → 152 à 64K (−53 %), linéaire en log(ctx) |
| 3 | 64K = plafond pratique | 80K → plantage OOM. À 64K : ~190 MiB libres sur 14,3 GiB |
| 4 | Compromis vitesse-mémoire | b8200 : lent mais stable jusqu'à 64K. HEAD : 2× plus rapide mais plante à 32K |

**1. La TG est invariante au contexte** — 42,9–43,0 tok/s à toutes les tailles testées, de 128 à 64K. Ollama montre ~51 % de dégradation de TG sur la même plage (58→29 tok/s, mesuré avec un remplissage de 80 % de vrais tokens au §4.5). Cause probable : llama-bench alloue le cache KV à chaque test, tandis qu'Ollama pré-alloue la fenêtre complète de 65K. À 64K, les deux utilisent des tailles de cache KV similaires, et pourtant b8200 reste ~50 % plus rapide (43 contre 29 tok/s) — ce qui suggère que le surcoût d'Ollama n'est pas uniquement lié à l'allocation.

**2. Le PP culmine à 512–1K tokens** (~326 tok/s), puis décline à mesure que la bande passante mémoire devient le goulot d'étranglement. Le PP chute de 53 % du pic à 64K (326→152 tok/s). La courbe est approximativement linéaire en log(contexte).

**3. 64K est le plafond pratique.** 80K fait planter le système (OOM, gel complet). À 64K : ~190 MiB libres — aucune marge pour les ~0,7 GiB de cache KV supplémentaires de 80K. b8200 à 64K est ~50 % plus rapide qu'Ollama en PP comme en TG.

**4. Compromis vitesse vs mémoire :**

| Version | TG @4K | TG @32K | Contexte max | PP @4K |
|---------|-------:|--------:|:-----------:|-------:|
| b8200 (5 mars) | 43 | 43 | **64K** | 326 |
| HEAD (4 avr.) | 78 | ☠ plantage | 16K | 379 |
| Ollama 0.18 | 58 | 39 | 64K | 316 |

b8200 est la seule version de llama.cpp testée qui gère les grands contextes sur ce matériel, mais elle est ~45 % plus lente que HEAD sur les petits contextes.

![Version comparison](images/charts/bench-b8200-version-comparison.png)

![Speed-memory trade-off](images/charts/bench-b8200-speed-memory-tradeoff.png)

**Quantification du cache KV — aucun impact sur la vitesse avec b8200 :**

| Type KV | PP @512 | TG @128 | PP @32K | TG @32K |
|---------|--------:|--------:|--------:|--------:|
| Q4_0 | 325,8 | 42,9 | 206,9 | 43,0 |
| Q8_0 | 326,7 | 43,0 | **225,2** | 42,9 |
| F16 | 327,4 | 43,2 | — | — |

Q8_0 est légèrement *plus rapide* que Q4_0 à 32K (225 contre 207 en PP) — le surcoût de déquantification du Q4_0 dépasse les économies de mémoire. Les trois types KV produisent une TG identique. F16 n'a pas été testé à 32K (provoquerait probablement un OOM à cause d'un cache KV 4× plus grand). **La flash attention est obligatoire** — le KV Q4_0 échoue à créer un contexte sans FA activée.

![KV comparison](images/charts/bench-b8200-kv-comparison.png)

**Constats supplémentaires :**

- **CPU seul (ngl=0) :** TG = 6,1 tok/s — le GPU apporte une accélération de 7×.
- **Flash attention :** aucune différence de vitesse mesurable dans ce test (42,9 tok/s avec et sans FA en KV f16). La FA est requise pour la prise en charge d'un cache KV quantifié.
- **Gemma 4 :** ne peut pas se charger sur b8200 — le support de l'architecture a été ajouté plus tard (après #21406).

**Comparaison multi-modèles b8200 — Ollama vs llama-bench en contexte 4K :**

Pour vérifier si le schéma de surcoût de b8200 se généralise au-delà du Qwen MoE, la même configuration llama-bench a été testée sur plusieurs modèles supplémentaires. Trois architectures (gemma3, gemma4, qwen3.5) n'ont pas pu se charger sur b8200 — leur format GGUF exige un support d'architecture ajouté après la date de compilation de b8200.

| Modèle | Taille | Ollama TG | b8200 TG | Ratio | Notes |
|-------|-----:|----------:|---------:|------:|-------|
| llama3.2:3b | 1,9 GiB | 103,8 | 109,5 | 1,05× | Dense, modèle le plus rapide |
| qwen3:4b | 2,3 GiB | 73,6 | 86,4 | 1,17× | Dense |
| qwen3:8b | 4,9 GiB | 43,1 | 48,3 | 1,12× | Dense |
| deepseek-r1:8b | 4,9 GiB | 43,2 | 48,4 | 1,12× | Dense (distillé DeepSeek-R1) |
| deepseek-r1:14b | 8,4 GiB | 29,0 | 29,2 | 1,01× | Dense |
| Qwen3.5 MoE 35B-A3B | 10,6 GiB | 37,5 | 42,9 | 1,14× | MoE (issu du balayage de contexte) |
| gemma3:4b | 3,2 GiB | — | — | — | Architecture non prise en charge par b8200 |
| qwen3.5:9b | 6,2 GiB | — | — | — | Architecture non prise en charge par b8200 |
| gemma3:12b | 7,6 GiB | — | — | — | Architecture non prise en charge par b8200 |

b8200 est 1 à 17 % plus rapide qu'Ollama sur les modèles qu'il peut charger. Le schéma — écart plus grand sur les modèles plus petits/rapides (17 % pour le 4B contre 1 % pour le 14B) — suggère un coût fixe de dispatch Vulkan. Valeurs TG d'Ollama issues du §4.1 dans des conditions comparables (démarrage à froid, 4K, exécution unique).

**Mise à l'échelle du contexte — modèles denses à 32K (b8200) :**

| Modèle | TG @4K | TG @32K | Variation | PP @4K | PP @32K |
|-------|-------:|--------:|-------:|-------:|--------:|
| llama3.2:3b (1,9 GiB) | 109,5 | 109,4 | −0,1 % | 702,0 | 201,2 |
| qwen3:8b (4,9 GiB) | 48,3 | 48,4 | +0,1 % | 290,4 | 99,8 |
| deepseek-r1:14b (8,4 GiB) | 29,2 | — | OOM | 154,9 | — |

La TG invariante au contexte vaut aussi pour les modèles denses : < 0,2 % de variation entre 4K et 32K. Le PP se dégrade comme prévu (chute de 66–71 %). deepseek-r1:14b (8,4 GiB) n'a pas pu terminer 32K — le total avec le cache KV dépasse le budget UMA.

![PP degradation curve](images/charts/bench-b8200-pp-curve.png)

### 4.10b llama-server b8200 — vérification de la qualité et du contexte rempli

Les benchmarks du §4.10a utilisaient `llama-bench`, qui mesure la vitesse brute d'inférence mais ne peut pas évaluer la qualité de sortie ni utiliser des invites en contexte rempli. Pour combler cette lacune, `llama-server` (également de b8200, `541bf37`) a été utilisé pour exécuter les mêmes tâches de qualité (§4.5a) et tests de contexte rempli (§4.5) sur 3 modèles. La qualité a été testée via l'API brute `/completion` et via le point de terminaison compatible OpenAI `/v1/chat/completions`.

> **Pourquoi b8200 ?** Cette compilation a été figée parce que c'est la dernière version de llama.cpp qui gère un contexte 64K sur ce matériel sans planter (§4.10). Les compilations plus récentes (~b8400+) ont à peu près doublé la vitesse de génération mais dépassent les 16 Go d'UMA à 32K. Les performances Vulkan de llama.cpp changent sensiblement selon la version — ces résultats sont spécifiques à b8200 et peuvent ne pas refléter l'amont actuel.

**Configuration :** llama-server sur le port 18080, `-ngl 99 --flash-attn on -ctk q4_0 -ctv q4_0`, un seul slot (`-np 1`). Ollama arrêté pendant les tests. Serveur redémarré par modèle et par taille de contexte pour les tests de remplissage.

**Comparaison de qualité — `/completion` (brut, sans template de chat) vs API de chat Ollama :**

| Tâche | MoE 35B (Ollama) | MoE 35B (serveur) | Qwen3-8B (Ollama) | Qwen3-8B (serveur) | Llama3.2-3B (Ollama) | Llama3.2-3B (serveur) |
|------|:---:|:---:|:---:|:---:|:---:|:---:|
| Résumé | 3/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| Extraction JSON | 3/3 | 2/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| Rappel de faits | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Suivi d'instructions | 2/3 | 2/3 | 3/3 | 0/3 | 2/3 | 3/3 |
| Arithmétique | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| **Total** | **14/15** | **10/15** | **15/15** | **6/15** | **14/15** | **12/15** |

> L'exécution initiale de test de Qwen3-8B a fait planter le serveur en pleine campagne ; les scores proviennent d'une nouvelle exécution séparée dans la même configuration.

**Pourquoi la qualité chute :** Qwen3 et Qwen3.5 sont des modèles de réflexion. Sans template de chat, le point de terminaison brut `/completion` déclenche des blocs `<think>` qui gonflent le nombre de phrases (le résumé échoue à 11–18 phrases au lieu de 3), enveloppent le JSON dans un préambule de raisonnement (l'extraction ne peut pas être analysée) et génèrent des pseudo-éléments numérotés pendant le raisonnement (le suivi d'instructions compte faux). Les tâches qui vérifient des mots-clés ou des nombres (rappel de faits, arithmétique) réussissent quand même — la bonne réponse apparaît dans la sortie.

Llama3.2-3B n'est pas un modèle de réflexion et obtient 12/15. Le seul échec est l'extraction JSON : le modèle ajoute un texte explicatif après l'objet JSON, rendant la réponse inanalysable.

**Comparaison de qualité — `/v1/chat/completions` (avec template de chat, `/no_think` pour les modèles de réflexion) :**

Pour vérifier si l'écart de qualité est purement un problème de template, les mêmes tâches ont été relancées via le point de terminaison `/v1/chat/completions`. Les modèles de réflexion recevaient un message système `/no_think` pour supprimer la chaîne de pensée.

| Tâche | MoE 35B (Ollama) | MoE 35B (chat) | Qwen3-8B (Ollama) | Qwen3-8B (chat) | Llama3.2-3B (Ollama) | Llama3.2-3B (chat) |
|------|:---:|:---:|:---:|:---:|:---:|:---:|
| Résumé | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Extraction JSON | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Rappel de faits | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Suivi d'instructions | 2/3 | 0/3 | 3/3 | 3/3 | 2/3 | 3/3 |
| Arithmétique | 3/3 | 1/3 | 3/3 | 3/3 | 3/3 | 1/3 |
| **Total** | **14/15** | **1/15** | **15/15** | **15/15** | **14/15** | **13/15** |

Qwen3-8B obtient 15/15, exactement comme Ollama. Llama3.2-3B obtient 13–15/15 (l'arithmétique varie selon les exécutions). Le template de chat restaure entièrement la qualité des deux.

Qwen3.5 MoE 35B-A3B n'obtient toujours que 1/15 malgré `/no_think`. Le binaire b8200 est antérieur à la sortie de Qwen3.5, et son template de chat intégré ne supprime pas la réflexion pour cette architecture. Ollama gère correctement le MoE parce qu'il maintient sa propre bibliothèque de templates, mise à jour indépendamment du binaire llama.cpp.

![llama-server b8200 — quality by endpoint](images/charts/bench-b8200-quality-comparison.png)

Le point de terminaison brut `/completion` échoue avec les modèles de réflexion à cause des templates manquants. `/v1/chat/completions` restaure la pleine qualité pour Qwen3-8B et Llama3.2-3B. Le MoE est une limitation du template obsolète de la compilation b8200, pas du backend Vulkan lui-même.

**Vitesse en contexte rempli — llama-server vs Ollama (TG tok/s, 80 % de remplissage, KV Q4_0) :**

| Modèle | Ctx | Ollama TG | Serveur TG | Variation | Notes |
|-------|----:|:---------:|:---------:|:------:|-------|
| Qwen3.5 MoE 35B-A3B | 4K | 35,7 | 39,8 | **+11 %** | |
| Qwen3.5 MoE 35B-A3B | 8K | 34,2 | 39,4 | **+15 %** | |
| Qwen3.5 MoE 35B-A3B | 16K | 31,9 | 37,6 | **+18 %** | Maximum pour le serveur |
| Qwen3.5 MoE 35B-A3B | 32K | 27,9 | ☠ OOM | — | Le serveur pré-alloue le KV → OOM |
| Qwen3-8B | 4K | 39,1 | 41,8 | **+7 %** | |
| Qwen3-8B | 8K | 35,4 | 37,8 | **+7 %** | |
| Qwen3-8B | 16K | 29,5 | 30,8 | **+4 %** | |
| Qwen3-8B | 32K | 21,6 | 22,7 | **+5 %** | Le serveur gère 32K |

> Toutes les valeurs du serveur sont mesurées après une requête de préchauffage pour éviter que la compilation à froid des shaders Vulkan n'affecte les résultats.

![llama-server vs Ollama — filled-context TG](images/charts/bench-b8200-server-vs-ollama.png)

> llama-server avec Qwen3.5 MoE 35B-A3B ne démarre pas en contexte 32K/64K : le modèle de 10,6 GiB + le cache KV Q4_0 de 32K pré-alloué dépassent le budget UMA utilisable de 14,3 GiB. Ollama gère 64K avec le même modèle (§4.5), probablement grâce à une allocation KV paresseuse. llama-bench (§4.10a) gère aussi 64K — il alloue le KV à chaque test plutôt qu'à l'avance. Cela confirme l'hypothèse de pré-allocation du KV du §4.10a.

> Llama3.2-3B omis : TG anormalement basse (~20 tok/s contre 88 tok/s pour Ollama à 4K rempli). Pendant les tests de qualité sur la même instance de serveur, la TG a commencé à 105 tok/s puis s'est dégradée à ~21 tok/s après plusieurs invites — probablement un problème d'état du serveur dans le point de terminaison `/completion` à slot unique de b8200. Le modèle lui-même n'est pas affecté (llama-bench montre 109,5 tok/s).

**Prefill (PP tok/s) — llama-server vs Ollama :**

| Modèle | 4K rempli | 8K rempli | 16K rempli | 32K rempli | Dégradation |
|-------|--------:|--------:|---------:|---------:|:-----------:|
| MoE 35B (serveur) | 280 | 277 | 261 | — | −7 % (4K→16K) |
| MoE 35B (Ollama) | 239 | — | 215 | 182 | −24 % (4K→32K) |
| Qwen3-8B (serveur) | 266 | 238 | 195 | 136 | −49 % (4K→32K) |
| Qwen3-8B (Ollama) | 225 | — | 158 | 111 | −51 % (4K→32K) |

> Valeurs PP d'Ollama issues du §B5.4. Le PP du MoE via le serveur est 17 % plus élevé qu'Ollama à 4K (280 contre 239), ce qui est cohérent avec le schéma de surcoût du §4.10. Le PP de Qwen3-8B sur le serveur est 18 % plus élevé à 4K (266 contre 225). Les deux se dégradent de façon monotone avec la taille du contexte.

**Principaux constats :**

| # | Constat | Impact |
|:-:|---------|--------|
| 1 | TG de llama-server 4–18 % plus rapide qu'Ollama | Confirme la mesure de surcoût du §4.10a sur des charges réelles |
| 2 | L'écart du MoE s'élargit avec le contexte (11 %→18 %) | 3 points de données ; le surcoût d'Ollama semble partiellement dépendant du contexte |
| 3 | Le contexte max du MoE est 16K sur llama-server | Le cache KV pré-alloué limite les grands contextes. Ollama gère 64K+ |
| 4 | L'API de chat restaure la qualité | `/v1/chat/completions` + `/no_think` : Qwen3-8B 15/15, Llama 13–15/15. MoE limité par le template de b8200 |
| 5 | Qwen3-8B gère 32K sur llama-server | Un modèle plus petit (4,9 GiB) laisse de la place pour le cache KV |

**llama.cpp doit-il remplacer Ollama pour les scripts et les chats ?**

Pas sur ce matériel. Le point de terminaison `/v1/chat/completions` restaure la qualité pour Qwen3-8B (15/15) et Llama3.2-3B (13–15/15), mais le MoE échoue toujours à cause du template obsolète de b8200. Ollama apporte :
- **Gestion des templates de chat** — les templates de b8200 précèdent Qwen3.5 ; Ollama gère correctement tous les modèles
- **Allocation KV paresseuse** — permet un contexte 64K avec le MoE (llama-server plafonne à 16K)
- **Gestion des modèles** — téléchargement automatique, changement, keep-alive, minuteries de déchargement
- **Mode démon** — intégration systemd, supervision de santé, rechargement à chaud

L'avantage de vitesse TG de 11 à 18 % est réel mais insuffisant pour compenser ces fonctionnalités. b8200 ne peut pas charger les architectures plus récentes (gemma3, gemma4, qwen3.5) non plus — tout déploiement de llama.cpp sur cette compilation serait limité aux modèles sortis avant elle. La compilation HEAD prend en charge ces modèles mais plante au-delà de 16K de contexte (§4.10).

Pour le traitement par lots en 4K–16K avec des modèles pris en charge, llama-server b8200 offre un avantage de vitesse mesurable. Pour le chat généraliste et les scripts, Ollama reste le choix pratique.

> **Revoir ces benchmarks.** Le backend Vulkan de llama.cpp est en développement actif. Entre b8200 et HEAD (~200 commits d'écart), la vitesse de génération a à peu près doublé tandis que l'usage mémoire a augmenté assez pour casser les grands contextes. Les performances sur GFX1013 ont changé sensiblement sur cette plage. Un nouveau benchmark après quelques mois de développement amont serait utile — surtout si les nouvelles compilations résolvent le compromis mémoire-vitesse ou améliorent la couverture des architectures.

---

# `PARTIE II` — Pile IA

## 5. Bot de chat Discord

La BC-250 fait tourner un assistant IA personnel sur Discord — sans passerelle LLM, sans framework d'agent. `queue-runner.py` est à la fois l'ordonnanceur de tâches et le bot : il maintient la connexion à la passerelle Discord avec `discord.py` et parle à llama-swap en HTTP, si bien que chaque interaction LLM se produit dans un seul processus.

```
  Discord --> discord.py (queue-runner) --> llama-swap :8080 --> llama.cpp (Vulkan GPU)
                     |
                     +-- chat worker thread (independent of the cron scheduler)
```

> **Logiciels :** discord.py 2.x · llama-swap + llama.cpp (Vulkan) · queue-runner v10
>
> Signal était le transport jusqu'à la v9 ; la migration est documentée dans [`MIGRATION_V7_V9.md`](MIGRATION_V7_V9.md). Les *alertes* de tâches (correspondances de carrière, résumés) peuvent toujours être livrées via Signal — voir `profile.json` et §7.

### 5.1 Pourquoi pas OpenClaw

OpenClaw était la passerelle d'origine (v2026.2.26, Node.js). Elle a été remplacée parce que :

| Problème | Impact |
|---------|--------|
| **~700 Mo de RSS** | Sur un système de 16 Go, cela représente 4,4 % de la RAM consommée par une couche de routage |
| **15+ secondes de surcoût par tâche** | Mise en place du tour d'agent, résolution des outils, injection de l'invite système — pour chaque tâche cron |
| **Routage de modèles peu fiable** | Les chaînes de repli et les cascades de délais provoquaient des erreurs « fetch failed » de 5 min |
| **Pas de support des sous-processus** | Impossible d'exécuter directement des scripts Python/bash — il fallait passer par l'agent |
| **Invite système de 9,6K** | Impossible de la réduire sous ~4K tokens sans casser le dispatch des outils |
| **Processus orphelins** | Les enfants de signal-cli survivaient aux tués OOM de la passerelle, en tenant le port 8080 |

Le remplacement : queue-runner parle à Discord et à llama-swap directement, sans aucun framework d'agent entre les deux.

> Voir [Annexe A](#appendix-a--openclaw-archive) pour la configuration OpenClaw d'origine.

### 5.2 Configuration Discord et commandes slash

Le bot est une application Discord standard. Créez-la sur le [Developer Portal](https://discord.com/developers/applications), activez **Message Content Intent** et invitez-la sur votre serveur. Remplissez ensuite `.env` :

```ini
DISCORD_TOKEN="..."          # bot token
DISCORD_OWNER_ID="..."       # the ONLY user the bot will listen to
DISCORD_GUILD_ID=""          # optional: sync slash commands to one guild instantly
CHAT_STREAMING="1"           # stream the answer into the message as it is generated
```

`DISCORD_OWNER_ID` constitue tout le modèle de contrôle d'accès : `on_message` ignore tout autre auteur, et l'arbre de commandes slash les rejette aussi (§5.2.1). Un message dans un canal principal obtient son propre fil créé automatiquement (archivé après 60 min d'inactivité) afin que les conversations restent séparées — comme une salle de chat par sujet.

#### 5.2.1 Commandes slash

Publiées une fois par processus à la connexion. Une synchronisation de guilde (`DISCORD_GUILD_ID`) apparaît instantanément ; une synchronisation globale peut prendre jusqu'à une heure pour se propager.

| Commande | Ce qu'elle fait |
|---------|--------------|
| `/estado` | Mode, modèle de chat, état du streaming, tâche active, file de chat, médias différés, approbations en attente, santé de llama-swap, modèles disponibles |
| `/modo <asistente\|inteligente\|dormir>` | Change de mode de façon déterministe (même effet que les mots-clés du §5.12, sans deviner) |
| `/imagen <prompt>` | Génère une image dans un nouveau fil |
| `/investigar <consulta>` | Session de recherche approfondie dans un nouveau fil |
| `/olvidar <clave>` | Supprime une préférence enregistrée |
| `/ayuda` | Liste des commandes |

Les commandes lourdes ne tournent jamais sur la boucle d'événements Discord : `/imagen` et `/investigar` diffèrent l'interaction et confient le travail au thread de chat (§5.3), afin qu'une image d'une minute ou une session de recherche de trente minutes ne puisse pas figer le bot.

### 5.3 Architecture du chat

L'ordonnancement et le chat tournent dans **deux threads indépendants**. C'est la décision de conception centrale : l'ordonnanceur doit exécuter de longues tâches, le bot doit rester réactif, et aucun ne doit bloquer l'autre.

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

- **Une longue tâche ne peut plus rendre le bot muet.** Avant la v10, l'ordonnanceur appelait la boucle de chat *entre* les tâches, si bien qu'un `career-scan` de deux heures signifiait deux heures de silence.
- **Un tour lent ne peut plus bloquer l'ordonnanceur.** Une conversation à outils en plusieurs rounds monopolisait auparavant la boucle partagée pendant des minutes.
- **`_job_active` protège le GPU.** La génération de médias doit arrêter llama-swap pour libérer la VRAM. Pendant qu'une tâche tourne, les demandes d'image sont mises en file au lieu d'être lancées — auparavant, cela aurait tué l'inférence de la tâche en cours.
- **La réponse est diffusée en flux.** Les tokens sont écrits dans le message Discord à mesure qu'ils arrivent (modifications limitées à `STREAM_EDIT_INTERVAL_S`, 2 s par défaut, pour rester sous la limite Discord d'environ 5 modifications/5 s par message). Quand une directive `EXEC` apparaît en plein flux, le message bascule sur une courte ligne d'état au lieu de laisser fuiter la syntaxe brute des outils ; si le flux se casse, il revient à une requête unique, si bien qu'une réponse n'est jamais perdue.
- **Les modèles de raisonnement sont visibles pendant qu'ils réfléchissent.** gemma-4, qwen3.x et leurs semblables diffusent leur chaîne de pensée sous forme de deltas `reasoning_content` *avant* le premier token de réponse. Ces deltas ne font pas partie de la réponse, mais le texte provisoire affiche désormais `🧠 pensando… (N chars)`, rafraîchi au plus toutes les 2 s, et s'efface dès que le vrai contenu commence — sinon une longue réflexion ressemble exactement à un bot bloqué.
- **L'historique est fenêtré.** Les 8 derniers tours sont conservés mot pour mot ; les plus anciens sont condensés en un résumé compact. Sur une machine où le prefill est le goulot d'étranglement, c'est ce qui garde les longs fils exploitables.

**Paramètres clés :**

| Réglage | Valeur | Objectif |
|---------|:-----:|---------|
| `LLM_MODEL` (.env) | *p. ex.* gemma4-12b-q3 | Modèle de chat principal — doit correspondre à un nom dans le `config.yaml` de `llama-swap` |
| `CHAT_STREAMING` | 1 | Diffuser dans le message (0 = un seul envoi par tour) |
| `STREAM_EDIT_INTERVAL_S` | 2.0 | Secondes minimales entre deux modifications du message |
| `CHAT_HISTORY_MAX_MB` | 100 | Plafond souple de l'historique de chat ; les fils les moins récemment utilisés sont évincés |
| `SIGNAL_CHAT_MAX_EXEC` | 15 | Nombre maximal de commandes shell par tour |
| `SIGNAL_EXEC_TIMEOUT_S` | 30 | Délai d'expiration par commande |
| `SIGNAL_MAX_REPLY` | 2000 | Limite de caractères d'un message Discord |
| `USEFUL_HOURS_START` / `_END` | 9 / 21 | Les tâches sont suspendues pendant ces heures (§5.12) |

### 5.4 Utilisation des outils — EXEC

Le LLM demande des commandes shell avec une ligne de la forme `EXEC: <command>`. queue-runner les intercepte, les exécute, renvoie la sortie dans la conversation et laisse le LLM synthétiser une réponse finale :

```
  User: "how's the disk looking?"
  LLM:  EXEC: df -h /opt
  Runner: runs it → feeds the output back
  LLM:  "Root is 67% full — 148G free on the 475GB NVMe."
```

Jusqu'à 15 commandes par tour (`SIGNAL_CHAT_MAX_EXEC`), 30 s chacune (`SIGNAL_EXEC_TIMEOUT_S`). Outre le shell, le modèle dispose des commandes média (§5.5), des commandes de mémoire et de compétences (§5.10), et de `tool-help <name>` pour la syntaxe à la demande.

**La liste d'autorisation est en refus par défaut.** Seuls les binaires inscrits s'exécutent, les métacaractères du shell sont rejetés, `cat`/`ls` sont confinés à `/opt/netscan` et `/tmp` (sinon `cat /proc/self/environ` divulguerait le token du bot), `python3` et `bash` ne peuvent exécuter que des scripts sous `/opt/netscan`, et `curl` ne peut pas écrire sur disque ni lire d'options depuis un fichier — ce qui ferme la chaîne `curl -o payload.sh <url>` + `bash payload.sh`. Les noms sensibles (`.env`, `.git`, `id_rsa`, `chat-history.json`) sont rejetés composant par composant.

**Et chaque commande tourne désormais sous des limites de ressources** (`netscan/exec_policy.py`). La liste d'autorisation décide *ce qui* peut s'exécuter ; celle-ci décide *combien* cela peut consommer, ce que la liste seule ne peut pas faire : un script approuvé avec une boucle emballée pouvait auparavant manger tout le pool unifié de 16 Go et entraîner llama.cpp dans sa chute. Chaque `EXEC` passe par `prlimit` avec `RLIMIT_AS` (`EXEC_LIMITS_MB`, 2 Go par défaut), `RLIMIT_CPU` (`EXEC_CPU_S`, aligné sur le délai de 30 s), `RLIMIT_NPROC` et `RLIMIT_FSIZE`. Si `prlimit` manque, le bot consigne un avertissement une fois et continue sans plafonds.

Deux autres réglages, tous deux optionnels : `netscan/exec-policy.json` étend la liste d'autorisation **de façon déclarative** (chaque entrée porte son `why`, si bien que l'extension est auditable sans toucher au code), et `EXEC_SANDBOX=1` envoie les commandes d'interpréteur à podman à la place — rootfs en lecture seule, `SCRIPT_ROOT` monté sur `/work`, pas de réseau, utilisateur non privilégié, mémoire et CPU plafonnés. Le bac à sable est désactivé par défaut car il exige une image contenant les dépendances des scripts ; le mécanisme de limites ci-dessus ne nécessite que `util-linux`. Chaque exécution peut être journalisée en JSONL avec `EXEC_AUDIT_LOG`.

#### 5.4.1 L'auto-modification est soumise à approbation

Le modèle peut proposer des changements à sa propre installation, mais rien n'est appliqué sans un clic humain :

- `propose-script "summary" "why" <code>` — un nouveau script, vérifié syntaxiquement, enregistré dans `data/pending-scripts/`.
- `edit-file <path>` — un SEARCH/REPLACE chirurgical ou une réécriture complète, prévisualisé sous forme de diff.

Les deux arrivent sous forme d'embed Discord avec les boutons **Aprobar / Rechazar / Preguntar**. L'état en attente est persisté sur disque (`data/pending-scripts/`, `data/pending-edits/`) et les boutons sont réenregistrés à chaque connexion, si bien qu'une approbation survit à un redémarrage ou à une reconnexion ; les propositions expirent après 24 h. Une application échouée conserve la proposition pour un nouvel essai au lieu de la perdre.

### 5.5 Image, vidéo et upscale via le chat

Demandez dans le fil, ou utilisez `/imagen <prompt>`. Le modèle émet `EXEC: generate-image <prompt>` (ou `edit-image`, `upscale-image`, `generate-video`) et queue-runner s'en charge de façon synchrone :

1. Arrêter llama-swap — le modèle de diffusion a besoin de la VRAM
2. Exécuter `sd-cli` avec le modèle d'image préféré (§6.1 : Z-Image Turbo, sinon Qwen-Image 2.1, sinon HiDream-O1, sinon FLUX)
3. Envoyer l'image dans le fil, plus un upscale 4× ESRGAN (omis pour Z-Image, qui rend déjà en 1024)
4. Redémarrer llama-swap et attendre que le LLM réponde à nouveau

**Modèle par requête :** `SD_IMAGE_MODEL` (`.env`) définit le défaut ; `auto` préfère **Z-Image Turbo** quand ses fichiers sont présents. `/imagen` accepte un argument optionnel `modelo` (`auto`, `zimage`, `qwen`, `hidream`, `flux2`) et, en chat simple, un préfixe `@zimage` / `@qwen` / `@hidream` dans l'invite en force un. Demander un modèle dont les fichiers manquent le signale au lieu d'en substituer un autre silencieusement.

Le bot ne peut pas discuter pendant cette exécution, ce qui explique précisément pourquoi le travail média est refusé ou différé dès qu'une tâche cron est active (§5.3) plutôt que d'arrêter llama-swap en dessous.

**Édition d'image :** joignez une photo avec une instruction d'édition (« rends-la cyberpunk », « ajoute un chapeau »), ou utilisez `edit-image`. Qwen-Image 2.1 est l'éditeur (édition native par instruction) ; il a besoin du projecteur vision (`SD_QWEN_VISION`), et sans lui le bot se rabat sur HiDream ou FLUX.1-Kontext. La référence conserve son **propre rapport d'aspect**, mis à l'échelle pour que le grand côté fasse `SD_QWEN_EDIT_SIZE` (512 par défaut) et aligné sur des multiples de 32 ; `SD_QWEN_EDIT_SQUARE=1` rétablit l'ancien écrasement carré. L'édition a ses propres `SD_QWEN_EDIT_CFG_SCALE` / `SD_QWEN_EDIT_STEPS` car elle ne veut pas les valeurs de génération. Voir §6.2 pour une démo (Sonic → Shadow the Hedgehog).

**Vidéo :** `generate-video <prompt>`, éventuellement avec une image jointe pour l'image-vers-vidéo (WAN 2.2, passe double high-noise + low-noise). Les tailles de modèles, budgets VRAM et temps se trouvent au §6.

**Upscale ESRGAN :** les images générées sont automatiquement agrandies 4× avec `RealESRGAN_x4plus` et les deux versions sont envoyées — Z-Image Turbo fait exception (il rend déjà en 1024, donc une passe 4× donnerait 4096 px). Toute photo jointe peut aussi être agrandie séparément.

> ⚠️ **Bug GFX1013 :** `sd-cli` se bloque après avoir écrit l'image de sortie (nettoyage Vulkan). queue-runner surveille le fichier et tue le processus.

### 5.6 Personnalité — « Clawd »

L'invite système fixe le ton : un collègue senior en systèmes / Linux embarqué — direct, technique, concis, sans politesses artificielles — répondant en espagnol sauf demande contraire. Il connaît le contexte professionnel d'AK et, surtout, il lui est **interdit de l'inventer** : l'historique professionnel et les faits du CV sont lus à la demande depuis `profile.json` et `cv_master.md` via `EXEC`, si bien que le bot n'a aucune excuse pour halluciner un intitulé de poste.

Les préférences mémorisées, leçons et corrections sont injectées sous forme de profil compact (§5.10). L'invite elle-même vit dans `queue-runner.py` ; le caractère durable vient de `data/clawd-memory.json`, pas du code.

### 5.7 Temps de réponse

| Scénario | Latence |
|----------|:-------:|
| Réponse texte (à chaud) | 10–30 s |
| Raisonnement complexe avec outils | 1–5 min |
| Démarrage à froid (rechargement du modèle) | 30–60 s |
| Transcription de note vocale (≤ 40 s) | 3–5 s |
| Analyse vision (photo → description) | ~40–80 s |
