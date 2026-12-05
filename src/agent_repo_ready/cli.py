"""Score how ready a repository is for an AI coding agent (Grok Build, etc.).

Checks the things an agent actually needs before it can work safely:
a README with run/test commands, a license, tests, CI, agent instructions
(AGENTS.md), a .gitignore that covers secrets, and no obvious leaked keys.
Pure standard library, no network.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SECRET_PATTERNS = [
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("generic api key assignment", re.compile(r"(?i)(api[_-]?key|secret|token)\s*=\s*['\"][A-Za-z0-9_\-]{20,}['\"]")),
]
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


@dataclass
class Check:
    name: str
    passed: bool
    points: int
    earned: int
    hint: str


def _files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*") if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS)]


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")[:200_000]
    except OSError:
        return ""


def audit(root: Path) -> list[Check]:
    root = root.resolve()
    files = _files(root)
    names = {p.name.lower() for p in files}
    rels = {str(p.relative_to(root)).lower() for p in files}
    checks: list[Check] = []

    readme = next((p for p in files if p.name.lower().startswith("readme")), None)
    readme_text = _read(readme).lower() if readme else ""
    has_run = bool(re.search(r"(install|usage|quick ?start|getting started|运行|安装)", readme_text))
    has_test_cmd = bool(re.search(r"(pytest|npm test|cargo test|go test|make test|测试)", readme_text))
    checks.append(Check("README with install/run instructions", bool(readme and has_run), 20,
                        20 if readme and has_run else (10 if readme else 0),
                        "Add a README with install and run commands an agent can copy."))
    checks.append(Check("Test command documented", has_test_cmd, 10, 10 if has_test_cmd else 0,
                        "Document the exact test command in the README."))

    has_license = any(n.startswith(("license", "licence", "copying")) for n in names)
    checks.append(Check("License file", has_license, 10, 10 if has_license else 0,
                        "Add a LICENSE so agents and users know the terms."))

    has_tests = any(("test" in r or "spec" in r) and r.endswith((".py", ".js", ".ts", ".go", ".rs")) for r in rels)
    checks.append(Check("Automated tests present", has_tests, 20, 20 if has_tests else 0,
                        "Add at least one automated test an agent can run to verify changes."))

    has_ci = any(r.startswith(".github/workflows/") for r in rels) or ".gitlab-ci.yml" in names
    checks.append(Check("CI workflow", has_ci, 10, 10 if has_ci else 0,
                        "Add a CI workflow so every change is checked automatically."))

    has_agents = "agents.md" in names or "claude.md" in names or ".cursorrules" in names
    checks.append(Check("Agent instructions (AGENTS.md)", has_agents, 15, 15 if has_agents else 0,
                        "Add AGENTS.md: build/test commands, conventions, and off-limits paths."))

    gitignore = _read(root / ".gitignore") if (root / ".gitignore").exists() else ""
    covers_secrets = ".env" in gitignore
    checks.append(Check(".gitignore covers .env", covers_secrets, 5, 5 if covers_secrets else 0,
                        "Add .env to .gitignore."))

    leaks = []
    for p in files:
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".zip", ".pdf"}:
            continue
        text = _read(p)
        for label, pat in SECRET_PATTERNS:
            if pat.search(text):
                leaks.append(f"{p.relative_to(root)}: {label}")
    checks.append(Check("No obvious leaked secrets", not leaks, 10, 10 if not leaks else 0,
                        "Remove and rotate: " + "; ".join(leaks[:5]) if leaks else ""))
    return checks


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="agent-repo-ready", description=__doc__)
    ap.add_argument("path", nargs="?", default=".", help="repository path (default: .)")
    ap.add_argument("--json", action="store_true", help="output JSON")
    ap.add_argument("--min-score", type=int, default=0, help="exit 1 below this score (for CI)")
    args = ap.parse_args(argv)

    checks = audit(Path(args.path))
    score = sum(c.earned for c in checks)
    total = sum(c.points for c in checks)
    if args.json:
        print(json.dumps({"score": score, "total": total, "checks": [asdict(c) for c in checks]}, indent=2))
    else:
        for c in checks:
            mark = "PASS" if c.passed else "MISS"
            print(f"[{mark}] {c.name} ({c.earned}/{c.points})")
            if not c.passed and c.hint:
                print(f"       -> {c.hint}")
        print(f"\nScore: {score}/{total}")
    return 1 if score < args.min_score else 0


if __name__ == "__main__":
    sys.exit(main())
