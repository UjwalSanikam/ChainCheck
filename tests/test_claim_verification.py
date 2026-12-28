import io
import json
import subprocess
from types import SimpleNamespace

import pytest

from src.claim_verification import verify
from src.reliability_v6 import sha
from web import server


@pytest.fixture
def checkout(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    git("init")
    (tmp_path / "module.py").write_bytes(
        b"# Example\ndef example():\n    pass\n\nif False:\n    def conditional():\n        pass\n"
    )
    (tmp_path / "pyproject.toml").write_text(
        '[build-system]\nrequires = ["build"]\n[project]\ndependencies = ["example>=2"]\n',
        encoding="utf-8",
    )
    (tmp_path / "report.xml").write_text(
        '<testsuites><testsuite><testcase classname="suite" name="success"/>'
        '<testcase classname="suite" name="failure"><failure/></testcase>'
        '<testcase classname="suite" name="skip"><skipped/></testcase>'
        '<testcase classname="suite" name="ambiguous"/>'
        '<testcase classname="suite" name="ambiguous"/></testsuite></testsuites>',
        encoding="utf-8",
    )
    source = (tmp_path / "module.py").read_bytes()
    git("-c", "core.autocrlf=false", "add", ".")
    git(
        "-c",
        "user.name=ChainCheck Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-m",
        "fixtures",
    )
    (tmp_path / "module.py").write_text("def uncommitted():\n    pass\n", encoding="utf-8")
    return tmp_path, git("rev-parse", "HEAD"), source


def test_verifies_declaration_in_pinned_blob_and_ignores_worktree(checkout):
    repo, commit, source = checkout
    claim = {"type": "python_function", "commit": commit, "path": "module.py", "target": "example"}
    result = verify(repo, claim)
    assert result["status"] == "VERIFIED"
    assert result["evidence"] == {
        "sha256": sha(source),
        "line_start": 2,
        "line_end": 3,
        "excerpt": "def example():\n    pass",
    }
    for target in ("uncommitted", "conditional"):
        assert verify(repo, {**claim, "target": target})["status"] == "UNRESOLVED"
    assert verify(repo, {**claim, "type": "arbitrary_capability"})["status"] == "UNRESOLVED"
    assert verify(repo, {**claim, "path": "absent.py"})["status"] == "EVIDENCE_REQUEST"
    assert verify(repo, {**claim, "commit": "0" * 40})["status"] == "EVIDENCE_REQUEST"
    with pytest.raises(ValueError):
        verify(repo, {**claim, "path": "../module.py"})


def test_dependency_requires_exact_project_entry(checkout):
    repo, commit, _ = checkout
    claim = {
        "type": "project_dependency",
        "commit": commit,
        "path": "pyproject.toml",
        "target": "example>=2",
    }
    result = verify(repo, claim)
    assert result["status"] == "VERIFIED"
    assert result["evidence"]["field"] == "project.dependencies"
    for target in ("example", "build"):
        assert verify(repo, {**claim, "target": target})["status"] == "UNRESOLVED"


def test_report_requires_one_passing_match(checkout):
    repo, commit, _ = checkout
    claim = {"type": "recorded_test_pass", "commit": commit, "path": "report.xml"}
    result = verify(repo, {**claim, "target": "suite::success"})
    assert result["status"] == "VERIFIED"
    assert result["evidence"]["recorded_outcome"] == "passed"
    assert 'name="success"' in result["evidence"]["excerpt"]
    for name in ("failure", "skip", "ambiguous", "missing"):
        assert verify(repo, {**claim, "target": f"suite::{name}"})["status"] == "UNRESOLVED"


def test_local_api_verifies_and_limits_checkout_scope(checkout, monkeypatch):
    repo, commit, _ = checkout
    monkeypatch.setattr(server, "PROJECT_ROOT", repo)

    def post(repository):
        payload = {
            "repository": repository,
            "claim": {
                "type": "python_function",
                "commit": commit,
                "path": "module.py",
                "target": "example",
            },
        }
        body = json.dumps(payload).encode()
        captured = []
        request = SimpleNamespace(
            path="/api/claims/verify",
            headers={"Content-Length": str(len(body))},
            rfile=io.BytesIO(body),
            _send_json=lambda data, status=200: captured.append((status, data)),
        )
        server.Handler.do_POST(request)
        return captured[0]

    status, result = post(".")
    assert status == 200
    assert result["status"] == "VERIFIED"
    assert post("../other")[0] == 400
    assert post("docs")[0] == 400
