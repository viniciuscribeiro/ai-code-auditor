# Sentinel · AI Code Auditor

![Banner](docs/portfolio-banner.svg)

[Português](README.md)

An independent AI-assisted engineering portfolio project: read-only code auditing with deterministic Python AST checks, credential heuristics, public GitHub imports and optional local Ollama explanations. It is not a security certification.

## Run locally

Python 3.12 and Node 24+ are required. No paid services.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
cd frontend && npm ci && npm run build && cd ..
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8103
```

Open http://127.0.0.1:8103; OpenAPI is at `/docs`. On Windows use `py -3.12` and `.venv\Scripts\python`. For frontend development use `npm run dev` on port 5103. `docker compose up --build` provides a non-root image and isolated volume; Docker execution has not been verified on the development host.

## Implemented behavior

The analyzer detects dynamic code execution, unsafe deserialization, shell execution, broad exception handling, oversized functions/modules, possible hardcoded secrets, JS HTML sinks and unpinned Python dependencies. Findings include severity, location, rule, remediation and heuristic confidence. Source is never executed or persisted. History and JSON exports contain findings only.

The public GitHub integration imports up to 50 supported safe-path files / 1 MB. The opt-in OSV action checks exact PyPI pins by sending only package metadata and returns timestamped advisory IDs. It does not resolve transitive dependencies. Default explanations are deterministic; set `OLLAMA_MODEL` and optionally `OLLAMA_URL` to use a configured local model. No models are downloaded automatically.

Set an environment `API_KEY` for shared-key authentication; the UI sends it in `X-API-Key`. With no key, use loopback only. `.env.example` is a reference and is not automatically loaded. This is not ready for an Internet-facing multiuser deployment: TLS, RBAC, user isolation, quotas and rate limiting are outside the implemented scope.

## Architecture and evidence

React/TypeScript → FastAPI request boundary → AST/regex analysis → SQLite findings. Optional fixed-host GitHub and OSV HTTP calls; optional operator-configured Ollama. SQLite schema version 1 initializes idempotently. No distributed queue or PostgreSQL is needed for this local demo.

Run `python -m pytest -q`, `python scripts/benchmark.py`, and `npm run build` / `npm audit` from `frontend`. See [validation](docs/VALIDATION.md), [test output](docs/test-results.txt) and [measured benchmark](docs/benchmark.json). The synthetic benchmark covers 100 files and 3,000 lines over 20 repetitions, excluding API/storage/network. CI repeats the checks.

Limitations: heuristic findings may be wrong or incomplete; JS has no AST/taint engine, GitHub imports have explicit limits, quality score is a rule-based presentation metric, Ollama requires external setup and was not tested with a loaded model here. No automatic PR writing is implemented; review/export reports manually. A static preview is never described as a hosted backend. No customer data or credentials are used. No paid services were purchased. Original code is MIT; dependencies retain their licenses.


## Demonstração visual / Visual demonstration

![Recorded local API results, rendered offline](docs/site/demo.gif)

Visualização offline de chamadas reais à API local, não captura de tela nem backend público. / Offline rendering of recorded local API calls, not a frontend screenshot or hosted backend. See [coordinator review](docs/coordinator-review.md).
