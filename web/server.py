"""Local web frontend server for ChainCheck.

This intentionally uses only the Python standard library so the UI works with
the existing project dependencies. It serves static files, exposes processed
artifacts as JSON, and runs pipeline.py as a background job.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from demo.artifact_adapter import (
    ReplayArtifactError,
    build_demo_payload,
    build_live_payload,
    completeness,
    raw_artifact,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
DATA_DIR = PROJECT_ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"

HOST = "127.0.0.1"
PORT = 8765
DEFAULT_PROVIDER = "ollama"
DEFAULT_OLLAMA_MODEL = "phi3:latest"
PYTHON_EXECUTABLE = (
    PROJECT_ROOT / ".venv" / "bin" / "python"
    if (PROJECT_ROOT / ".venv" / "bin" / "python").exists()
    else Path(sys.executable)
)

ARTIFACTS = {
    "questions": "questions.json",
    "template_questions": "due_diligence_questions.json",
    "risks": "vc_risk_report.json",
    "audit": "audited_vc_report.json",
    "evidence": "structured_evidence.json",
    "contradictions": "contradiction_evidence.json",
    "graph": "fused_knowledge_graph.json",
    "eval": "eval_results.json",
}


class PipelineJob:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.running = False
        self.started_at: float | None = None
        self.finished_at: float | None = None
        self.returncode: int | None = None
        self.command: list[str] = []
        self.logs: list[str] = []

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "running": self.running,
                "started_at": self.started_at,
                "finished_at": self.finished_at,
                "returncode": self.returncode,
                "command": self.command,
                "logs": self.logs[-600:],
            }

    def start(self, command: list[str]) -> bool:
        with self.lock:
            if self.running:
                return False
            self.running = True
            self.started_at = time.time()
            self.finished_at = None
            self.returncode = None
            self.command = command
            self.logs = ["$ " + " ".join(command)]

        thread = threading.Thread(target=self._run, args=(command,), daemon=True)
        thread.start()
        return True

    def _run(self, command: list[str]) -> None:
        try:
            process = subprocess.Popen(
                command,
                cwd=PROJECT_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            assert process.stdout is not None
            for line in process.stdout:
                with self.lock:
                    self.logs.append(line.rstrip())
            returncode = process.wait()
        except Exception as exc:  # pragma: no cover - surfaced in UI
            returncode = -1
            with self.lock:
                self.logs.append(f"Server failed to launch pipeline: {exc}")

        with self.lock:
            self.running = False
            self.finished_at = time.time()
            self.returncode = returncode
            self.logs.append(f"Pipeline exited with code {returncode}")


JOB = PipelineJob()


class LiveJob(PipelineJob):
    """Explicit live-analysis job; replay never reads this job's artifacts."""

    def __init__(self) -> None:
        super().__init__()
        self.run_id = ""
        self.started_files: dict[str, int] = {}
        self.changed_files: set[str] = set()
        self.result: dict | None = None
        self.error: str | None = None

    def snapshot(self) -> dict:
        data = super().snapshot()
        with self.lock:
            data.update(
                {
                    "run_id": self.run_id,
                    "changed_files": sorted(self.changed_files),
                    "result": self.result,
                    "error": self.error,
                }
            )
        return data

    def start_live(self, command: list[str]) -> bool:
        with self.lock:
            if self.running:
                return False
            self.run_id = uuid.uuid4().hex[:12]
            self.started_files = {
                p.name: p.stat().st_mtime_ns for p in PROCESSED_DIR.glob("*.json")
            }
            self.changed_files = set()
            self.result = None
            self.error = None
        return self.start(command)

    def _run(self, command: list[str]) -> None:
        super()._run(command)
        with self.lock:
            if self.returncode == 0:
                self.changed_files = {
                    p.name
                    for p in PROCESSED_DIR.glob("*.json")
                    if p.stat().st_mtime_ns > self.started_files.get(p.name, 0)
                }
                try:
                    self.result = build_live_payload(PROCESSED_DIR, self.changed_files)
                except ReplayArtifactError as exc:
                    self.error = str(exc)
                    self.returncode = 1
            else:
                self.error = "ChainCheck execution failed."


