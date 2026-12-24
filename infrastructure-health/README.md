# Infrastructure Health & Recovery

A shared, dependency-free health layer for the repository's automation projects.

## What it does
- Probes only explicitly configured public endpoints.
- Classifies DNS failures, connection refusal, timeouts, TLS failures, HTTP 5xx, 401/403/429 and browser policy blocks such as `net::ERR_BLOCKED_BY_ADMINISTRATOR`.
- Uses bounded retries with backoff for transient network/upstream failures.
- Does **not** retry policy blocks, authorization failures or rate limits aggressively.
- Tries only explicitly configured alternate URLs, and only for retryable network/upstream failures.
- Writes JSON, Markdown and JSONL incident evidence.
- Runs on a schedule and after pushes; GitHub Actions artifacts preserve each run's report.

## Run locally
```bash
python infrastructure-health/engine.py
python infrastructure-health/engine.py --config infrastructure-health/targets.json --output-dir /tmp/infra-health
```

## Add a monitored project
Add an entry to `targets.json` with a stable `id`, project name, primary URL, expected status codes and criticality. Alternatives must be approved public endpoints for the same service. Do not add authenticated URLs, secrets, customer data or private endpoints.

## Recovery policy
| Category | Automated response |
|---|---|
| DNS failure | bounded retry; report resolver/record checks; use only a configured approved alternate |
| Connection refused | bounded retry; report listener/service/firewall checks |
| Timeout / 5xx | bounded retry with backoff; try configured alternate |
| TLS error | report certificate/hostname/trust-store checks; never disable verification |
| 401 / 403 | stop; report authorization or policy block; no bypass |
| 429 | stop; respect service limits/Retry-After; no aggressive retries |
| ERR_BLOCKED_BY_ADMINISTRATOR | classify as policy block; request allowlisting or approved API; never evade |
| Unknown | preserve evidence and recommend targeted diagnosis |

A reachable URL means only that an HTTP endpoint responded. It does not mean the business workflow, ATS search, or catalog inspection succeeded.

## Browser error ingestion
Browser-based project adapters should pass their exception text through `classify_error()` (or persist it in their own structured run output). This gives Playwright errors such as `net::ERR_NAME_NOT_RESOLVED`, `net::ERR_CONNECTION_REFUSED` and `net::ERR_BLOCKED_BY_ADMINISTRATOR` the same category vocabulary.

## Notifications
The scheduled workflow opens or updates one deduplicated GitHub issue labelled `infra-health` when a target is degraded. GitHub Actions failure notifications remain available for failed critical checks. Configure repository notification preferences to receive them.
