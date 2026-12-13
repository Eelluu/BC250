#!/usr/bin/env python3
"""
bc250-extended-health.py — Extended health check & assessment for BC-250
Phase 18: Validates all scripts executed, data freshness, LLM output quality,
Chinese text contamination, stale dashboards, and generates an overall assessment.

Usage:
    python3 bc250-extended-health.py                 # Full check + LLM assessment
    python3 bc250-extended-health.py --quick          # Data freshness only (no LLM)
    python3 bc250-extended-health.py --fix-chinese    # Clean Chinese from think notes
"""

import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from llm_sanitize import sanitize_llm_output, call_llm

# ── Config ─────────────────────────────────────────────────────────────────
DATA_DIR = Path(os.environ.get("NETSCAN_DATA", "/opt/netscan/data"))
WEB_DIR = Path(os.environ.get("NETSCAN_WEB", "/opt/netscan/web"))
THINK_DIR = DATA_DIR / "think"

# LLM Proxy (llama-swap / OpenAI format) via llm_sanitize
LLM_MODEL = os.environ.get("LLM_MODEL", "gemma4-26b-q3")

# CJK detection regex
CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\u3000-\u303f\uff00-\uffef]')

# Expected data sources and their max staleness (hours)
# Data lives in subdirectories under DATA_DIR, e.g. data/career/, data/events/
# `job` is the queue-runner job that produces the source. A source whose job is
# not present in jobs.json belongs to another deployment/set of jobs and is
# reported as NOT_CONFIGURED instead of MISSING, so the assessment does not
# invent "restore the pipeline" work for jobs that were never installed here.
EXPECTED_DATA = {
    # Scrape outputs (in subdirectories)
    "career":        {"max_hours": 48, "pattern": "career/scan-*.json", "job": "career-scan"},
    "company":       {"max_hours": 72, "pattern": "careers/think/**/*.json", "job": None},
    "academic":      {"max_hours": 72, "pattern": "academic/latest-*.json", "job": None},
    "events":        {"max_hours": 72, "pattern": "events/events-*.json", "job": None},
    "radio":         {"max_hours": 48, "pattern": "radio/radio-*.json", "job": None},
    "patents":       {"max_hours": 72, "pattern": "patents/patents-*.json", "job": None},
    "leaks":         {"max_hours": 48, "pattern": "leaks/leak-*.json", "job": "leak-monitor"},
    "sensors":       {"max_hours": 72, "pattern": "csi-sensors/latest-csi.json", "job": None},
    "salary":        {"max_hours": 72, "pattern": "salary/salary-*.json", "job": "salary-tracker"},
    "car":           {"max_hours": 48, "pattern": "car-tracker/car-tracker-*.json", "job": None},
    "home":          {"max_hours": 24, "pattern": "correlate/correlate-*.json", "job": None},
    "weather":       {"max_hours": 24, "pattern": "think/note-weather-*.json", "job": None},
    "news":          {"max_hours": 48, "pattern": "news/raw-news.json", "job": None},
    "books":         {"max_hours": 168, "pattern": "think/note-publication-*.json", "job": None},
    "city":          {"max_hours": 72, "pattern": "city/city-watch-*.json", "job": None},
    "ha-journal":    {"max_hours": 48, "pattern": "ha-journal/raw-ha-data.json", "job": None},
    "gpu":           {"max_hours": 48, "pattern": "gpu/gpu-*.csv", "job": "gpu-monitor"},
    "market":        {"max_hours": 72, "pattern": "market/think/*.json", "job": "market-think"},
    # Think notes (should appear from queue-runner)
    "think/career":  {"max_hours": 72, "pattern": "think/note-career-*.json", "job": "career-scan"},
    "think/system":  {"max_hours": 72, "pattern": "think/note-system-*.json", "job": "system-think"},
    "think/life":    {"max_hours": 72, "pattern": "think/note-life-*.json", "job": None},
    "think/research":{"max_hours": 72, "pattern": "think/note-research-*.json", "job": None},
    "think/home":    {"max_hours": 72, "pattern": "think/note-home-*.json", "job": None},
    "think/trends":  {"max_hours": 72, "pattern": "think/note-trends-*.json", "job": None},
}

