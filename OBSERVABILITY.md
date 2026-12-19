# Observability Note

## The one real signal: error rate

I chose **error rate** (the share of requests returning HTTP 5xx) as the
one signal I watch and alert on.

Why this one, and not uptime or CPU:
- Uptime can look perfectly fine while every real request is failing.
- Error rate answers the actual question: "did the release work?"
- It's cheap to compute from data I already have (structured logs).

## How it's measured

Every request is logged as one JSON line (see `app/app.py`,
`log_request`) with a `status_code` field. `scripts/check_alert.py`
reads the last N log lines, counts how many had `status_code >= 500`,
divides by N.

Threshold: **10%**. If more than 10% of the last 50 requests failed,
the script prints an ALERT and exits code 1. In the pipeline, that
non-zero exit code fails the `deploy_prod` job.

## Decision I had to make: health check vs. alert are different things

I deliberately deployed a "bad" version with a 40% simulated failure
rate on `/`, and the health check still passed — because `/health` is
a separate, simple endpoint that doesn't exercise the same code path as
real traffic. The deploy would have looked "green" while serving errors
to 4 in 10 users.

So there are two separate gates:
1. **Health check** — "is the process alive at all?" Blocks promotion
   between environments.
2. **Error-rate alert** — "is it actually working under real traffic?"
   Runs after traffic hits prod, treated as a release-health alert.

## What the dashboard shows

`dashboard/index.html` reads `dashboard/metrics.json` and shows total
requests, total errors, overall error rate, a HEALTHY/UNHEALTHY badge,
and a line chart of error rate over recent requests.

## What I'd add with more time

- Ship metrics to a real time-series store (Prometheus) instead of
  parsing log files, so the dashboard updates live.
- Automatic rollback on alert, instead of just failing the job.
- A second signal (p95 latency) to catch slow-but-technically-working
  releases, which error rate alone won't catch.