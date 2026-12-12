# Assistant BC-250

Un assistant IA local qui tourne sur un **AMD BC-250** (16 Go de mémoire unifiée,
Vulkan/RADV) : chat, outils, mémoire à long terme, tâches planifiées, génération d'images et de
vidéos, transcription audio, PDF/OCR et une interface **Discord ou Signal** — le tout sur la
carte, sans cloud.

> **Basé sur le travail BC-250 d'[akandr](https://github.com/akandr).** Ce dépôt est né de ce
> projet et est désormais maintenu comme un assistant à part : les notes matérielles héritées,
> les expérimentations Ollama et le catalogue de benchmarks ont été retirés de la documentation
> volontairement. Ce qui suit décrit **cet** assistant.

> Langues : [English](Readme.md) · [Español](Readme.es.md) · [Deutsch](Readme.de.md) · **Français**

---

## 1. Présentation

Le BC-250 est une carte de minage autour de l'APU AMD Cyan Skillfish (Zen 2 + GFX1013, classe
RDNA2, 16 Go de GDDR6 partagés entre CPU et GPU). Ce logiciel en fait un assistant auto-hébergé
avec un point d'accès compatible OpenAI sur `:8080` et une interface de chat.

Il n'utilise **pas** Ollama. Le seul chemin d'inférence est :

```
chat / jobs ──> llama-swap (:8080) ──> llama.cpp (Vulkan)
                                   └─> PreonStar (option, BCQ)
```

Le reste (prompts, outils, mémoire, planification) vit dans `queue-runner.py`.

## 2. Fonctionnalités

- **Chat avec outils.** Le modèle exécute un ensemble borné de commandes `EXEC:` (fichiers,
  recherche, mémoire, médias), propose des modifications de fichiers et des scripts, et demande
  approbation.
- **Mémoire à long terme.** Préférences, leçons et corrections persistent entre les sessions ;
  le bot les résume pour économiser du contexte.
- **Tâches planifiées.** `jobs.json` lance des scrapers, digests, moniteurs et analyses via
  cron, avec timeouts, `only_if` et `dedupe`.
- **Médias.** Images (stable-diffusion.cpp : Z-Image Turbo, Qwen-Image, HiDream, FLUX), vidéo
  (WAN), agrandissement, audio (whisper.cpp) et PDF texte/OCR.
- **Recherche.** Agent de recherche approfondie sur une instance locale de **SearXNG**.
- **Deux interfaces.** Discord (commandes slash, boutons, fils, streaming) et **Signal** (texte
  brut, mêmes jobs et rapports), ou les deux.
- **Quatre langues.** Anglais, espagnol, allemand, français, choisies à l'installation.
- **Trois modes.** assistant, smart et sleep, avec nettoyage automatique VRAM/RAM.

## 3. Prérequis

- AMD BC-250, 16 Go UMA, Vulkan fonctionnel (RADV). ROCm n'est pas utilisé : ~2× plus lent ici.
- Alpine Linux (OpenRC), ou Arch/CachyOS/Fedora (systemd).
- ~50 Go libres pour les modèles.
- TTM réglé à `pages_limit=4194304` (l'installateur le fait ; sinon les gros modèles ne
  rentrent pas).

## 4. Installation

```bash
git clone <ce-depot> bc250-config
cd bc250-config
sudo ./install.sh install      # paquets, llama.cpp, llama-swap, services
sudo ./install.sh configure    # langue, transport, jeton, modèles, .env
```

Le menu du moteur propose aussi **[4] PreonStar only** : llama.cpp est entièrement ignoré et
llama-swap sert de proxy à `p36-server` (même API sur `:8080`). Utile si le modèle BCQ est le
seul moteur souhaité ; llama.cpp peut être ajouté ensuite avec `install.sh switch-llama`.

`install` ne fait que **compiler** le moteur PreonStar. Le modèle BCQ (~23 Go) est téléchargé
plus tard par `configure` (après le jeton Hugging Face) puis ajouté à llama-swap par
`configure-models`, où vous choisissez le contexte de chaque entrée.

`install.sh` est **uniquement en anglais** et pose deux questions produit :

```
Bot language:     [1] English [2] Deutsch [3] Español [4] Français
Chat transport:  [1] Discord [2] Signal [3] Both
```

Commandes utiles :

```bash
sudo ./install.sh configure-models   # uniquement le menu des modèles llama-swap
sudo ./install.sh preonstar          # moteur PreonStar + Qwen4 BCQ (option)
sudo ./install.sh sync               # met à jour scripts + locales, redémarre queue-runner
sudo ./install.sh update             # pull + rebuild llama.cpp/llama-swap
```

