from contextlib import contextmanager
import asyncio
import hmac
import json
import os
import re
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator
from .analyzer import analyze
from .http_guard import HttpGuard

DB = os.getenv("DATABASE_PATH", "data/audits.sqlite3")
app = FastAPI(
    title="AI Code Auditor",
    version="0.1.0",
    description="Read-only local portfolio auditor. Findings are heuristics, not a certification.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5103", "http://127.0.0.1:5103"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.add_middleware(HttpGuard, max_body_bytes=3_000_000)


@app.exception_handler(httpx.HTTPError)
async def upstream_error(request, exc):
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=502, content={"detail": "External service unavailable; retry later"}
    )


def authorize(x_api_key: str = Header(default="")):
    expected = os.getenv("API_KEY", "")
    if expected and not hmac.compare_digest(expected, x_api_key):
        raise HTTPException(401, "Invalid API key")


@contextmanager
def db():
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB, timeout=10)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS audits (id TEXT PRIMARY KEY, created TEXT NOT NULL, name TEXT NOT NULL, result TEXT NOT NULL)"
    )
    conn.execute("PRAGMA user_version=1")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


class Scan(BaseModel):
    name: str = Field(default="Local review", min_length=1, max_length=120)
    files: dict[str, str]

    @field_validator("files")
    @classmethod
    def limits(cls, files):
        if (
            not 1 <= len(files) <= 150
            or sum(len(s.encode()) for s in files.values()) > 2_000_000
        ):
            raise ValueError("Expected 1–150 files and at most 2 MB")
        for path, content in files.items():
            if (
                not re.fullmatch(r"[\w./ -]{1,180}", path)
                or ".." in path
                or path.startswith(("/", "\\"))
                or len(content) > 200_000
            ):
                raise ValueError("Unsafe path or oversized file")
        return files


class Repository(BaseModel):
    repository: str = Field(pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def save_scan(scan: Scan, import_scope: str | None = None):
    start = time.perf_counter()
    result = analyze(scan.files)
    result.update(
        id=uuid.uuid4().hex,
        name=scan.name,
        created=datetime.now(timezone.utc).isoformat(),
        duration_ms=round((time.perf_counter() - start) * 1000, 3),
    )
    if import_scope:
        result["import_scope"] = import_scope
    with db() as conn:
        conn.execute(
            "INSERT INTO audits VALUES (?, ?, ?, ?)",
            (result["id"], result["created"], scan.name, json.dumps(result)),
        )
    return result


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "local", "auth": bool(os.getenv("API_KEY"))}


@app.post("/api/audits", dependencies=[Depends(authorize)])
async def scan(payload: Scan):
    return await asyncio.to_thread(save_scan, payload)


@app.get("/api/audits", dependencies=[Depends(authorize)])
def history():
    with db() as conn:
        return [
            json.loads(row[0])
            for row in conn.execute(
                "SELECT result FROM audits ORDER BY created DESC LIMIT 100"
            )
        ]


@app.post("/api/github", dependencies=[Depends(authorize)])
async def github(payload: Repository):
    async with httpx.AsyncClient(timeout=15, follow_redirects=False) as client:
        base = f"https://api.github.com/repos/{payload.repository}"
        meta = await client.get(base)
        if meta.status_code != 200:
            raise HTTPException(422, "Public repository unavailable")
        metadata = external_object(meta)
        branch = metadata.get("default_branch")
        if not isinstance(branch, str) or not branch:
            raise HTTPException(502, "Malformed GitHub repository metadata")
        tree_response = await client.get(
            f"{base}/git/trees/{branch}", params={"recursive": "1"}
        )
        if tree_response.status_code != 200:
            raise HTTPException(422, "Repository tree unavailable")
        tree = external_object(tree_response)
        entries = tree.get("tree")
        if not isinstance(entries, list) or any(
            not isinstance(entry, dict)
            or not all(
                isinstance(entry.get(key), str) for key in ("type", "path", "sha")
            )
            or not isinstance(entry.get("size", 0), int)
            for entry in entries
        ):
            raise HTTPException(502, "Malformed GitHub tree response")
        candidates = [
            x
            for x in entries
            if x["type"] == "blob"
            and x.get("size", 0) <= 100_000
            and re.fullmatch(r"[\w./ -]{1,180}", x["path"])
            and ".." not in x["path"]
            and x["path"].endswith((".py", ".js", ".ts", ".tsx", "requirements.txt"))
        ][:50]
        files = {}
        import base64

        for entry in candidates:
            response = await client.get(f"{base}/git/blobs/{entry['sha']}")
            if response.status_code == 200:
                blob = external_object(response)
                encoded = blob.get("content")
                if not isinstance(encoded, str) or blob.get("encoding") != "base64":
                    raise HTTPException(502, "Malformed GitHub blob response")
                try:
                    content = base64.b64decode(
                        "".join(encoded.split()), validate=True
                    ).decode("utf-8", errors="replace")
                except ValueError:
                    raise HTTPException(502, "Malformed GitHub blob encoding")
                if sum(map(len, files.values())) + len(content) > 1_000_000:
                    break
                files[entry["path"]] = content
    if not files:
        raise HTTPException(422, "No supported source files")
    result = await asyncio.to_thread(
        save_scan,
        Scan(name=payload.repository[:120], files=files),
        "First 50 supported safe-path files, maximum 1 MB; public GitHub read-only; incomplete repository coverage",
    )
    return result


