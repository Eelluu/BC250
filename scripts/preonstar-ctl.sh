#!/bin/sh
# preonstar-ctl - runtime helper for the optional PreonStar (p36) engine.
#
# PreonStar is normally a llama-swap model: llama-swap spawns p36-server and
# proxies to it, so the agent keeps using http://localhost:8080/v1 and this
# script is only needed to inspect or to free the GPU for a manual test.
#
# Commands:
#   status                 engine, model, services, port, memory
#   models                 list BCQ model directories on disk
#   unload                 ask llama-swap to unload every running model
#   warm [variant] [ctx]   load a BCQ model through llama-swap (first request)
#   solo [variant] [ctx]   STOP llama-swap, run p36-server alone on :8080
#   swap                   stop the solo server and start llama-swap again
#   logs                   tail the solo server log
#
# 'solo' exists because the 35B BCQ model and a llama.cpp model cannot share
# 15.2 GiB of UMA. For normal use the llama-swap entry is the right path: it
# already stops one model before starting the other. 'solo' is for benchmarks
# and for poking at p36-server when llama-swap is the thing being debugged.
set -eu

PREONSTAR_DIR="${PREONSTAR_DIR:-/opt/preonstar}"
MODELS_DIR="${MODELS_DIR:-/opt/llama-models}"
PORT="${P36_PORT:-8080}"
CTX_DEFAULT="${P36_CTX:-153600}"
PIDFILE="/run/p36-server-solo.pid"
LOG="/var/log/p36-server-solo.log"
SWAP_UNIT="llama-swap"

log()  { printf '%s\n' "$*"; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

is_rc() { command -v rc-service >/dev/null 2>&1; }

svc_state() {
    if is_rc; then
        rc-service "$SWAP_UNIT" status 2>&1 | tail -n 1
    else
        systemctl is-active "$SWAP_UNIT" 2>/dev/null || true
    fi
}

svc_running() {
    if is_rc; then
        rc-service "$SWAP_UNIT" status >/dev/null 2>&1
    else
        systemctl is-active --quiet "$SWAP_UNIT" 2>/dev/null
    fi
}

svc_stop_hard() {
    # 'stop' can report failure while the process is still finishing work.
    # zap clears that state; doing both is the only reliable stop.
    if is_rc; then
        rc-service "$SWAP_UNIT" stop >/dev/null 2>&1 || true
        if rc-service "$SWAP_UNIT" status >/dev/null 2>&1; then
            rc-service "$SWAP_UNIT" zap >/dev/null 2>&1 || true
        fi
    else
        systemctl stop "$SWAP_UNIT" >/dev/null 2>&1 || true
    fi
}

svc_start() {
    if is_rc; then
        rc-service "$SWAP_UNIT" zap >/dev/null 2>&1 || true
        rc-service "$SWAP_UNIT" start 2>&1 | tail -n 1
    else
        systemctl start "$SWAP_UNIT"
    fi
}

gtt_mb() {
    # Unified memory currently pinned by the GPU. Idle is a few MB; a loaded
    # 35B model is ~12 GB, so this is the honest "is the VRAM free?" check.
    for f in /sys/class/drm/card*/device/mem_info_gtt_used; do
        [ -r "$f" ] || continue
        v=$(cat "$f" 2>/dev/null || echo 0)
        echo $((v / 1048576))
        return 0
    done
    echo 0
}

http_ok() {
    curl -fsS -m 5 "http://127.0.0.1:${PORT}$1" >/dev/null 2>&1
}

# Any HTTP answer means something is listening, even a 404 (busybox sh has no
# /dev/tcp, so curl is the portable probe here).
port_open() {
    curl -sS -m 2 -o /dev/null "http://127.0.0.1:${PORT}/" >/dev/null 2>&1
}

find_model() {
    # Explicit variant wins; otherwise the only directory that exists.
    case "${1:-}" in
        abliterated) printf '%s/qwen4-35b-bcq-abliterated' "$MODELS_DIR" ;;
        base)        printf '%s/qwen4-35b-bcq' "$MODELS_DIR" ;;
        "")
            a="${MODELS_DIR}/qwen4-35b-bcq-abliterated"
            b="${MODELS_DIR}/qwen4-35b-bcq"
            if [ -f "$a/bcq.json" ] && [ -f "$b/bcq.json" ]; then
                die "Both BCQ models are present; say which one: preonstar-ctl solo [abliterated|base]"
            elif [ -f "$a/bcq.json" ]; then
                printf '%s' "$a"
            elif [ -f "$b/bcq.json" ]; then
                printf '%s' "$b"
            else
                die "No BCQ model in ${MODELS_DIR} (looked for qwen4-35b-bcq[-abliterated])"
            fi
            ;;
        *) die "Unknown variant '$1' (use: abliterated | base)" ;;
    esac
}

