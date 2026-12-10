# Serveur IA domestique BC-250

**Un LLM MoE de 35B, la génération d'images/vidéos et un agent Discord sur un AMD BC-250 à 150 $**
— Alpine Linux, OpenRC, llama.cpp (Vulkan), llama-swap, PreonStar (BCQ) en option.

> Autres langues : [English](Readme.md) · [Español](Readme.es.md) · [Deutsch](Readme.de.md)
> Manuel complet en français : [Readme.fr.full.md](Readme.fr.full.md)

---

## 1. Présentation

Le BC-250 est une carte de minage autour de l'APU AMD Cyan Skillfish (Zen 2 + GFX1013, classe
RDNA2, 16 Go de GDDR6 partagés entre CPU et GPU). Avec un BIOS communautaire, c'est une machine
d'inférence bon marché et silencieuse. Ce dépôt installe et fait tourner :

- **llama.cpp** avec Vulkan, derrière **llama-swap** (un point d'accès compatible OpenAI sur `:8080`).
- **PreonStar (p36)** — moteur C99/Vulkan séparé, en option, pour Qwen4-35B-A3B dans son propre
  format **BCQ** : ~150K de contexte avec MTP et ~1 200 t/s de prefill sur cette carte.
- **Agent Discord** (`queue-runner`) avec chat, outils, mémoire à long terme, jobs planifiés,
  images/vidéos (stable-diffusion.cpp), audio Whisper et PDF/OCR.
- **SearXNG** en local (option) pour les jobs de recherche.

Mesures sur un BC-250 (40 CU, Vulkan, 15,2 Gio d'UMA) :

| Modèle | Décodage | Prefill | Mémoire |
|---|---:|---:|---|
| Qwen3.8 27B dense (IQ3) | 17,2 t/s | 112 t/s | 9,7 Gio |
| Gemma 4 12B (Q4) | 34,7 t/s | 320 t/s | 6,9 Gio |
| Huihui Qwen3.6 35B-A3B (Q2_K) | 75,8 t/s | 567 t/s | 12,3 Gio |
| PreonStar Qwen4 35B-A3B BCQ | 93–103 t/s (135–143 MTP) | ~1 222 t/s | 12,2 Gio |

La mémoire est le mur : contexte, cache KV et poids se partagent les mêmes 15,2 Gio. L'installateur
règle TTM (`pages_limit=4194304`), sans quoi rien de gros ne rentre.

## 2. Prérequis

- AMD BC-250 avec BIOS 40 CU (déverrouillage dans `cu-unlock/`), 16 Go d'UMA.
- Alpine Linux (OpenRC) ou Arch/CachyOS/Fedora (systemd).
- Vulkan fonctionnel (RADV). ROCm n'est **pas** utilisé : ~2× plus lent sur cette carte.
- ~50 Go d'espace libre (les modèles dominent).

## 3. Installation

```bash
git clone <ce-depot> bc250-config
cd bc250-config
sudo ./install.sh install      # paquets, llama.cpp, llama-swap, services
sudo ./install.sh configure    # jeton, modèles, langue, .env
sudo ./install.sh configure-models   # uniquement le menu des modèles
```

`install.sh` est **uniquement en anglais**. Il détecte la distribution et crée des services OpenRC
(Alpine) ou des units systemd (Arch/CachyOS/Fedora). Le relancer est sans danger : un `.env`
existant est fusionné, jamais remplacé, et le menu ajoute à `config.yaml` au lieu de le réécrire.

### Langue du bot

Pendant `install`/`configure`, l'installateur demande :

```
Bot language (installer stays in English):
    [1] English (en)
    [2] Deutsch (de)
    [3] Español (es)
    [4] Français (fr)
```

La réponse est stockée dans `BOT_LANG` (`/opt/netscan/.env`, défaut `en`). Elle choisit la langue
de l'interface Discord (commandes, modes, état, erreurs) et demande au LLM de répondre et de
rédiger les rapports dans cette langue. L'installateur reste en anglais.

## 4. Modèles et moteurs

Les modèles sont dans `/opt/llama-models` ; llama-swap les référence dans
`/opt/llama-swap/config.yaml`. Le menu écrit `--port ${PORT}` pour chaque modèle (obligatoire :
llama-server 0.7 utilise 9931 par défaut, alors que llama-swap proxifie vers `${PORT}`).

Changez de modèle par son nom via l'API, ou modifiez `LLM_MODEL` dans `.env` puis redémarrez
`queue-runner`. llama-swap décharge le modèle courant avant de charger le suivant : deux modèles
ne tiennent pas ensemble dans 15,2 Gio.

### PreonStar (option)

PreonStar est un moteur à part, pas un fork de llama.cpp, et ne lit pas les GGUF quelconques. Il
fait tourner Qwen4-35B-A3B au format **répertoire BCQ** (un fichier par expert plus une table
n-gramme de 10,13 Gio mappée en mémoire), propose une variante non censurée (abliterated) et une
variante de base, et s'enregistre comme un modèle llama-swap normal — le bot l'utilise tel quel.

```bash
sudo ./install.sh preonstar           # moteur + modèle abliterated (~23 Go)
sudo ./install.sh preonstar --base    # moteur + modèle de base
sudo ./install.sh preonstar --no-download
preonstar-ctl status                  # moteur/modèle/service/mémoire
preonstar-ctl solo                    # benchmark : arrête llama-swap, p36 sur :8080
preonstar-ctl swap                    # retour à llama-swap
```

Par défaut : `--ctx 153600` (150K), `-ctk q4_0 -ctv q4_0`, MTP 5. C'est la limite pratique avec
MTP (~150–160K) ; sans MTP le modèle atteint ~192K. Logiciel alpha : vérifiez
`preonstar-ctl status` avant de faire confiance à un build frais.

## 5. Modes

Changement par mot-clé ou `/modo` :

| Mode | Comportement |
|---|---|
| **assistant** | Quotidien. Charge `LLM_MODEL`, les cron jobs tournent. |
| **smart** (`intelligent`) | Mode programmation. Précharge `LLM_SMART_MODEL` et le garde en mémoire ; Discord en pause, cron jobs ignorés, modèle exposé sur `:8080`. |
| **sleep** (`veille`) | Arrête llama-swap, libère la VRAM. Les cron jobs relancent le modèle au besoin. |

`LLM_SMART_MODEL` est le modèle auquel vous avez donné le rôle `smart` dans le menu (llama.cpp,
bee.cpp ou PreonStar — llama-swap s'en moque). Un couvre-feu à 01:00 bascule smart en veille
(`SMART_MODE_CURFEW_HOUR`).

## 6. Agent Discord

- Chat en streaming, appels d'outils (`EXEC: ...`), mémoire à long terme et leçons.
- Les commandes slash suivent `BOT_LANG` : `/statut`, `/mode`, `/image`, `/recherche`,
  `/oublier`, `/aide` (espagnol : `/estado`…, anglais : `/status`…, allemand : `/modus`…).
- Jobs planifiés (`jobs.json`) : recherche d'emploi, musique, flux sécurité, digests, météo,
  supervision système, etc. Rapports dans `latest-digest.md`.
- Images/vidéos via stable-diffusion.cpp, audio via whisper.cpp, texte PDF + OCR.

Les jobs sont en pause hors des heures utiles (`USEFUL_HOURS_START`/`END`, 09:00–21:00 par défaut).

### Signal (option)

`CHAT_BACKEND=signal|both` bascule le chat sur un démon local `signal-cli`
(appareil lié, JSON-RPC sur `127.0.0.1:7583`). Pas de commandes slash ni de boutons :
les commandes deviennent du texte (`status`, `mode intelligent`, `help`, `aprobar <name>`),
et la réponse arrive en un seul message. Jobs et rapports utilisent la même file.

## 7. API

```bash
curl http://localhost:8080/v1/models
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-bcq-abliterated","messages":[{"role":"user","content":"hi"}]}'
```

En autonome (`preonstar-ctl solo`), PreonStar parle aussi Anthropic (`/v1/messages`) et Responses
(`/v1/responses`).

## 8. Exploitation

```bash
rc-service llama-swap status          # Alpine
rc-service queue-runner status
tail -f /opt/netscan/data/queue-runner.log

systemctl status llama-swap queue-runner   # Arch/Fedora

sudo ./install.sh update              # pull + rebuild llama.cpp/llama-swap
sudo ./install.sh switch-llama        # rebuild de llama.cpp depuis un autre fork
sudo ./install.sh sync                # copie scripts + locales, redémarre queue-runner
```

Si un service signale un arrêt échoué alors qu'il travaille encore :
`rc-service llama-swap zap && rc-service llama-swap start`. Un « connection reset » de `sshd`
pendant l'échange de clés est généralement une pression mémoire/un échec de fork, pas SSH.

## 9. Documentation

- [Readme.es.md](Readme.es.md) — manuel espagnol complet (matériel, BIOS, unlock CU, benchmarks,
  catalogue de modèles). La référence la plus détaillée.
- [Readme.md](Readme.md) — documentation principale en anglais.
- [Readme.de.md](Readme.de.md) — guide rapide en allemand.
- `cu-unlock/` — déverrouillage BIOS 40 CU.
- `benchmarks/`, `rocm/` — scripts de mesure et notes.

## 10. Crédits

llama.cpp (ggml-org et forks), llama-swap (mostlygeek), stable-diffusion.cpp (leejet),
whisper.cpp, SearXNG, et PreonStar/q36 (Trecto34/Ninnix). Les poids des modèles gardent leurs
propres licences ; les variantes non censurées/abliterated relèvent du choix et de la
responsabilité de l'utilisateur.
