import io
from types import SimpleNamespace
import json
from web.server import Handler


def test_validation_api_returns_evidence_request_without_model_or_writes():
    captured = []
    raw = json.dumps(
        {
            "packet": {"evidence": []},
            "question": "What evidence supports this claim?",
            "sources": {},
        }
    ).encode()
    request = SimpleNamespace(
        path="/api/reliability/validate",
        headers={"Content-Length": str(len(raw))},
        rfile=io.BytesIO(raw),
        _send_json=lambda data, status=200: captured.append((status, data)),
    )
    Handler.do_POST(request)
    assert captured[0][0] == 200
    assert captured[0][1]["status"] == "EVIDENCE_REQUEST"


def test_validation_api_rejects_invalid_input():
    captured = []
    request = SimpleNamespace(
        path="/api/reliability/validate",
        headers={"Content-Length": "2"},
        rfile=io.BytesIO(b"{}"),
        _send_json=lambda data, status=200: captured.append((status, data)),
    )
    Handler.do_POST(request)
    assert captured[0][0] == 400