# Expected HTML dashboard pages
EXPECTED_PAGES = [
    "index.html", "hosts.html", "presence.html", "security.html",
    "history.html", "log.html", "home.html", "notes.html",
    "academic.html", "radio.html", "events.html", "career.html",
    "car.html", "advisor.html", "load.html", "leaks.html",
    "weather.html", "news.html", "health.html",
]


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def load_jobs():
    """Return {job_name: job_dict} from jobs.json (empty dict if unavailable)."""
    jobs_file = Path("/opt/netscan/data/jobs.json")
    try:
        raw = json.loads(jobs_file.read_text(encoding="utf-8"))
    except Exception:
        return {}
    jobs = raw.get("jobs", raw) if isinstance(raw, dict) else raw
    if isinstance(jobs, dict):
        jobs = list(jobs.values())
    out = {}
    for job in jobs or []:
        if isinstance(job, dict) and job.get("name"):
            out[job["name"]] = job
    return out


def check_data_freshness(jobs=None):
    """Check all expected data directories for freshness.

    Only sources that have a producer job installed here are graded. The rest
    are NOT_CONFIGURED: adding them to the "missing" count made every health
    report claim 75% of the data pipeline was broken.
    """
    log("═══ Data Freshness Check ═══")
    jobs = load_jobs() if jobs is None else jobs
    results = {}
    now = datetime.now()

    for name, spec in EXPECTED_DATA.items():
        max_hours = spec["max_hours"]
        pattern = spec["pattern"]
        producer = spec.get("job")
        if producer is None or producer not in jobs:
            results[name] = {
                "status": "NOT_CONFIGURED",
                "age_hours": -1,
                "max_hours": max_hours,
                "newest_file": None,
                "file_count": 0,
                "job": producer,
            }
            continue

        # Find matching files
        files = sorted(DATA_DIR.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)

        if not files:
            status = "MISSING"
            age_hours = -1
            newest = None
        else:
            newest = files[0]
            mtime = datetime.fromtimestamp(newest.stat().st_mtime)
            age_hours = (now - mtime).total_seconds() / 3600

            if age_hours > max_hours:
                status = "STALE"
            else:
                status = "OK"

        results[name] = {
            "status": status,
            "age_hours": round(age_hours, 1),
            "max_hours": max_hours,
            "newest_file": str(newest.name) if newest else None,
            "file_count": len(files),
            "job": producer,
        }

        icon = {"OK": "✓", "STALE": "⚠", "MISSING": "✗"}[status]
        if status == "OK":
            log(f"  {icon} {name}: {age_hours:.0f}h old ({len(files)} files)")
        elif status == "STALE":
            log(f"  {icon} {name}: STALE — {age_hours:.0f}h old (max {max_hours}h), {len(files)} files")
        else:
            log(f"  {icon} {name}: MISSING — no files matching {pattern}")

    skipped = [k for k, v in results.items() if v["status"] == "NOT_CONFIGURED"]
    if skipped:
        log(f"  · {len(skipped)} source(s) not configured in this deployment (ignored): "
            f"{', '.join(sorted(skipped))}")

    return results

    return results


def check_dashboard_freshness():
    """Check dashboard HTML pages for staleness."""
    log("\n═══ Dashboard Freshness Check ═══")
    results = {}
    now = datetime.now()

    for page in EXPECTED_PAGES:
        path = WEB_DIR / page
        if not path.exists():
            results[page] = {"status": "MISSING", "age_hours": -1}
            log(f"  ✗ {page}: MISSING")
            continue

        mtime = datetime.fromtimestamp(path.stat().st_mtime)
        age_hours = (now - mtime).total_seconds() / 3600

        if age_hours > 24:
            status = "STALE"
            log(f"  ⚠ {page}: STALE — {age_hours:.0f}h old")
        else:
            status = "OK"
            log(f"  ✓ {page}: {age_hours:.1f}h old")

        results[page] = {"status": status, "age_hours": round(age_hours, 1)}

    return results