class Dependencies(BaseModel):
    requirements: str = Field(max_length=30_000)


def external_object(response: httpx.Response, status_code: int = 502) -> dict:
    try:
        data = response.json()
    except ValueError:
        raise HTTPException(status_code, "External service returned invalid JSON")
    if not isinstance(data, dict):
        raise HTTPException(status_code, "External service returned an invalid object")
    return data


@app.post("/api/dependencies", dependencies=[Depends(authorize)])
async def dependencies(payload: Dependencies):
    packages = []
    for line in payload.requirements.splitlines():
        match = re.fullmatch(
            r"\s*([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+)\s*(?:#.*)?", line
        )
        if match:
            packages.append(
                {
                    "package": {"name": match[1], "ecosystem": "PyPI"},
                    "version": match[2],
                }
            )
    if not packages or len(packages) > 100:
        raise HTTPException(422, "Provide 1–100 exact PyPI pins (name==version)")
    async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
        response = await client.post(
            "https://api.osv.dev/v1/querybatch", json={"queries": packages}
        )
        response.raise_for_status()
    results = external_object(response).get("results")
    if not isinstance(results, list) or len(results) != len(packages):
        raise HTTPException(502, "Incomplete OSV response; advisory status is unknown")
    for result in results:
        if not isinstance(result, dict) or "error" in result:
            raise HTTPException(502, "Invalid OSV result; advisory status is unknown")
        vulnerabilities = result.get("vulns", [])
        if not isinstance(vulnerabilities, list) or any(
            not isinstance(vulnerability, dict)
            or not isinstance(vulnerability.get("id"), str)
            or not vulnerability["id"]
            for vulnerability in vulnerabilities
        ):
            raise HTTPException(
                502, "Invalid OSV advisories; advisory status is unknown"
            )
    return {
        "source": "https://api.osv.dev/v1/querybatch",
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "scope": "Exact PyPI pins only; transitive dependencies are not resolved. Advisory IDs are not exploitability verdicts.",
        "packages": [
            {
                "name": p["package"]["name"],
                "version": p["version"],
                "advisories": r.get("vulns", []),
            }
            for p, r in zip(packages, results)
        ],
    }


@app.get("/api/audits/{audit_id}/report", dependencies=[Depends(authorize)])
def report(audit_id: str):
    with db() as conn:
        row = conn.execute(
            "SELECT result FROM audits WHERE id=?", (audit_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Audit not found")
    return Response(
        row[0],
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="audit-report.json"'},
    )


@app.post("/api/audits/{audit_id}/explain", dependencies=[Depends(authorize)])
async def explain(audit_id: str):
    with db() as conn:
        row = conn.execute(
            "SELECT result FROM audits WHERE id=?", (audit_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Audit not found")
    result = json.loads(row[0])
    if not os.getenv("OLLAMA_MODEL"):
        return {
            "mode": "deterministic",
            "text": "\n".join(sorted({f["recommendation"] for f in result["findings"]}))
            or "No findings within the supported checks.",
        }
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                os.getenv("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/generate",
                json={
                    "model": os.environ["OLLAMA_MODEL"],
                    "stream": False,
                    "prompt": "Explain remediation for these heuristic findings. No source or secrets are provided. Do not claim verified vulnerabilities. Findings: "
                    + json.dumps(result["findings"]),
                },
            )
            response.raise_for_status()
            generated = external_object(response, 503).get("response")
            if not isinstance(generated, str) or not generated.strip():
                raise HTTPException(
                    503, "Configured Ollama returned no valid explanation"
                )
            return {"mode": "ollama", "text": generated}
    except (httpx.HTTPError, KeyError):
        raise HTTPException(503, "Configured Ollama model unavailable")


# Serve a real built frontend from the same origin when available.
from fastapi.staticfiles import StaticFiles

frontend_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
