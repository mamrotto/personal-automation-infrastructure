#!/usr/bin/env python3
"""Classify, retry and report infrastructure health checks using Python stdlib only."""
from __future__ import annotations
import argparse, json, socket, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

NON_RETRYABLE = {"administrator_block", "access_denied", "rate_limited", "authentication_required"}
RETRYABLE = {"dns_failure", "connection_refused", "timeout", "tls_error", "upstream_5xx", "network_error"}

def classify_error(value: str, status_code: int | None = None) -> str:
    text = str(value or "").lower()
    if "err_blocked_by_administrator" in text or "blocked_by_administrator" in text: return "administrator_block"
    if status_code == 429 or "too many requests" in text: return "rate_limited"
    if status_code == 401 or "unauthorized" in text: return "authentication_required"
    if status_code == 403 or "forbidden" in text or "access denied" in text: return "access_denied"
    if any(x in text for x in ("err_name_not_resolved", "name or service not known", "temporary failure in name resolution", "getaddrinfo failed", "nodename nor servname")): return "dns_failure"
    if "connection refused" in text or "err_connection_refused" in text: return "connection_refused"
    if "timed out" in text or "timeout" in text or "err_connection_timed_out" in text: return "timeout"
    if any(x in text for x in ("ssl", "tls", "certificate verify failed")): return "tls_error"
    if status_code is not None and 500 <= status_code <= 599: return "upstream_5xx"
    if isinstance(value, socket.gaierror): return "dns_failure"
    return "network_error"