def check_chinese_contamination():
    """Scan think notes for Chinese text contamination."""
    log("\n═══ Chinese Text Contamination Check ═══")
    results = {"clean": 0, "contaminated": 0, "files": []}

    if not THINK_DIR.exists():
        log("  THINK_DIR does not exist")
        return results

    for f in sorted(THINK_DIR.glob("note-*.json")):
        try:
            data = json.loads(f.read_text())
            content = data.get("content", "") + data.get("title", "")
            chinese_chars = CJK_RE.findall(content)

            if chinese_chars:
                results["contaminated"] += 1
                results["files"].append({
                    "name": f.name,
                    "chinese_count": len(chinese_chars),
                    "age_hours": round((datetime.now() - datetime.fromtimestamp(f.stat().st_mtime)).total_seconds() / 3600, 1),
                })
            else:
                results["clean"] += 1
        except Exception:
            pass

    total = results["clean"] + results["contaminated"]
    log(f"  Scanned {total} think notes")
    log(f"  ✓ Clean: {results['clean']}")
    if results["contaminated"]:
        log(f"  ✗ Contaminated: {results['contaminated']}")
        for cf in results["files"][:10]:
            log(f"    - {cf['name']}: {cf['chinese_count']} Chinese chars")
    else:
        log(f"  ✓ No Chinese contamination found")

    return results


def fix_chinese_notes():
    """Clean Chinese text from existing think notes."""
    log("\n═══ Cleaning Chinese Text from Think Notes ═══")
    fixed = 0
    skipped = 0

    if not THINK_DIR.exists():
        log("  THINK_DIR does not exist")
        return 0

    for f in sorted(THINK_DIR.glob("note-*.json")):
        try:
            data = json.loads(f.read_text())
            content = data.get("content", "")
            title = data.get("title", "")

            # Check if contaminated
            if not CJK_RE.search(content) and not CJK_RE.search(title):
                skipped += 1
                continue

            # Sanitize
            new_content = sanitize_llm_output(content)
            new_title = sanitize_llm_output(title)

            # Skip if sanitization wiped everything
            if not new_content.strip():
                log(f"  ⚠ {f.name}: content became empty after sanitization, skipping")
                continue

            data["content"] = new_content
            data["title"] = new_title
            data["_sanitized"] = datetime.now().isoformat(timespec="seconds")

            with open(f, "w") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
            fixed += 1
            log(f"  ✓ Fixed: {f.name}")
        except Exception as e:
            log(f"  ✗ Error processing {f.name}: {e}")

    log(f"\n  Fixed: {fixed}, Already clean: {skipped}")
    return fixed


def check_queue_runner_jobs():
    """Check job execution stats from queue-runner."""
    log("\n═══ Queue Runner Job Assessment ═══")

    # jobs.json is at /opt/netscan/data/jobs.json with {"version": N, "jobs": [...]}
    jobs_file = Path("/opt/netscan/data/jobs.json")
    state_file = DATA_DIR / "queue-runner-state.json"

    # Queue runner state
    if state_file.exists():
        try:
            state = json.loads(state_file.read_text())
            log(f"  Cycle: {state.get('cycle', '?')}, last: {state.get('last_cycle_date', '?')}")
            if state.get("nightly_batch_date"):
                log(f"  Nightly batch: {state['nightly_batch_date']} (done={state.get('nightly_batch_done', '?')}, idx={state.get('nightly_batch_index', '?')})")
        except Exception:
            pass

    if not jobs_file.exists():
        log(f"  jobs.json not found at {jobs_file}")
        return {}

    try:
        raw = json.loads(jobs_file.read_text())
        jobs = raw.get("jobs", raw) if isinstance(raw, dict) else raw
    except Exception as e:
        log(f"  Failed to parse jobs.json: {e}")
        return {}

    total = len(jobs)
    by_name = {}

    for job in jobs:
        if not isinstance(job, dict):
            continue
        name = job.get("name", "unknown")
        if name not in by_name:
            by_name[name] = 0
        by_name[name] += 1

    log(f"  Total jobs: {total}")
    log(f"  Unique job names: {len(by_name)}")
    for name, count in sorted(by_name.items(), key=lambda x: -x[1])[:15]:
        log(f"    {name}: {count}")

    return {
        "total": total,
        "unique_names": len(by_name),
        "by_name": by_name,
    }