## 5. Modèles

Les GGUF vont dans `/opt/llama-models` ; le menu écrit une entrée par modèle dans
`/opt/llama-swap/config.yaml` avec `--port ${PORT}`. Changez de modèle par nom via l'API, ou
modifiez `LLM_MODEL` dans `.env` et redémarrez `queue-runner`. llama-swap décharge le modèle
courant avant le suivant : deux modèles ne tiennent jamais ensemble dans 15,2 Gio.

Mesuré sur un BC-250 (40 CU, Vulkan) :

| Modèle | Décodage | Prefill | Poids |
|---|---:|---:|---:|
| Qwen3.8 27B dense (IQ3) | 17,2 t/s | 112 t/s | 9,7 Gio |
| Gemma 4 12B (Q4) | 34,7 t/s | 320 t/s | 6,9 Gio |
| Qwen3.6 35B-A3B MoE (Q2_K) | 75,8 t/s | 567 t/s | 12,3 Gio |
| PreonStar Qwen4 35B-A3B BCQ | 93–103 t/s (135–143 avec MTP) | ~1 222 t/s | 12,2 Gio |

### PreonStar (option, moteur séparé)

PreonStar n'est **pas** un fork de llama.cpp et ne lit pas les GGUF quelconques. Il exécute
Qwen4-35B-A3B au **format répertoire BCQ** (un fichier par expert plus une table n-gramme de
10,13 Gio mappée en mémoire), et s'enregistre comme un modèle llama-swap normal.

```bash
sudo ./install.sh preonstar           # moteur + abliterated (non censuré)
sudo ./install.sh preonstar --base    # moteur + variante de base
preonstar-ctl status                  # moteur/modèle/service/mémoire
preonstar-ctl solo                    # benchmark : arrête llama-swap, p36 sur :8080
preonstar-ctl swap                    # retour à llama-swap
```

Par défaut : `--ctx 153600` (150K), `-ctk q4_0 -ctv q4_0`, MTP 5. C'est la limite pratique avec
MTP (~150–160K) ; sans MTP ~192K. Logiciel alpha.

**Contexte différent par mode.** llama-swap ne peut pas changer `--ctx` sur un processus en
cours. Ajoutez le même modèle deux fois avec des alias et des rôles différents :

```text
[p1] alias qwen4-bcq-64k   ctx 65536   rôle p   (assistant, MTP on)
[p1] alias qwen4-bcq-130k  ctx 130000  rôle s   (smart,     MTP on)
```

Les deux pointent vers le même répertoire BCQ (pas de poids dupliqués). Assistant charge 64K,
smart précharge 130K ; le changement coûte un rechargement, pas une copie. Même astuce avec
llama.cpp et deux valeurs de `-c` sur le même GGUF.

## 6. Consommation RAM

La mémoire est partagée entre CPU et GPU. **Mesuré sur le BC-250 (2026-12-12)** sans modèle
chargé, Discord seul, SearXNG stabilisé et une session SSH ouverte :

| Composant | RAM |
|---|---:|
| Base Alpine + noyau + `sshd`/réseau/OpenRC | ~270–290 Mo (déduit) |
| `queue-runner` (Python + discord.py) | **~62 Mo** |
| Proxy `llama-swap` (Go) | **~68 Mo** |
| Conteneur SearXNG + podman/conmon | **~153 Mo** |
| **Repos avec SearXNG** (`free -m` used) | **~570 Mo** |
| **Repos sans SearXNG** (mode smart) | **~451 Mo** |
| GTT du GPU au repos | **12 Mo** |
| `signal-cli` (non installé ici) | +80–150 Mo natif · +250–400 Mo JVM (estimation) |

`free -m` affiche ~14,3 Go disponibles ; `used` n'inclut pas le page cache (colonne
`buff/cache`, récupérable). Retirer ~10–15 Mo sans session SSH.

Le modèle est le vrai consommateur : 6,9–12,3 Gio de poids plus le cache KV. À 150K avec KV
`q4_0`, cela fait ~0,75 Gio de plus. La table PLE de PreonStar (10,13 Gio) est un **mmap
fichier** : elle compte comme page cache et se libère sous pression, pas une seconde copie.

Le mode smart arrête SearXNG et vide les caches ; `dormir` arrête llama-swap. Le page cache est
récupérable — ne lisez pas `free -m` comme « occupé ».