def _request(url: str, timeout: int, user_agent: str) -> tuple[int, str]:
    request = urllib.request.Request(url, headers={"User-Agent": user_agent}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response: return int(response.status), response.geturl()
    except urllib.error.HTTPError as exc: return int(exc.code), exc.geturl()

def probe_url(url: str, defaults: dict[str, Any]) -> dict[str, Any]:
    attempts = max(1, int(defaults.get("attempts", 3))); timeout = int(defaults.get("timeout_seconds", 12))
    backoff = list(defaults.get("backoff_seconds", [1, 3])); agent = str(defaults.get("user_agent", "InfrastructureHealth/1.0"))
    history: list[dict[str, Any]] = []; last_category = "network_error"
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        try:
            status, final_url = _request(url, timeout, agent); elapsed = round((time.monotonic()-started)*1000)
            if status in (401,403,429) or status >= 500:
                last_category = classify_error(f"HTTP {status}", status)
                history.append({"attempt":attempt,"http_status":status,"category":last_category,"elapsed_ms":elapsed})
                if last_category not in RETRYABLE or attempt == attempts: break
            else:
                history.append({"attempt":attempt,"http_status":status,"category":"reachable","elapsed_ms":elapsed})
                return {"url":url,"final_url":final_url,"reachable":True,"http_status":status,"category":"reachable","attempts":history}
        except Exception as exc:
            elapsed = round((time.monotonic()-started)*1000); last_category = classify_error(exc)
            history.append({"attempt":attempt,"category":last_category,"error":str(exc)[:500],"elapsed_ms":elapsed})
            if last_category in NON_RETRYABLE or last_category not in RETRYABLE or attempt == attempts: break
        delay_index = min(attempt-1, len(backoff)-1)
        if delay_index >= 0: time.sleep(max(0,float(backoff[delay_index])))
    return {"url":url,"final_url":None,"reachable":False,"http_status":history[-1].get("http_status") if history else None,"category":last_category,"attempts":history}

def check_target(target: dict[str, Any], defaults: dict[str, Any]) -> dict[str, Any]:
    primary = probe_url(target["url"], defaults)
    expected = target.get("expected_status", [200])
    healthy = primary["reachable"] and primary["http_status"] in expected
    result = {"id":target["id"],"project":target.get("project","unspecified"),"name":target.get("name",target["id"]),
              "criticality":target.get("criticality","medium"),"primary":primary,"fallback":None,
              "status":"healthy" if healthy else ("failed" if target.get("criticality")=="critical" else "degraded"),"remediation":[]}
    if healthy: return result
    category = primary["category"]
    advice = {
      "dns_failure":"Verify hostname spelling, DNS records and resolver health; compare from a second approved network/resolver.",
      "connection_refused":"Check service process, listener port, firewall rules and upstream availability.",
      "timeout":"Check latency, service load and timeout budget; retry with bounded backoff.",
      "administrator_block":"Explicit policy block: do not evade it; request administrator allowlisting or use an approved API/channel.",
      "access_denied":"Do not bypass access controls. Confirm authorization or request an approved integration/API.",
      "authentication_required":"Use an authorized credential flow; never probe private endpoints anonymously or expose secrets.",
      "rate_limited":"Respect service limits and Retry-After; do not retry aggressively.",
      "tls_error":"Validate certificate chain, hostname and system trust store; never disable TLS verification.",
      "upstream_5xx":"Treat as upstream failure; use bounded retry and an explicitly configured alternate endpoint.",
      "network_error":"Inspect the recorded exception and verify from an approved execution environment."
    }
    result["remediation"].append(advice.get(category, advice["network_error"]))
    # Alternate URLs are explicitly allowlisted and are never used to evade policy/auth/rate-limit responses.
    if category in RETRYABLE:
        for alternate in target.get("alternatives", []):
            fallback = probe_url(alternate, defaults); result["fallback"] = fallback
            if fallback["reachable"]:
                result["status"] = "degraded_with_fallback"
                result["remediation"].append("Primary failed; configured alternate is reachable. Review before changing production traffic.")
                break
    return result

def render_markdown(report: dict[str, Any]) -> str:
    s=report["summary"]; lines=["# Infrastructure Health & Recovery","",f"- Checked at: {report['checked_at']}",
      f"- Targets: {s['total']} | Healthy: {s['healthy']} | Degraded: {s['degraded']} | Failed: {s['failed']}","",
      "| Project | Target | Status | Category | HTTP | Attempts |","|---|---|---|---|---:|---:|"]
    for item in report["results"]:
        p=item["primary"]; lines.append(f"| {item['project']} | {item['name']} | {item['status']} | {p['category']} | {p.get('http_status') or '-'} | {len(p.get('attempts',[]))} |")
    for item in report["results"]:
        if item["status"]!="healthy":
            lines += ["",f"## {item['name']} — {item['status']}",f"- Primary URL: {item['primary']['url']}",f"- Category: {item['primary']['category']}"]
            lines += [f"- Recovery: {note}" for note in item["remediation"]]
            if item.get("fallback"): lines.append(f"- Configured alternate: {item['fallback']['url']} ({item['fallback']['category']})")
    lines += ["","> HTTP reachability does not prove workflow correctness, ATS completeness, or full catalog inspection."]
    return "\n".join(lines)+"\n"

def run(config_path: Path, output_dir: Path) -> dict[str, Any]:
    config=json.loads(config_path.read_text(encoding="utf-8")); defaults=config.get("defaults",{})
    results=[check_target(t,defaults) for t in config.get("targets",[])]
    healthy=sum(x["status"]=="healthy" for x in results); failed=sum(x["status"]=="failed" for x in results)
    degraded=len(results)-healthy-failed
    report={"schema_version":1,"checked_at":datetime.now(timezone.utc).isoformat(),
            "summary":{"total":len(results),"healthy":healthy,"degraded":degraded,"failed":failed},"results":results}
    output_dir.mkdir(parents=True,exist_ok=True)
    (output_dir/"health-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (output_dir/"health-report.md").write_text(render_markdown(report),encoding="utf-8")
    with (output_dir/"incidents.jsonl").open("a",encoding="utf-8") as stream:
        for item in results:
            if item["status"]!="healthy": stream.write(json.dumps({"checked_at":report["checked_at"],**item},ensure_ascii=False)+"\n")
    return report

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--config",default="infrastructure-health/targets.json")
    parser.add_argument("--output-dir",default="infrastructure-health/output"); args=parser.parse_args()
    report=run(Path(args.config),Path(args.output_dir)); print(render_markdown(report))
    return 1 if report["summary"]["degraded"] or report["summary"]["failed"] else 0

if __name__=="__main__": raise SystemExit(main())