def check_services():
    """Check core service status via LLM Proxy."""
    log("\n═══ Service Status ═══")
    results = {}

    # Check LLM Proxy health (OpenAI format)
    try:
        # Use localhost directly for health check
        req = urllib.request.urlopen("http://localhost:8080/v1/models", timeout=5)
        if req.status == 200:
            results["llm_proxy"] = "OK"
            log("  ✓ LLM Proxy: OK")
        else:
            results["llm_proxy"] = "ERROR"
            log(f"  ✗ LLM Proxy: HTTP {req.status}")
    except Exception as e:
        results["llm_proxy"] = "DOWN"
        log(f"  ✗ LLM Proxy: DOWN — {e}")

    # Queue-runner via rc-service (Alpine)
    qr_active = os.system("rc-service queue-runner status >/dev/null 2>&1") == 0
    results["queue_runner"] = "active" if qr_active else "inactive"
    icon = "✓" if qr_active else "✗"
    log(f"  {icon} Queue-runner: {'active' if qr_active else 'INACTIVE'}")

    return results


def generate_llm_assessment(data_results, dashboard_results, chinese_results, job_results, service_results, jobs=None):
    """Use centralized LLM to generate an overall health assessment."""
    log("\n═══ Generating LLM Health Assessment ═══")
    jobs = load_jobs() if jobs is None else jobs

    configured = {k: v for k, v in data_results.items() if v["status"] != "NOT_CONFIGURED"}
    not_configured = [k for k, v in data_results.items() if v["status"] == "NOT_CONFIGURED"]

    # Build summary for LLM
    summary_parts = ["## BC-250 System Health Data\n"]

    # Services
    summary_parts.append("### Services")
    for svc, status in service_results.items():
        summary_parts.append(f"- {svc}: {status}")

    # Data freshness — only sources that this deployment actually produces
    summary_parts.append("\n### Data Freshness (configured sources only)")
    ok_count = sum(1 for v in configured.values() if v["status"] == "OK")
    stale_count = sum(1 for v in configured.values() if v["status"] == "STALE")
    missing_count = sum(1 for v in configured.values() if v["status"] == "MISSING")
    summary_parts.append(
        f"Configured: {len(configured)} — OK: {ok_count}, Stale: {stale_count}, Missing: {missing_count}")
    for name, v in sorted(configured.items()):
        age = f"{v['age_hours']:.0f}h" if v["age_hours"] >= 0 else "never"
        summary_parts.append(
            f"- {name} ({v.get('job') or 'no job'}): {v['status']}, newest {age}, max {v['max_hours']}h")
    if not_configured:
        summary_parts.append(
            f"\nNot configured in this deployment ({len(not_configured)}): "
            f"{', '.join(sorted(not_configured))}")

    # Installed jobs
    summary_parts.append("\n### Installed jobs")
    for name, job in sorted(jobs.items()):
        summary_parts.append(f"- {name}: schedule '{job.get('schedule', '?')}', "
                             f"enabled={job.get('enabled', True)}")

    # Dashboard is legacy static HTML with no web server serving it
    summary_parts.append("\n### Dashboard")
    summary_parts.append("Legacy static pages from an older deployment; no web server serves them. Ignore.")

    data_text = "\n".join(summary_parts)

    system_prompt = """You are the BC-250 system health advisor. Analyze the health data and provide a concise assessment.
Write ONLY in English. Format your response as:
## Overall Status: [HEALTHY / DEGRADED / CRITICAL]
Brief one-line summary.

### Issues Found
- List each issue with severity and recommended action

### Recommendations
- Prioritized list of actions to improve system health

Rules:
- Only judge the CONFIGURED sources listed under "Data Freshness". Sources under
  "Not configured in this deployment" have no producer job and must NOT be
  reported as failures or as missing pipelines; at most mention the count once as INFO.
- Recommend actions on the real job names from "Installed jobs" (e.g. rerun one, check its log).
- LLM-dependent jobs are intentionally paused during daytime hours (09:00-21:00) to keep the
  GPU free for chat; missing data from a job that runs at night is expected during the day.
- Never invent components that are not in the data (queues, producers, dashboards, panels).
- If every configured source is OK and services are up, answer HEALTHY and write exactly
  "No action needed." under Recommendations. Do not invent maintenance busywork."""

    try:
        raw = call_llm(system_prompt, "/nothink\n" + data_text, temperature=0.2)
        assessment = sanitize_llm_output(raw)
        if not (assessment or "").strip():
            log("  LLM assessment returned empty (check llama-swap/model env)")
            return None
        log(f"  LLM assessment generated")
        return assessment
    except Exception as e:
        log(f"  LLM assessment failed: {e}")
        return None


