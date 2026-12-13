"""Read-only deterministic checks. Source code is never executed or retained."""

import ast
import re
from collections import Counter

RULES = {
    "PY001": (
        "critical",
        "Dynamic code execution",
        "Replace eval/exec with explicit parsing and an allowlist.",
    ),
    "PY002": (
        "high",
        "Shell command execution",
        "Pass an argument list with shell=False; validate all input.",
    ),
    "PY003": (
        "high",
        "Unsafe deserialization",
        "Use JSON or a schema-validated format for untrusted input.",
    ),
    "PY004": (
        "medium",
        "Broad exception handling",
        "Catch specific exceptions and record contextual diagnostics.",
    ),
    "PY005": (
        "medium",
        "Oversized function",
        "Split this function into focused units with explicit interfaces.",
    ),
    "SEC001": (
        "critical",
        "Possible hardcoded credential",
        "Revoke exposed credentials, remove them, and load secrets from the environment.",
    ),
    "DEP001": (
        "medium",
        "Unpinned dependency",
        "Pin and lock dependency versions; check advisories with OSV.",
    ),
    "ARCH001": (
        "low",
        "Large source module",
        "Separate responsibilities into smaller modules.",
    ),
    "JS001": (
        "high",
        "Potential HTML injection",
        "Use textContent or a vetted sanitizer for untrusted HTML.",
    ),
    "PARSE001": (
        "low",
        "Python syntax could not be parsed",
        "Correct syntax before repeating AST analysis.",
    ),
}


def analyze(files: dict[str, str]) -> dict:
    findings: list[dict] = []

    def add(rule: str, path: str, line: int):
        severity, title, fix = RULES[rule]
        if not any(
            f["rule"] == rule and f["path"] == path and f["line"] == line
            for f in findings
        ):
            findings.append(
                {
                    "rule": rule,
                    "path": path,
                    "line": line,
                    "severity": severity,
                    "title": title,
                    "recommendation": fix,
                    "engine": "deterministic",
                    "confidence": "heuristic",
                }
            )

    for path, source in files.items():
        lines = source.splitlines()
        if len(lines) > 400:
            add("ARCH001", path, 1)
        for n, line in enumerate(lines, 1):
            if re.search(
                r"(?i)(?:api[_-]?key|secret|password|access[_-]?token)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
                line,
            ) or re.search(r"(?:ghp_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16})", line):
                add("SEC001", path, n)
            if path.endswith((".js", ".ts", ".tsx", ".jsx")) and re.search(
                r"\.innerHTML\s*=|dangerouslySetInnerHTML", line
            ):
                add("JS001", path, n)
            if (
                path.endswith("requirements.txt")
                and line.strip()
                and not line.lstrip().startswith("#")
                and "==" not in line
            ):
                add("DEP001", path, n)
        if not path.endswith(".py"):
            continue
        try:
            tree = ast.parse(source)
        except (SyntaxError, RecursionError):
            add("PARSE001", path, 1)
            continue
        aliases = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                aliases.update({a.asname or a.name: a.name for a in node.names})
            if isinstance(node, ast.ImportFrom):
                aliases.update(
                    {a.asname or a.name: f"{node.module}.{a.name}" for a in node.names}
                )

        def name(node):
            if isinstance(node, ast.Name):
                return aliases.get(node.id, node.id)
            if isinstance(node, ast.Attribute):
                return name(node.value) + "." + node.attr
            return ""

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = name(node.func)
                if fn in ("eval", "exec", "builtins.eval", "builtins.exec"):
                    add("PY001", path, node.lineno)
                if fn in ("os.system", "os.popen") or (
                    fn.startswith("subprocess.")
                    and any(
                        k.arg == "shell"
                        and isinstance(k.value, ast.Constant)
                        and k.value.value is True
                        for k in node.keywords
                    )
                ):
                    add("PY002", path, node.lineno)
                if fn in ("pickle.load", "pickle.loads", "yaml.load"):
                    add("PY003", path, node.lineno)
            if isinstance(node, ast.ExceptHandler) and (
                node.type is None or name(node.type) in ("Exception", "BaseException")
            ):
                add("PY004", path, node.lineno)
            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and (node.end_lineno or node.lineno) - node.lineno > 50
            ):
                add("PY005", path, node.lineno)
    counts = Counter(f["severity"] for f in findings)
    return {
        "findings": findings,
        "counts": dict(counts),
        "files": len(files),
        "lines": sum(len(x.splitlines()) for x in files.values()),
        "score": max(
            0,
            100
            - sum(
                {"critical": 25, "high": 12, "medium": 5, "low": 2}[f["severity"]]
                for f in findings
            ),
        ),
        "coverage": "Python AST, credential heuristics, JS HTML sinks, requirements pinning; no execution or completeness guarantee",
    }