mtp_flags() {
    # 150K + MTP is the target: the practical ceiling with MTP on is ~150-160K
    # (vs ~192K without it). Past that, MTP's extra UMA starts to compete with
    # the KV cache, so drop it instead of risking an OOM.
    if [ "$1" -le 160000 ]; then
        printf '%s' '--mtp-draft 5 --mtp-margin 1.0'
    else
        printf 'WARN: ctx %s is past the MTP ceiling (~150-160K); starting without MTP\n' "$1" >&2
    fi
}

ensure_engine() {
    [ -x "${PREONSTAR_DIR}/p36-server" ] || \
        die "p36-server not found in ${PREONSTAR_DIR}. Run: install.sh preonstar"
    n=$(find "$1" -maxdepth 1 -name 'experts_*.safetensors' 2>/dev/null | wc -l | tr -d ' ')
    [ "$n" = "40" ] || die "incomplete BCQ model in $1 (${n}/40 expert files); re-run the download"
}

need_root() {
    [ "$(id -u)" = "0" ] || die "'$1' stops/starts services; run it as root (sudo)"
}

cmd_status() {
    log "PreonStar"
    if [ -x "${PREONSTAR_DIR}/p36-server" ]; then
        log "  engine:   ${PREONSTAR_DIR}/p36-server"
    else
        log "  engine:   NOT BUILT (install.sh preonstar)"
    fi

    log "  models:"
    found=0
    for d in "${MODELS_DIR}/qwen4-35b-bcq-abliterated" "${MODELS_DIR}/qwen4-35b-bcq"; do
        [ -f "$d/bcq.json" ] || continue
        found=1
        n=$(find "$d" -maxdepth 1 -name 'experts_*.safetensors' 2>/dev/null | wc -l | tr -d ' ')
        sz=$(du -sh "$d" 2>/dev/null | awk '{print $1}')
        log "            ${d}  (${sz:-?}, ${n}/40 experts)"
    done
    [ "$found" = "1" ] || log "            none"

    log "  llama-swap: $(svc_state)"
    if http_ok "/v1/models"; then
        ids=$(curl -fsS -m 5 "http://127.0.0.1:${PORT}/v1/models" 2>/dev/null \
            | tr ',' '\n' | sed -n 's/.*"id"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' \
            | grep -i 'qwen4\|p36\|bcq' || true)
        [ -n "$ids" ] && log "  served:    $(printf '%s' "$ids" | tr '\n' ' ')"
    else
        log "  served:    :${PORT} not answering"
    fi
    if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE" 2>/dev/null)" 2>/dev/null; then
        log "  solo:      p36-server pid $(cat "$PIDFILE") on :${PORT}"
    fi
    log "  gtt used:  $(gtt_mb) MB"
    log "  help:      preonstar-ctl {models|unload|warm|solo|swap|logs}"
}

cmd_models() {
    for d in "${MODELS_DIR}/qwen4-35b-bcq-abliterated" "${MODELS_DIR}/qwen4-35b-bcq"; do
        [ -f "$d/bcq.json" ] && printf '%s\n' "$d"
    done
    return 0
}

cmd_unload() {
    http_ok "/v1/models" || die "llama-swap is not answering on :${PORT}"
    curl -fsS -m 60 -X POST "http://127.0.0.1:${PORT}/api/models/unload" >/dev/null 2>&1 || \
        warn "unload API returned an error; check: rc-service llama-swap status"
    log "unload requested; gtt used: $(gtt_mb) MB"
}

cmd_warm() {
    variant="${1:-}"
    ctx="${2:-$CTX_DEFAULT}"
    case "$variant" in
        ""|abliterated|base)
            model=$(find_model "$variant") || exit 1
            key=$(basename "$model")
            ;;
        *) key="$variant" ;;
    esac
    http_ok "/v1/models" || die "llama-swap is not answering on :${PORT}"
    log "warming '${key}' through llama-swap (may take a minute)..."
    start=$(date +%s)
    curl -fsS -m 900 "http://127.0.0.1:${PORT}/v1/chat/completions" \
        -H 'Content-Type: application/json' \
        -d "{\"model\":\"${key}\",\"max_tokens\":1,\"stream\":false,\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}]}" \
        >/dev/null || die "warm-up request failed; see llama-swap logs"
    log "ready in $(( $(date +%s) - start ))s; '${key}' should be resident now"
}