Vérifications sur la carte :

```bash
ps -eo pid,rss,comm,args --sort=-rss | head -20
podman stats --no-stream
free -m
```

## 7. Modes

| Mode | Comportement |
|---|---|
| **assistant** | Quotidien. `LLM_MODEL` résident, cron et Discord actifs. |
| **smart** | Mode programmation. Précharge `LLM_SMART_MODEL`, met Discord et cron en pause, arrête SearXNG (~160–220 Mo) et expose le modèle sur `:8080`. Le retour à assistant recharge le modèle léger et relance SearXNG s'il tournait. |
| **sleep** | Arrête llama-swap, libère la VRAM. Les jobs le relancent au besoin. |

Un couvre-feu à 01:00 passe smart en sleep (`SMART_MODE_CURFEW_HOUR`). Les mots-clés de mode
fonctionnent dans les quatre langues ; sur Signal, `mode intelligent` / `mode assistant`
fonctionnent aussi.

## 8. Langues et commandes

`BOT_LANG` choisit la langue de l'interface et celle dans laquelle le LLM écrit. Les commandes
slash la suivent :

| | English | Español | Deutsch | Français |
|---|---|---|---|---|
| État | `/status` | `/estado` | `/status` | `/statut` |
| Mode | `/mode` | `/modo` | `/modus` | `/mode` |
| Image | `/image` | `/imagen` | `/bild` | `/image` |
| Recherche | `/research` | `/investigar` | `/recherche` | `/recherche` |
| Oublier | `/forget` | `/olvidar` | `/vergessen` | `/oublier` |
| Aide | `/help` | `/ayuda` | `/hilfe` | `/aide` |

Changer de langue nécessite un redémarrage de `queue-runner` ; Discord resynchronise les
commandes.

## 9. Transports de chat

### Discord

Jeton et owner ID dans `.env`. Commandes slash, boutons d'approbation, fils et streaming.

### Signal (option)

Utilise un démon local **`signal-cli`** (appareil lié, JSON-RPC sur `127.0.0.1:7583`).
L'installateur crée le service mais ne lie pas le compte :

```bash
signal-cli --data-dir /var/lib/signal-cli -a +VOTRE_NUMERO link -n bc250
# scanner le QR depuis Signal > Appareils liés
rc-service signal-cli start        # ou systemctl start signal-cli
```

Signal n'a ni commandes slash, ni boutons, ni fils, ni édition de messages. Les commandes
deviennent du texte (`status`, `mode intelligent`, `help`, `forget <clé>`, `aprobar <nom>`),
les approbations du texte, les réponses un seul message. Pièces jointes, jobs et rapports
fonctionnent pareil.

`CHAT_BACKEND=discord|signal|both`. En `both`, les rapports vont aux deux et chaque réponse
reste sur son transport d'origine.

## 10. Jobs et rapports

Les jobs sont dans `/opt/netscan/data/jobs.json`. Un job peut écrire un digest Markdown
(`latest-digest.md`) et le déclarer dans `report`, avec `only_if` et `dedupe` optionnels. Les
rapports sont livrés à l'owner via le transport configuré. Les jobs sont en pause hors de
`USEFUL_HOURS_START`/`END` (09:00–21:00) et pendant smart.

## 11. API

llama-swap est compatible OpenAI :

```bash
curl http://localhost:8080/v1/models
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-bcq-abliterated","messages":[{"role":"user","content":"bonjour"}]}'
```

## 12. Exploitation

```bash
rc-service llama-swap status          # Alpine
rc-service queue-runner status
tail -f /opt/netscan/data/queue-runner.log

systemctl status llama-swap queue-runner   # Arch/Fedora
```

Si un service signale un arrêt échoué alors qu'il travaille encore :
`rc-service llama-swap zap && rc-service llama-swap start`. Un « connection reset » de `sshd`
pendant l'échange de clés est généralement une pression mémoire/échec de fork, pas SSH.

## 13. Crédits

- Né du projet BC-250 d'**[akandr](https://github.com/akandr)**. Merci pour le travail matériel
  d'origine.
- llama.cpp (ggml-org et forks), llama-swap (mostlygeek), stable-diffusion.cpp (leejet),
  whisper.cpp, SearXNG, PreonStar/q36 (Trecto34/Ninnix), signal-cli (AsamK).
- Les poids des modèles gardent leurs licences ; les variantes non censurées/abliterated
  relèvent de la responsabilité de l'opérateur.