LIVE_JOB = LiveJob()


def _read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _file_info(path: Path) -> dict:
    if not path.exists():
        return {"exists": False}
    return {
        "exists": True,
        "size": path.stat().st_size,
        "modified_at": path.stat().st_mtime,
    }


def _processed_summary() -> dict:
    summary: dict[str, object] = {}

    parsed = sorted(PROCESSED_DIR.glob("*_parsed.json"))
    if parsed:
        data = _read_json(parsed[0])
        summary["pitch"] = {
            "file": parsed[0].name,
            "source": data.get("source_file"),
            "statistics": data.get("statistics", {}),
        }

    graph = _read_json(PROCESSED_DIR / "fused_knowledge_graph.json")
    if graph:
        edges = graph.get("links", graph.get("edges", []))
        summary["graph"] = {
            "nodes": len(graph.get("nodes", [])),
            "edges": len(edges),
            "metadata": graph.get("metadata", {}),
        }

    risks = _read_json(PROCESSED_DIR / "vc_risk_report.json")
    if risks:
        summary["risks"] = risks.get("metadata", {})

    questions = _read_json(PROCESSED_DIR / "questions.json")
    if questions:
        summary["questions"] = questions.get("metadata", {})

    audit = _read_json(PROCESSED_DIR / "audited_vc_report.json")
    if audit:
        summary["audit"] = {"total_items": len(audit.get("audited_items", []))}

    return summary


def _default_inputs() -> dict:
    pitch_files = sorted((DATA_DIR / "raw" / "pitch_decks").glob("*.pdf"))
    repo_dirs = (
        [p for p in sorted((DATA_DIR / "raw" / "repositories").iterdir()) if p.is_dir()]
        if (DATA_DIR / "raw" / "repositories").exists()
        else []
    )
    return {
        "pitch": str(pitch_files[0]) if pitch_files else "",
        "repo": str(repo_dirs[0]) if repo_dirs else str(PROJECT_ROOT),
        "patents": str(DATA_DIR / "raw" / "patents"),
        "ground_truth": str(PROJECT_ROOT / "eval" / "ground_truth.json"),
    }


def _runtime_info() -> dict:
    checks = {
        "spacy": "import importlib.util; raise SystemExit(0 if importlib.util.find_spec('spacy') else 1)",
        "sentence_transformers": (
            "import importlib.util; "
            "raise SystemExit(0 if importlib.util.find_spec('sentence_transformers') else 1)"
        ),
    }
    packages = {}
    for name, script in checks.items():
        result = subprocess.run(
            [str(PYTHON_EXECUTABLE), "-c", script],
            cwd=PROJECT_ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        packages[name] = result.returncode == 0

    ollama_models = _ollama_models(timeout=0.4)

    return {
        "python": str(PYTHON_EXECUTABLE),
        "packages": packages,
        "ollama_reachable": bool(ollama_models),
        "ollama_models": ollama_models,
    }


def _ollama_models(timeout: float = 1.0) -> list[str]:
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, json.JSONDecodeError):
        return []
    return [item.get("name", "") for item in data.get("models", []) if item.get("name")]


def _build_pipeline_command(payload: dict) -> list[str]:
    command = [str(PYTHON_EXECUTABLE), "pipeline.py"]

    pitch = payload.get("pitch") or ""
    repo = payload.get("repo") or ""
    patents = payload.get("patents") or ""

    if pitch:
        command.extend(["--pitch", pitch])
    if repo:
        command.extend(["--repo", repo])
    if patents:
        command.extend(["--patents", patents])

    for flag in ("start_stage", "end_stage", "max_hops", "max_questions"):
        value = payload.get(flag)
        if value not in (None, ""):
            command.extend(["--" + flag.replace("_", "-"), str(value)])

    for flag in ("fusion_threshold", "resolver_threshold"):
        value = payload.get(flag)
        if value not in (None, ""):
            command.extend(["--" + flag.replace("_", "-"), str(value)])

    provider = payload.get("provider") or DEFAULT_PROVIDER
    command.extend(["--provider", provider])

    model = payload.get("model") or ""
    if provider == "ollama" and not model:
        models = _ollama_models()
        if DEFAULT_OLLAMA_MODEL in models:
            model = DEFAULT_OLLAMA_MODEL
        elif models:
            model = models[0]
        else:
            model = DEFAULT_OLLAMA_MODEL
    if model:
        command.extend(["--model", model])

    ground_truth = payload.get("ground_truth") or ""
    if ground_truth:
        command.extend(["--ground-truth", ground_truth])

    if payload.get("dry_run", False):
        command.append("--dry-run")

    return command


