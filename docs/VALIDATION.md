# Validation ledger · 2026-12-12

Local Windows 11 / Python 3.12.10 / Node 26.13.1. No paid services.

| Check | Evidence | Outcome |
|---|---|---|
| Unit/integration/security | `test-results.txt` | 20 passing tests, including grouped ASGI boundary cases |
| React/TypeScript build | `build-results.txt` | Passed |
| npm dependencies including dev | `npm-audit.json` | Zero advisories at time of check |
| AST benchmark | `benchmark.json` | 100 files / 3,000 lines / 20 repetitions; measured output |
| Live OSV | `osv-live-check.json` | Actual public service response for synthetic dependency fixture |
| Live GitHub import | `github-live-check.json` | Read-only public repository response; inspect status and explicit scope |

Security checks cover path traversal rejection, shared-key access, report 404, source-not-executed invariant, redaction/no raw-source persistence, input validation and HTTP body/header boundary behavior. This is a targeted implementation review, not an exhaustive penetration test.

Corrections during validation: closed SQLite connections explicitly (Windows file lock surfaced during benchmark); fixed AST score syntax before tests; updated FastAPI/pytest to patched releases; upgraded vulnerable Vite 6.4.1 to 6.4.6; constrained GitHub paths and made upstream HTTP failures explicit 502 responses; persisted GitHub import scope.

TestClient currently emits a Starlette deprecation warning for httpx (not a failed test). Docker execution, live Ollama inference and pull-request write integration remain unvalidated/unimplemented as described in README. Browser evidence is recorded separately by the coordinating reviewer. Do not interpret passing tests or absence of advisory matches as a complete security guarantee.



Additional regression review: malformed/incomplete OSV JSON now returns 502 instead of a misleading empty clean report; malformed/empty Ollama output returns 503; malformed GitHub metadata returns 502. Mocked regression cases are included in the 20 passing tests.
