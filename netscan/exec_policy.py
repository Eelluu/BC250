#!/usr/bin/env python3
"""Bounded execution of EXEC commands -- OpenDots' "tool permissions", in Python.

`is_command_safe()` (in queue-runner.py) is still the GATEKEEPER: binary
allowlist, no shell metacharacters, confined `cat`/`ls`, interpreters only from
SCRIPT_ROOT and `curl` without writes. This module does NOT replace it; it adds
the three things that model lacks when the executor is root on the host:

  1. PER-RUN RESOURCE LIMITS (RLIMIT_AS/CPU/NPROC/FSIZE). Today an approved
     script (or a hallucinated one approved by mistake) can exhaust the 16 GB of
     UMA and take llama.cpp down with it. With this, the process dies on its own.
  2. OPTIONAL podman SANDBOX for interpreters/scripts: no network, read-only
     filesystem, unprivileged user, bounded memory and CPU. Off by default (it
     would need an image with the dependencies).
  3. DECLARATIVE ALLOWLIST (exec-policy.json) to extend the binary list without
     touching code, with a reason and date per entry (auditable).

Environment variables:
  EXEC_LIMITS_MB=2048    max process memory (RLIMIT_AS)
  EXEC_CPU_S=30          max CPU (matches SIGNAL_EXEC_TIMEOUT_S)
  EXEC_NPROC=128         max processes/threads
  EXEC_FSIZE_MB=64       max file size it may write
  EXEC_SANDBOX=0         1 = commands in `sandbox_bins` go through podman
  EXEC_SANDBOX_IMAGE=    image for the sandbox (e.g. python:3.12-alpine)
  EXEC_SANDBOX_NET=0     1 = give the sandbox network
  EXEC_AUDIT_LOG=        file where every EXEC is recorded (optional)
"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
POLICY_PATH = Path(os.environ.get("EXEC_POLICY_FILE", _HERE / "exec-policy.json"))

# Interpreters: the ones that can execute arbitrary code and therefore benefit
# the most from the sandbox.
DEFAULT_SANDBOX_BINS = ("python3", "bash", "sh")

_warned: set[str] = set()


def _warn_once(msg: str) -> None:
    if msg not in _warned:
        _warned.add(msg)
        print(f"[exec_policy] {msg}", flush=True)


# ─── declarative policy ─────────────────────────────────────────────────────

def load_policy() -> dict:
    """Read exec-policy.json. Missing or unreadable -> empty policy (extra deny)."""
    try:
        with open(POLICY_PATH, encoding="utf-8") as fh:
            pol = json.load(fh)
        if not isinstance(pol, dict):
            raise ValueError("the root must be an object")
        return pol
    except FileNotFoundError:
        return {}
    except Exception as exc:
        _warn_once(f"could not read {POLICY_PATH}: {exc} -- continuing without extra rules")
        return {}


def extra_allowed(binary: str, policy: dict | None = None) -> str | None:
    """Does the policy allow a binary that is not in ALLOWED_TOOLS?

    Returns the reason if allowed, None otherwise. Deny by default: an empty or
    missing list extends nothing.
    """
    pol = policy if policy is not None else load_policy()
    for entry in pol.get("extra_allow", []) or []:
        if isinstance(entry, dict) and entry.get("bin") == binary:
            return entry.get("why", "extra_allow")
    return None


def sandbox_bins(policy: dict | None = None) -> tuple[str, ...]:
    pol = policy if policy is not None else load_policy()
    bins = pol.get("sandbox_bins")
    return tuple(bins) if bins else DEFAULT_SANDBOX_BINS


# ─── limits ─────────────────────────────────────────────────────────────────

def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def limits_mb() -> int:
    return _int_env("EXEC_LIMITS_MB", 2048)


def limits_prefix() -> list[str]:
    """`prlimit` prefix with the caps. Empty if prlimit is missing (with a warning)."""
    if not shutil.which("prlimit"):
        _warn_once("prlimit is missing: EXEC commands will run WITHOUT resource limits "
                   "(apk add util-linux)")
        return []
    mb = limits_mb()
    return [
        "prlimit",
        f"--as={mb * 1024 * 1024}",
        f"--cpu={_int_env('EXEC_CPU_S', 30)}",
        f"--nproc={_int_env('EXEC_NPROC', 128)}",
        f"--fsize={_int_env('EXEC_FSIZE_MB', 64) * 1024 * 1024}",
        "--",
    ]


# ─── execution ──────────────────────────────────────────────────────────────

def _sandbox_enabled() -> bool:
    return os.environ.get("EXEC_SANDBOX", "0") not in ("", "0", "false", "no")


def sandbox_argv(cmd: str, timeout_s: int) -> list[str] | None:
    """podman argv for `cmd`, or None if the sandbox cannot be assembled.

    The filesystem is read-only and SCRIPT_ROOT is mounted at /work.
    """
    image = os.environ.get("EXEC_SANDBOX_IMAGE", "").strip()
    if not image:
        _warn_once("sandbox requested but EXEC_SANDBOX_IMAGE is empty: staying on the host")
        return None
    if not shutil.which("podman"):
        _warn_once("sandbox requested but podman not found: staying on the host")
        return None
    root = os.environ.get("EXEC_SCRIPT_ROOT", "/opt/netscan/")
    net = "host" if os.environ.get("EXEC_SANDBOX_NET", "0") not in ("", "0", "false", "no") else "none"
    return [
        "podman", "run", "--rm",
        "--network", net,
        f"--memory={limits_mb()}m",
        f"--cpus={os.environ.get('EXEC_SANDBOX_CPUS', '2')}",
        "--user", "65534:65534",
        "--read-only",
        "--tmpfs", "/tmp:rw,size=64m,mode=1777",
        "-v", f"{root}:/work:ro",
        "-w", "/work",
        image,
        "sh", "-lc", cmd,
    ]


def run(cmd: str, timeout_s: int = 30) -> tuple[int, str]:
    """Run `cmd` (already validated by is_command_safe) and return (rc, output).

    The sandbox is opt-in: when off, the command runs on the host but with the
    resource limits applied.
    """
    policy = load_policy()
    binary = os.path.basename(shlex.split(cmd)[0]) if cmd.strip() else ""

    argv = None
    mode = "host"
    if _sandbox_enabled() and binary in sandbox_bins(policy):
        argv = sandbox_argv(cmd, timeout_s)
        if argv is not None:
            mode = "sandbox"

    try:
        if argv is not None:
            res = subprocess.run(argv, capture_output=True, text=True, timeout=timeout_s)
        else:
            prefix = limits_prefix()
            # shell=True as before (the gatekeeper's metacharacter filter still
            # applies) so `ls /tmp/*.log` globbing keeps working.
            res = subprocess.run(" ".join([*prefix, cmd]) if prefix else cmd,
                                 shell=True, capture_output=True, text=True, timeout=timeout_s)
        rc = res.returncode
        out = (res.stdout + res.stderr).strip() or "[No output]"
    except subprocess.TimeoutExpired:
        rc, out = 124, f"[Timeout: {timeout_s}s]"
    except Exception as exc:  # noqa: BLE001 - nunca debe tumbar al bot
        rc, out = 127, f"[Error: {exc}]"

    audit(cmd, rc, mode, policy)
    return rc, out


def audit(cmd: str, rc: int, mode: str, policy: dict | None = None) -> None:
    """Record the execution in EXEC_AUDIT_LOG when configured (JSONL)."""
    path = os.environ.get("EXEC_AUDIT_LOG", "").strip()
    if not path:
        return
    try:
        pol = policy if policy is not None else load_policy()
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "mode": mode,
                "rc": rc,
                "limits_mb": limits_mb(),
                "policy_version": pol.get("version"),
                "cmd": cmd[:400],
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass
