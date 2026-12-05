# agent-repo-ready

Score how ready a repository is for an AI coding agent (Grok Build, Claude Code, Codex, ...).

Agents fail on repos that lack the basics: no run command, no tests, no
`AGENTS.md`, or a leaked key in the tree. This tool checks those in one
offline pass and tells you exactly what to fix.

## Install

```bash
pip install -e .
```

## Usage

```bash
agent-repo-ready .            # audit the current repository
agent-repo-ready . --json     # machine-readable output
agent-repo-ready . --min-score 80   # exit 1 below 80 (for CI)
```

## What it checks (100 points)

| Check | Points |
|---|---|
| README with install/run instructions | 20 |
| Test command documented | 10 |
| License file | 10 |
| Automated tests present | 20 |
| CI workflow | 10 |
| Agent instructions (`AGENTS.md`) | 15 |
| `.gitignore` covers `.env` | 5 |
| No obvious leaked secrets | 10 |

## Test

```bash
python -m pytest -q
```

Pure standard library, no network, deterministic output. MIT licensed.