def _validate_live_payload(payload: dict) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    pitch = Path(str(payload.get("pitch") or ""))
    repo = Path(str(payload.get("repo") or ""))
    patents = Path(str(payload.get("patents") or ""))
    if not pitch.is_file():
        errors.append("Pitch deck not found.")
    if not repo.is_dir():
        errors.append("Repository not found.")
    if not patents.is_dir():
        errors.append("Patent directory not found.")
    provider = str(payload.get("provider") or "ollama").lower()
    model = str(payload.get("model") or "").strip()
    if provider == "ollama":
        if not model:
            errors.append("Select an Ollama model before running Live Analysis.")
        elif model not in _ollama_models():
            available = ", ".join(_ollama_models()) or "none detected"
            errors.append(
                f"MODEL NOT AVAILABLE: The selected Ollama model `{model}` is not installed. "
                f"Available models: {available}."
            )
    if errors:
        return None, errors
    return {
        "pitch": str(pitch),
        "repo": str(repo),
        "patents": str(patents),
        "provider": provider,
        "model": model,
        "dry_run": bool(payload.get("dry_run", False)),
    }, errors


def _build_live_command(payload: dict) -> list[str]:
    command = [
        str(PYTHON_EXECUTABLE),
        "pipeline.py",
        "--pitch",
        payload["pitch"],
        "--repo",
        payload["repo"],
        "--patents",
        payload["patents"],
        "--provider",
        payload["provider"],
        "--model",
        payload["model"],
    ]
    if payload.get("dry_run"):
        command.append("--dry-run")
    return command