cmd_solo() {
    need_root solo
    variant="${1:-}"
    ctx="${2:-$CTX_DEFAULT}"
    model=$(find_model "$variant") || exit 1
    ensure_engine "$model"
    key=$(basename "$model")
    flags=$(mtp_flags "$ctx")
    swap_was_running=0
    svc_running && swap_was_running=1

    if [ "$swap_was_running" = "1" ]; then
        log "stopping llama-swap to free the GPU..."
        svc_stop_hard
        i=0
        while [ "$i" -lt 60 ]; do
            if ! port_open && [ "$(gtt_mb)" -lt 512 ]; then
                break
            fi
            i=$((i + 1)); sleep 1
        done
        if [ "$(gtt_mb)" -ge 512 ]; then
            warn "GPU memory still in use ($(gtt_mb) MB); starting llama-swap again"
            svc_start || true
            die "refusing to load a second model into 15.2 GiB of UMA"
        fi
    fi

    if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE" 2>/dev/null)" 2>/dev/null; then
        die "a solo p36-server is already running (pid $(cat "$PIDFILE")); run: preonstar-ctl swap"
    fi

    log "starting p36-server solo on :${PORT} (${key}, ctx ${ctx})"
    mkdir -p "$(dirname "$LOG")"
    # q4_0 KV is what makes 150K + MTP fit in 15.2 GiB (Q8/Q4 tops out lower).
    ( cd "$PREONSTAR_DIR" && exec ./p36-server --vulkan -m "$model" \
        --ctx "$ctx" $flags -ctk q4_0 -ctv q4_0 --host 0.0.0.0 --port "$PORT" ) >>"$LOG" 2>&1 &
    echo $! > "$PIDFILE"

    i=0
    while [ "$i" -lt 300 ]; do
        if http_ok "/v1/models"; then
            log "ready: http://127.0.0.1:${PORT}/v1  (pid $(cat "$PIDFILE"))"
            log "the agent can use it as-is; restore llama-swap with: preonstar-ctl swap"
            return 0
        fi
        kill -0 "$(cat "$PIDFILE" 2>/dev/null)" 2>/dev/null || break
        i=$((i + 1)); sleep 1
    done

    warn "p36-server did not become ready; tail of ${LOG}:"
    tail -n 20 "$LOG" >&2 || true
    kill "$(cat "$PIDFILE" 2>/dev/null)" 2>/dev/null || true
    rm -f "$PIDFILE"
    [ "$swap_was_running" = "1" ] && { svc_start || true; }
    exit 1
}

cmd_swap() {
    need_root swap
    if [ -f "$PIDFILE" ]; then
        pid=$(cat "$PIDFILE" 2>/dev/null || echo "")
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            log "stopping solo p36-server (pid ${pid})..."
            kill "$pid" 2>/dev/null || true
            i=0
            while kill -0 "$pid" 2>/dev/null && [ "$i" -lt 30 ]; do i=$((i + 1)); sleep 1; done
            kill -9 "$pid" 2>/dev/null || true
        fi
        rm -f "$PIDFILE"
    fi
    if port_open; then
        die "port ${PORT} is still in use; identify the process with: ss -lntp"
    fi
    log "starting llama-swap..."
    svc_start
    i=0
    while [ "$i" -lt 60 ]; do
        if http_ok "/v1/models"; then
            log "llama-swap is back on :${PORT}"
            return 0
        fi
        i=$((i + 1)); sleep 1
    done
    warn "llama-swap did not answer on :${PORT}; check: rc-service ${SWAP_UNIT} status"
    exit 1
}

cmd_logs() {
    [ -f "$LOG" ] || die "no log yet (${LOG})"
    tail -n 80 -f "$LOG"
}

usage() {
    cat <<'EOF'
Usage: preonstar-ctl [command]

  status                 engine, model, services, port, memory
  models                 list BCQ model directories on disk
  unload                 ask llama-swap to unload every running model
  warm [variant] [ctx]   load a BCQ model through llama-swap (first request)
  solo [variant] [ctx]   stop llama-swap, run p36-server alone on :8080
  swap                   stop the solo server and start llama-swap again
  logs                   tail the solo server log

variant: abliterated | base (default: the only one installed)
Defaults: 150K ctx (153600) with MTP 5 and q4_0 KV.
Override with PREONSTAR_DIR / MODELS_DIR / P36_PORT / P36_CTX.
EOF
}

case "${1:-status}" in
    status)  cmd_status ;;
    models)  cmd_models ;;
    unload)  cmd_unload ;;
    warm)    shift; cmd_warm "$@" ;;
    solo)    shift; cmd_solo "$@" ;;
    swap)    cmd_swap ;;
    logs)    cmd_logs ;;
    -h|--help|help) usage ;;
    *) usage; exit 1 ;;
esac