def save_report(data_results, dashboard_results, chinese_results, job_results, service_results, assessment):
    """Save comprehensive health report."""
    report = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "services": service_results,
        "data_freshness": data_results,
        "dashboard_freshness": dashboard_results,
        "chinese_contamination": {
            "clean": chinese_results.get("clean", 0),
            "contaminated": chinese_results.get("contaminated", 0),
            "worst_files": chinese_results.get("files", [])[:10],
        },
        "queue_runner": job_results,
        "llm_assessment": assessment,
    }

    # Save to data dir
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dt_str = datetime.now().strftime("%Y%m%d-%H%M")
    output_path = DATA_DIR / f"health-{dt_str}.json"
    with open(output_path, "w") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    log(f"\n  Report saved: {output_path}")

    # Update symlink
    latest = DATA_DIR / "latest-health.json"
    if latest.is_symlink() or latest.exists():
        latest.unlink()
    latest.symlink_to(output_path.name)

    # Also save as a think note for the dashboard
    if assessment:
        note = {
            "type": "system-health",
            "title": f"System Health Assessment — {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "content": assessment,
            "generated": datetime.now().isoformat(timespec="seconds"),
            "model": LLM_MODEL,
            "context": {
                "services_ok": all(
                    (v.get("status") if isinstance(v, dict) else v) in ("OK", "active")
                    for v in service_results.values()
                    if v != service_results.get("ollama_loaded")
                ),
                "data_ok_pct": round(
                    sum(1 for v in data_results.values() if v["status"] == "OK") / max(len(data_results), 1) * 100
                ),
                "chinese_contaminated": chinese_results.get("contaminated", 0),
            },
        }
        THINK_DIR.mkdir(parents=True, exist_ok=True)
        note_path = THINK_DIR / f"note-system-health-{datetime.now().strftime('%Y%m%d-%H%M')}.json"
        with open(note_path, "w") as f:
            json.dump(note, f, indent=2, ensure_ascii=False)
        log(f"  Think note saved: {note_path}")

    return report


def main():
    quick = "--quick" in sys.argv
    fix = "--fix-chinese" in sys.argv

    log("═══════════════════════════════════════════════════════")
    log("  BC-250 Extended Health Check — Phase 18")
    log("═══════════════════════════════════════════════════════\n")

    if fix:
        fixed = fix_chinese_notes()
        log(f"\nDone. Fixed {fixed} files.")
        return

    # Run all checks
    jobs = load_jobs()
    service_results = check_services()
    data_results = check_data_freshness(jobs)
    dashboard_results = check_dashboard_freshness()
    chinese_results = check_chinese_contamination()
    job_results = check_queue_runner_jobs()

    # Generate LLM assessment (unless quick mode)
    assessment = None
    if not quick:
        assessment = generate_llm_assessment(
            data_results, dashboard_results, chinese_results, job_results, service_results, jobs
        )

    # Save report
    report = save_report(
        data_results, dashboard_results, chinese_results, job_results, service_results, assessment
    )

    # Print summary
    log("\n═══ Summary ═══")
    configured = {k: v for k, v in data_results.items() if v["status"] != "NOT_CONFIGURED"}
    ok = sum(1 for v in configured.values() if v["status"] == "OK")
    log(f"  Data: {ok}/{len(configured)} configured sources OK "
        f"({len(data_results) - len(configured)} not configured here)")

    d_ok = sum(1 for v in dashboard_results.values() if v["status"] == "OK")
    d_total = len(dashboard_results)
    log(f"  Dashboard (legacy): {d_ok}/{d_total} pages present")

    log(f"  Chinese contamination: {chinese_results.get('contaminated', 0)} files")
    log(f"  Jobs: {job_results.get('total', 0)} total, {job_results.get('unique_names', 0)} unique")

    if assessment:
        log("\n═══ LLM Assessment ═══")
        print(assessment)


if __name__ == "__main__":
    main()