class Handler(BaseHTTPRequestHandler):
    server_version = "ChainCheckWeb/1.0"

    def log_message(self, fmt: str, *args) -> None:
        return

    def _send_json(self, data: object, status: int = 200) -> None:
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        if not path.resolve().is_relative_to(STATIC_DIR.resolve()):
            self.send_error(403)
            return
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        content_type = "text/html; charset=utf-8"
        if path.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        elif path.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._send_file(STATIC_DIR / "index.html")
            return
        if path == "/developer":
            self._send_file(STATIC_DIR / "developer.html")
            return
        if path == "/evidence":
            self._send_file(STATIC_DIR / "evidence.html")
            return
        if path == "/api/reliability":
            report = PROJECT_ROOT / "research/reliability_v6/run_003/validation_report.json"
            self._send_json(
                _read_json(report)
                if report.is_file()
                else {
                    "rows": [],
                    "counts": {},
                    "status": "Run the v6 validator to prepare evidence",
                }
            )
            return
        if path == "/api/reliability/benchmark":
            self._send_json(
                _read_json(
                    PROJECT_ROOT / "research/reliability_v6/run_003/hard_negative_benchmark.json"
                )
            )
            return
        if path == "/api/reliability/changes":
            self._send_json(
                _read_json(PROJECT_ROOT / "research/reliability_v6/change_tracking/changes.json")
            )
            return
        if path.startswith("/static/"):
            self._send_file(STATIC_DIR / path.removeprefix("/static/"))
            return
        if path == "/api/project":
            self._send_json(
                {
                    "root": str(PROJECT_ROOT),
                    "runtime": _runtime_info(),
                    "defaults": _default_inputs(),
                    "summary": _processed_summary(),
                    "artifacts": {
                        key: {"file": filename, **_file_info(PROCESSED_DIR / filename)}
                        for key, filename in ARTIFACTS.items()
                    },
                }
            )
            return
        if path == "/api/job":
            self._send_json(JOB.snapshot())
            return
        if path == "/api/live/status":
            self._send_json(LIVE_JOB.snapshot())
            return
        if path == "/api/artifact":
            name = parse_qs(parsed.query).get("name", [""])[0]
            filename = ARTIFACTS.get(name)
            if not filename:
                self._send_json({"error": "Unknown artifact"}, status=404)
                return
            self._send_json(_read_json(PROCESSED_DIR / filename))
            return
        if path == "/api/questions":
            questions = _read_json(PROCESSED_DIR / "questions.json")
            templates = _read_json(PROCESSED_DIR / "due_diligence_questions.json")
            risks = _read_json(PROCESSED_DIR / "vc_risk_report.json")
            self._send_json(
                {
                    "questions": questions.get("questions", []),
                    "template_questions": templates.get("questions", []),
                    "risks": risks.get("identified_risks", []),
                }
            )
            return
        if path == "/api/demo":
            try:
                self._send_json(build_demo_payload())
            except ReplayArtifactError as exc:
                self._send_json({"error": str(exc)}, status=503)
            return
        if path == "/api/demo/completeness":
            try:
                self._send_json(completeness())
            except ReplayArtifactError as exc:
                self._send_json({"error": str(exc)}, status=503)
            return
        if path == "/api/demo/artifact":
            key = parse_qs(parsed.query).get("name", [""])[0]
            try:
                self._send_json(raw_artifact(key))
            except ReplayArtifactError as exc:
                self._send_json({"error": str(exc)}, status=404)
            return

        self.send_error(404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0:
                raise ValueError("Invalid content length")
            if parsed.path == "/api/claims/verify" and length > 65536:
                self._send_json({"error": "Claim request exceeds 64 KB"}, status=413)
                return
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            payload = json.loads(raw or "{}")
        except (ValueError, RecursionError):
            self._send_json({"error": "Invalid JSON body"}, status=400)
            return

        if parsed.path == "/api/claims/verify":
            from src.claim_verification import repository_path, verify

            try:
                repo = payload.get("repository", ".")
                root = PROJECT_ROOT.resolve()
                repository = root
                if repo != ".":
                    repository = (root / repository_path(repo)).resolve()
                    if not repository.is_relative_to(root / "data" / "raw"):
                        raise ValueError("Choose the project repository or a checkout in data/raw.")
                if not (repository / ".git").exists():
                    raise ValueError("The selected directory is not a Git checkout.")
                self._send_json(verify(repository, payload["claim"]))
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if parsed.path == "/api/reliability/validate":
            from src.reliability_v6 import gate

            try:
                sources = {
                    key: {"raw": value["text"].encode("utf-8")}
                    for key, value in payload["sources"].items()
                }
                result = gate(payload["packet"], payload["question"], sources)
                self._send_json(result)
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                self._send_json(
                    {"error": "Invalid evidence validation input", "detail": str(exc)}, status=400
                )
            return

        if parsed.path == "/api/run":
            command = _build_pipeline_command(payload)
            if not JOB.start(command):
                self._send_json({"error": "Pipeline is already running"}, status=409)
                return
            self._send_json({"started": True, "command": command})
            return
        if parsed.path == "/api/live/validate":
            normalized, errors = _validate_live_payload(payload)
            self._send_json({"valid": not errors, "errors": errors, "inputs": normalized or {}})
            return
        if parsed.path == "/api/live/run":
            normalized, errors = _validate_live_payload(payload)
            if errors:
                self._send_json({"started": False, "errors": errors}, status=400)
                return
            assert normalized is not None
            command = _build_live_command(normalized)
            if not LIVE_JOB.start_live(command):
                self._send_json({"error": "Live analysis is already running."}, status=409)
                return
            self._send_json(
                {
                    "started": True,
                    "run_id": LIVE_JOB.run_id,
                    "provider": normalized["provider"],
                    "model": normalized["model"],
                }
            )
            return

        self.send_error(404)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"ChainCheck frontend running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    main()
