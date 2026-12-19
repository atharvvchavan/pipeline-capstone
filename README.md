<div align="center">

# 🚦 Pipeline Capstone

**A tiny app, shipped through dev → staging → prod by a pipeline that gates every step and watches one real signal: error rate.**

[![CI/CD](https://github.com/atharvvchavan/pipeline-capstone/actions/workflows/pipeline.yml/badge.svg)](https://github.com/atharvvchavan/pipeline-capstone/actions)
![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-3.0-000000?logo=flask&logoColor=white)
![Docker](https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white)
![Logs](https://img.shields.io/badge/logs-structured%20JSON-blue)
![Signal](https://img.shields.io/badge/signal-error%20rate-orange)

[The app](#-the-app) · [Pipeline](#-the-pipeline) · [Gates](#-promotion-gates) · [Observability](#-observability-the-one-real-signal) · [Run it](#️-run-it-locally) · [Decisions](#-decisions-i-made)

</div>

---

## ✨ The app

A minimal Flask app with three endpoints. Every request is logged as one
line of JSON — "structured logging" means a machine can reliably parse
every log line, not just a human reading sentences.

| Endpoint | What it's for |
|---|---|
| `GET /` | The real job. Can be told to randomly fail via `FAIL_RATE`, used to rehearse a bad release |
| `GET /health` | "Are you alive?" — what the promotion gate checks after every deploy |
| `GET /metrics` | Request count, error count, error rate, uptime, as JSON |

---

## 🚥 The pipeline

One workflow, `.github/workflows/pipeline.yml`, runs on every push to `main`.

```mermaid
flowchart LR
  A([Push to main]) --> B[Build + test]
  B --> C[Deploy to dev]
  C -->|health check| D{Healthy?}
  D -->|no| X1([Stop])
  D -->|yes| E[Deploy to staging]
  E -->|health check| F{Healthy?}
  F -->|no| X2([Stop])
  F -->|yes| G[Human approval]
  G --> H[Deploy to production]
  H -->|health check + traffic| I[Check error rate]
  I -->|over threshold| J([ALERT - fails the job])
  I -->|under threshold| K([Release considered healthy])
```

| Job | What it does | Fails when |
|---|---|---|
| 🧪 **build_and_test** | Installs deps, does a basic import check | The app doesn't even import |
| 🧱 **deploy_dev** | Starts the app with `config/dev.env`, runs the health check | `/health` never returns 200 |
| 🧱 **deploy_staging** | Same, with `config/staging.env` | `/health` never returns 200 |
| 🚀 **deploy_prod** | Waits for human approval, starts with `config/prod.env`, sends traffic, checks error rate | Health check fails, **or** error rate crosses 10% |

Each stage only starts once the one before it has passed — that's `needs:` in the workflow file creating the gate.

---

## 🔐 Promotion gates

Two different kinds of gate, doing two different jobs:

| Gate | Checks | Stops what |
|---|---|---|
| 🩺 **Health check** (`scripts/health_check.sh`) | Is the process alive and responding at all? | Promotion to the next environment |
| 🙋 **Human approval** (GitHub Environment protection on `production`) | Does a person say this is OK to go live? | The final step, prod, from running unattended |
| 📈 **Error-rate alert** (`scripts/check_alert.py`) | Is it actually working under real traffic? | The pipeline run itself, after prod traffic |

**Why there are three, not one:** in testing, a deliberately broken release (40% failure rate on `/`) still *passed* the health check — `/health` is a separate, simple endpoint that doesn't touch the same code as real traffic. A release can be "up" and still broken. The alert is what catches that.

---

## 📊 Observability: the one real signal

**Error rate** — the share of requests returning HTTP 5xx — is the one
signal this project watches and alerts on.

| | |
|---|---|
| Measured by | `scripts/check_alert.py`, reading `logs/app.jsonl` |
| Window | Last 50 requests |
| Threshold | 10% |
| On breach | Prints an `ALERT:` block, exits code 1, fails the pipeline step |
| Dashboard | `dashboard/index.html` — total requests, total errors, error rate, HEALTHY/UNHEALTHY badge, and a line chart over time |

Full reasoning and what I'd add with more time: **[OBSERVABILITY.md](OBSERVABILITY.md)**.

---

## ▶️ Run it locally

```bash
pip install -r app/requirements.txt --break-system-packages

set -a; source config/dev.env; set +a
python3 app/app.py &
sleep 2

curl http://127.0.0.1:5001/health
curl http://127.0.0.1:5001/
curl http://127.0.0.1:5001/metrics
```

Run the gate and the alert check by hand:

```bash
bash scripts/health_check.sh http://127.0.0.1:5001/health 10
python3 scripts/check_alert.py logs/app.jsonl 0.1 50
```

Open `dashboard/index.html` in a browser to see the chart (regenerate `dashboard/metrics.json` first — see README section below or `OBSERVABILITY.md`).

### Settings (environment variables)

| Variable | Default | What it does |
|---|---|---|
| `APP_ENV` | `dev` | Which environment this instance thinks it is (shown in logs and responses) |
| `PORT` | `5000` | Which port the app listens on |
| `FAIL_RATE` | `0` | Fraction of `/` requests that fail on purpose — used to rehearse a bad release |
| `LOG_FILE` | `logs/app.jsonl` | Where structured logs are written |

---

## 🗂️ Project layout

.
├── app/
│ ├── app.py the Flask app: /, /health, /metrics, structured logging
│ └── requirements.txt
├── config/
│ ├── dev.env environment-specific settings
│ ├── staging.env
│ └── prod.env
├── scripts/
│ ├── health_check.sh the promotion gate
│ └── check_alert.py the error-rate alert
├── dashboard/
│ ├── index.html the observability dashboard
│ └── metrics.json snapshot generated from the logs
├── .github/workflows/
│ └── pipeline.yml the pipeline: build → dev → staging → approval → prod
├── Dockerfile same image for every environment
├── logs/app.jsonl structured logs land here when the app runs
└── OBSERVABILITY.md the write-up: what signal, why, what's next


---

## 🧠 Decisions I made

| Decision | Why |
|---|---|
| Error rate over uptime as the one signal | Uptime can look fine while real requests fail — error rate answers "did it work?" directly |
| Health check and alert kept separate | Proven in testing that a health check alone misses real failures |
| Same Docker image across all three environments | What's tested in staging is bit-for-bit what reaches prod — only the config differs |
| Approval gate only on `production`, not dev/staging | Dev and staging should move fast; prod is the one that needs a human |
| JSON-lines logging instead of plain text | A dashboard or script can reliably pull fields out of every line |
| Threshold at 10% error rate, window of 50 requests | Small enough to catch a real problem fast, large enough to not fire on one fluke request |

---
