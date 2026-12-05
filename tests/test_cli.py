from pathlib import Path
from agent_repo_ready.cli import audit, main


def make_repo(tmp_path: Path, complete: bool) -> Path:
    (tmp_path / "README.md").write_text("# Demo\n## Install\npip install .\n## Test\npytest\n")
    if complete:
        (tmp_path / "LICENSE").write_text("MIT\n")
        (tmp_path / "AGENTS.md").write_text("Run pytest before committing.\n")
        (tmp_path / ".gitignore").write_text(".env\n__pycache__/\n")
        (tmp_path / "tests").mkdir()
        (tmp_path / "tests" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
        wf = tmp_path / ".github" / "workflows"
        wf.mkdir(parents=True)
        (wf / "ci.yml").write_text("name: ci\n")
    return tmp_path


def test_complete_repo_scores_full(tmp_path):
    checks = audit(make_repo(tmp_path, complete=True))
    assert sum(c.earned for c in checks) == sum(c.points for c in checks) == 100


def test_bare_repo_scores_low(tmp_path):
    checks = audit(make_repo(tmp_path, complete=False))
    assert sum(c.earned for c in checks) < 50


def test_secret_leak_detected(tmp_path):
    repo = make_repo(tmp_path, complete=True)
    (repo / "config.py").write_text("KEY = 'AKIA" + "A" * 16 + "'\n")
    leak = [c for c in audit(repo) if c.name.startswith("No obvious")][0]
    assert not leak.passed


def test_min_score_exit_code(tmp_path, capsys):
    repo = make_repo(tmp_path, complete=False)
    assert main([str(repo), "--min-score", "90"]) == 1
    assert main([str(repo)]) == 0
