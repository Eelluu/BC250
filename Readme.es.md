# Asistente BC-250

Un asistente de IA local que corre en una **AMD BC-250** (16 GB de memoria unificada,
Vulkan/RADV): chat, herramientas, memoria a largo plazo, tareas programadas, generación de
imagen/vídeo, transcripción de audio, PDF/OCR y una interfaz de **Discord o Signal** — todo en
la placa, sin nube.

> **Basado en el trabajo de [akandr](https://github.com/akandr) sobre la BC-250.** Este
> repositorio nació de ese proyecto y ahora se mantiene como un asistente propio: las notas de
> hardware heredadas, los experimentos con Ollama y el catálogo de benchmarks se han quitado de
> la documentación a propósito. Lo que sigue describe **este** asistente.

> Idiomas: [English](Readme.md) · **Español** · [Deutsch](Readme.de.md) · [Français](Readme.fr.md)

---

## 1. Qué es

La BC-250 es una placa de minería con el APU AMD Cyan Skillfish (Zen 2 + GFX1013, clase
RDNA2, 16 GB de GDDR6 compartidos entre CPU y GPU). Este software la convierte en un asistente
autoalojado con un único endpoint compatible con OpenAI en `:8080` y una interfaz de chat.

**No** usa Ollama. El único camino de inferencia es:

```
chat / jobs ──> llama-swap (:8080) ──> llama.cpp (Vulkan)
                                   └─> PreonStar (opcional, BCQ)
```

El resto (prompts, herramientas, memoria, planificación) vive en `queue-runner.py`.

## 2. Características

- **Chat con herramientas.** El modelo ejecuta un conjunto acotado de comandos `EXEC:`
  (ficheros, búsqueda, memoria, multimedia), propone ediciones y scripts, y pide aprobación.
- **Memoria a largo plazo.** Preferencias, lecciones y correcciones persisten entre sesiones;
  el bot las resume para ahorrar contexto.
- **Tareas programadas.** `jobs.json` lanza scrapers, digests, monitores y análisis con
  horarios cron, timeouts por tarea, `only_if` y `dedupe` para no repetir informes.
- **Multimedia.** Imágenes (stable-diffusion.cpp: Z-Image Turbo, Qwen-Image, HiDream, FLUX),
  vídeo (WAN), escalado, audio (whisper.cpp) y PDF con texto/OCR.
- **Investigación.** Agente de investigación profunda sobre una instancia local de **SearXNG**.
- **Dos interfaces.** Discord (slash commands, botones, hilos, streaming) y **Signal** (texto
  plano, mismos jobs e informes), o ambas a la vez.
- **Cuatro idiomas.** Inglés, español, alemán y francés, elegidos en la instalación.
- **Tres modos.** assistant, smart y sleep, con limpieza automática de VRAM/RAM.

## 3. Requisitos

- AMD BC-250, 16 GB UMA, Vulkan funcionando (RADV). ROCm no se usa: aquí mide ~2× más lento.
- Alpine Linux (OpenRC), o Arch/CachyOS/Fedora (systemd).
- ~50 GB libres para modelos.
- TTM ajustado a `pages_limit=4194304` (lo hace el instalador; sin eso los modelos grandes no
  entran).

## 4. Instalación

```bash
git clone <este-repo> bc250-config
cd bc250-config
sudo ./install.sh install      # paquetes, llama.cpp, llama-swap, servicios
sudo ./install.sh configure    # idioma, transporte, token, modelos, .env
```

El menú de motor también ofrece **[4] PreonStar only**: se salta llama.cpp por completo y
llama-swap hace de proxy de `p36-server` (misma API en `:8080`). Útil si el modelo BCQ es el
único motor que quieres; llama.cpp se puede añadir luego con `install.sh switch-llama`.

`install` solo **compila** el motor PreonStar. El modelo BCQ (~23 GB) se descarga después en
`configure` (tras el token de Hugging Face) y se añade a llama-swap con `configure-models`, donde
eliges el contexto de cada entrada.

`install.sh` está **solo en inglés** y pregunta dos cosas de producto:

```
Bot language:     [1] English [2] Deutsch [3] Español [4] Français
Chat transport:  [1] Discord [2] Signal [3] Both
```

Comandos útiles:

```bash
sudo ./install.sh configure-models   # solo el menú de modelos de llama-swap
sudo ./install.sh preonstar          # motor PreonStar + Qwen4 BCQ (opcional)
sudo ./install.sh sync               # actualiza scripts + locales y reinicia queue-runner
sudo ./install.sh update             # pull + recompila llama.cpp/llama-swap
```

## 5. Modelos

Los GGUF van en `/opt/llama-models`; el menú escribe una entrada por modelo en
`/opt/llama-swap/config.yaml` con `--port ${PORT}`. Cambia de modelo por nombre en la API, o
pon `LLM_MODEL` en `.env` y reinicia `queue-runner`. llama-swap descarga el modelo actual antes
de arrancar el siguiente: dos modelos nunca compiten por los 15,2 GiB.

Medido en una BC-250 (40 CU, Vulkan):

| Modelo | Decode | Prefill | Pesos |
|---|---:|---:|---:|
| Qwen3.8 27B dense (IQ3) | 17,2 t/s | 112 t/s | 9,7 GiB |
| Gemma 4 12B (Q4) | 34,7 t/s | 320 t/s | 6,9 GiB |
| Qwen3.6 35B-A3B MoE (Q2_K) | 75,8 t/s | 567 t/s | 12,3 GiB |
| PreonStar Qwen4 35B-A3B BCQ | 93–103 t/s (135–143 con MTP) | ~1.222 t/s | 12,2 GiB |

### PreonStar (opcional, motor aparte)

PreonStar **no** es un fork de llama.cpp y no lee GGUFs arbitrarios. Ejecuta Qwen4-35B-A3B en
el **formato de directorio BCQ** (un fichero por experto más una tabla n-grama de 10,13 GiB
mapeada en memoria). Se registra como un modelo más de llama-swap, así que el asistente lo usa
como cualquier otro.

```bash
sudo ./install.sh preonstar           # motor + modelo abliterated (sin censura)
sudo ./install.sh preonstar --base    # motor + modelo base
preonstar-ctl status                  # motor/modelo/servicio/memoria
preonstar-ctl solo                    # benchmark: para llama-swap, p36 en :8080
preonstar-ctl swap                    # vuelve a llama-swap
```

Entrada por defecto: `--ctx 153600` (150K), `-ctk q4_0 -ctv q4_0`, MTP 5. Es el techo práctico
con MTP (~150–160K); sin MTP llega a ~192K. Software alpha.

**Distinto contexto por modo.** llama-swap no puede cambiar `--ctx` en un proceso vivo, así que
añade el mismo modelo dos veces con alias distintos y roles distintos:

```text
[p1] alias qwen4-bcq-64k   ctx 65536   rol p   (assistant, MTP on)
[p1] alias qwen4-bcq-130k  ctx 130000  rol s   (smart,     MTP on)
```

Las dos entradas apuntan al mismo directorio BCQ (no se duplican pesos en disco). Assistant carga
la de 64K; smart precarga la de 130K. Cambiar de modo cuesta una recarga del modelo, no una
copia. Lo mismo vale para llama.cpp con dos valores de `-c` sobre el mismo GGUF.

## 6. Gasto de RAM

La memoria se comparte entre CPU y GPU. **Medido en la BC-250 (2026-12-12)** sin modelo
cargado, solo Discord, SearXNG ya estabilizado y una sesión SSH conectada:

| Componente | RAM |
|---|---:|
| Base Alpine + kernel + `sshd`/red/OpenRC | ~270–290 MB (derivado) |
| `queue-runner` (Python + discord.py) | **~62 MB** |
| Proxy `llama-swap` (Go) | **~68 MB** |
| Contenedor SearXNG + podman/conmon | **~153 MB** |
| **Total en reposo con SearXNG** (`free -m` used) | **~570 MB** |
| **Total en reposo sin SearXNG** (smart) | **~451 MB** |
| GTT de la GPU en reposo | **12 MB** |
| `signal-cli` (no instalado aquí) | +80–150 MB nativo · +250–400 MB JVM (estimación) |

`free -m` muestra ~14,3 GB disponibles en ambos casos; `used` no cuenta la page cache (columna
`buff/cache`, reclamable). Resta ~10–15 MB cuando no hay sesión SSH conectada.

El modelo es el consumidor real: 6,9–12,3 GiB de pesos más la caché KV. A 150K con KV `q4_0`
son ~0,75 GiB extra. La tabla PLE de PreonStar (10,13 GiB) es **mmap respaldado por fichero**:
cuenta como page cache y se reclama bajo presión, no es una segunda copia.

El modo smart para SearXNG y hace `drop_caches`; `dormir` para llama-swap. La page cache de los
modelos es reclamable: no leas `free -m` como “ocupado”.

Comprobaciones en la placa:

```bash
ps -eo pid,rss,comm,args --sort=-rss | head -20
podman stats --no-stream
free -m
```

## 7. Modos

| Modo | Qué hace |
|---|---|
| **assistant** | Día a día. `LLM_MODEL` residente, cron y Discord activos. |
| **smart** | Modo programación. Precarga `LLM_SMART_MODEL`, pausa Discord y cron, para SearXNG (~160–220 MB) y expone el modelo en `:8080`. Al volver a assistant recarga el modelo ligero y arranca SearXNG si estaba corriendo. |
| **sleep** | Para llama-swap y libera VRAM. Los jobs lo arrancan cuando lo necesitan. |

Un curfew a la 01:00 pasa smart a sleep (`SMART_MODE_CURFEW_HOUR`). Las palabras clave de modo
funcionan en los cuatro idiomas; en Signal también puedes escribir `mode intelligent` /
`modo asistente`.

## 8. Idiomas y comandos

`BOT_LANG` elige el idioma de la interfaz y el idioma en que escribe el LLM. Los nombres de los
slash commands lo siguen:

| | English | Español | Deutsch | Français |
|---|---|---|---|---|
| Estado | `/status` | `/estado` | `/status` | `/statut` |
| Modo | `/mode` | `/modo` | `/modus` | `/mode` |
| Imagen | `/image` | `/imagen` | `/bild` | `/image` |
| Investigar | `/research` | `/investigar` | `/recherche` | `/recherche` |
| Olvidar | `/forget` | `/olvidar` | `/vergessen` | `/oublier` |
| Ayuda | `/help` | `/ayuda` | `/hilfe` | `/aide` |

Cambiar el idioma requiere reiniciar `queue-runner`; Discord resincroniza los comandos.

## 9. Transportes de chat

### Discord

Token y owner ID en `.env`. Slash commands, botones de aprobación, hilos y streaming.

### Signal (opcional)

Usa un daemon local de **`signal-cli`** (dispositivo vinculado, JSON-RPC en
`127.0.0.1:7583`). El instalador crea el servicio pero no vincula la cuenta:

```bash
signal-cli --data-dir /var/lib/signal-cli -a +TU_NUMERO link -n bc250
# escanea el QR desde Signal > Dispositivos vinculados
rc-service signal-cli start        # o systemctl start signal-cli
```

Signal no tiene slash commands, botones, hilos ni edición de mensajes. Los comandos pasan a ser
texto (`status`, `mode intelligent`, `help`, `forget <clave>`, `aprobar <nombre>`); las
aprobaciones son texto; las respuestas llegan en un único mensaje. Adjuntos, jobs e informes
funcionan igual.

`CHAT_BACKEND=discord|signal|both`. En `both`, los informes van a los dos y cada respuesta se
queda en el transporte del que vino.

## 10. Jobs e informes

Los jobs viven en `/opt/netscan/data/jobs.json`. Un job puede escribir un digest Markdown
(`latest-digest.md`) y declararlo en `report`, con `only_if` y `dedupe` opcionales. Los informes
se entregan al owner por el transporte configurado. Los jobs se pausan fuera de
`USEFUL_HOURS_START`/`END` (09:00–21:00 por defecto) y mientras smart está activo.

## 11. API

llama-swap es compatible con OpenAI:

```bash
curl http://localhost:8080/v1/models
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-bcq-abliterated","messages":[{"role":"user","content":"hola"}]}'
```

## 12. Operación

```bash
rc-service llama-swap status          # Alpine
rc-service queue-runner status
tail -f /opt/netscan/data/queue-runner.log

systemctl status llama-swap queue-runner   # Arch/Fedora
```

Si un servicio dice que falló al parar mientras aún trabaja:
`rc-service llama-swap zap && rc-service llama-swap start`. Un “connection reset” de `sshd`
durante el intercambio de claves suele ser presión de memoria/fallo de fork, no SSH.

## 13. Créditos

- Nacido del proyecto BC-250 de **[akandr](https://github.com/akandr)**. Gracias por el
  trabajo original de hardware.
- llama.cpp (ggml-org y forks), llama-swap (mostlygeek), stable-diffusion.cpp (leejet),
  whisper.cpp, SearXNG, PreonStar/q36 (Trecto34/Ninnix), signal-cli (AsamK).
- Los pesos de los modelos conservan sus licencias; las variantes abliterated/sin censura son
  decisión y responsabilidad del operador.
