import json
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.analyzer import analyze

files = {
    f"module{i}.py": "import pickle\ndef parse(payload):\n    return pickle.loads(payload)\n"
    * 10
    for i in range(100)
}
samples = []
for _ in range(20):
    start = time.perf_counter()
    result = analyze(files)
    samples.append((time.perf_counter() - start) * 1000)
report = {
    "python": platform.python_version(),
    "platform": platform.platform(),
    "runs": 20,
    "files_per_run": 100,
    "lines_per_run": result["lines"],
    "findings": len(result["findings"]),
    "median_ms": statistics.median(samples),
    "p95_ms": sorted(samples)[18],
    "scope": "In-process AST and regex analysis, excludes API and persistence; synthetic source never executed",
}
out = Path("docs/benchmark.json")
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
