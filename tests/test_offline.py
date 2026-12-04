"""Offline tests: no network, no API key."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest
import requests

import logicmem
from logicmem import A2AClient, AuditChain, LogicMem
from logicmem.cli import Bridge
from logicmem.exceptions import (
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)

ROOT = Path(__file__).resolve().parents[1]


def fake_response(status: int, body) -> requests.Response:
    r = requests.Response()
    r.status_code = status
    r._content = json.dumps(body).encode()
    r.headers["Content-Type"] = "application/json"
    return r


def client_with(responses):
    c = LogicMem(api_key="lm_test")
    calls = []

    def request(method, url, params=None, json=None, timeout=None):
        calls.append({"method": method, "url": url, "params": params, "json": json})
        return responses.pop(0)

    c._session.request = request
    return c, calls


def test_version_matches_pyproject():
    text = (ROOT / "pyproject.toml").read_text()
    assert f'version = "{logicmem.__version__}"' in text


def test_api_key_required():
    with pytest.raises(ValidationError):
        LogicMem(api_key="")


def test_log_omits_client_id_by_default():
    c, calls = client_with([fake_response(200, {"entry_id": "e1"})])
    assert c.log(text="hello", agent_id="planner")["entry_id"] == "e1"
    sent = calls[0]["json"]
    assert "client_id" not in sent
    assert sent["agent_id"] == "planner"
    assert calls[0]["url"] == "https://api.logicmem.io/memory/log"


def test_log_sends_client_id_only_when_given():
    c, calls = client_with([fake_response(200, {"entry_id": "e1"})])
    c.log(text="hello", client_id="ws_1")
    assert calls[0]["json"]["client_id"] == "ws_1"


def test_recall_reads_results_and_omits_client_id():
    c, calls = client_with([fake_response(200, {"results": [{"text": "a"}], "total": 1})])
    assert c.recall(query="a") == [{"text": "a"}]
    assert "client_id" not in calls[0]["json"]


@pytest.mark.parametrize(
    "status,body,exc",
    [
        (401, {"detail": "Missing or invalid Authorization header"}, AuthenticationError),
        (403, {"detail": "Client scope mismatch"}, PermissionDeniedError),
        (403, {"detail": {"code": "surface_denied", "error": "not available"}}, PermissionDeniedError),
        (422, {"detail": [{"msg": "Field required"}]}, ValidationError),
        (429, {"detail": "slow down"}, RateLimitError),
        (503, {"detail": "down"}, ServerError),
    ],
)
def test_error_mapping(status, body, exc):
    c, _ = client_with([fake_response(status, body)])
    with pytest.raises(exc) as info:
        c.log(text="x")
    assert info.value.status_code == status


def test_permission_denied_message_has_reason():
    body = {"detail": {"code": "surface_denied", "error": "not part of the surface"}}
    c, _ = client_with([fake_response(403, body)])
    with pytest.raises(PermissionDeniedError, match="not part of the surface"):
        c.recall(query="x")


def test_a2a_share_payload():
    a = A2AClient(api_key="lm_test", agent_id="researcher")
    calls = []

    def request(method, url, params=None, json=None, timeout=None):
        calls.append(json)
        return fake_response(200, {"entry_id": "s1", "shared_with": [], "webhooks_notified": 0, "is_private": False})

    a._client._session.request = request
    a.share(text="Q3 due Friday", category="task")
    assert calls[0]["agent_id"] == "researcher"
    assert calls[0]["text"] == "Q3 due Friday"
    assert "client_id" not in calls[0]


def test_a2a_sync_reads_new_memories_and_drops_own():
    a = A2AClient(api_key="lm_test", agent_id="executor")
    body = {
        "new_memories": [
            {"agent_id": "researcher", "text": "from researcher"},
            {"agent_id": "executor", "text": "mine"},
        ],
        "org_agents": [],
        "sync_timestamp": "2026-12-04T15:30:00Z",
        "total_new": 2,
    }
    seen = []

    def request(method, url, params=None, json=None, timeout=None):
        seen.append(params)
        return fake_response(200, body)

    a._client._session.request = request
    notes = a.sync(since="2026-12-01T00:00:00Z")
    assert [n["text"] for n in notes] == ["from researcher"]
    assert seen[0] == {"agent_id": "executor", "since": "2026-12-01T00:00:00Z"}


def test_a2a_requires_agent_id():
    with pytest.raises(ValidationError):
        A2AClient(api_key="lm_test", agent_id="")


def test_audit_paths():
    c, calls = client_with([
        fake_response(200, {"chain_valid": True}),
        fake_response(200, {"type": "receipt"}),
        fake_response(200, {"entries": []}),
    ])
    audit = AuditChain(c)
    assert audit.verify()["chain_valid"] is True
    audit.receipt()
    audit.export(offset=10, limit=50)
    assert [x["url"].split(".io")[1] for x in calls] == [
        "/memory/audit/verify",
        "/memory/audit/receipt",
        "/memory/audit/tenant/export",
    ]
    assert calls[2]["params"] == {"offset": 10, "limit": 50}


def test_bridge_parses_json_and_sse():
    assert Bridge._parse('{"jsonrpc":"2.0","id":1,"result":{}}', "application/json") == [
        {"jsonrpc": "2.0", "id": 1, "result": {}}
    ]
    sse = 'event: message\ndata: {"jsonrpc":"2.0","id":2,"result":{"tools":[]}}\n\n'
    assert Bridge._parse(sse, "text/event-stream") == [{"jsonrpc": "2.0", "id": 2, "result": {"tools": []}}]
    assert Bridge._parse("", "application/json") == []


def test_bridge_forwards_with_key_and_session():
    b = Bridge("https://mcp.example/mcp", "lm_test")
    seen = []

    class Resp(io.BytesIO):
        def __init__(self, body, headers):
            super().__init__(body.encode())
            self.headers = headers

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def urlopen(req, timeout=None):
        seen.append(dict(req.header_items()))
        headers = {"Content-Type": "application/json", "Mcp-Session-Id": "s-1"}
        return Resp('{"jsonrpc":"2.0","id":1,"result":{}}', headers)

    with mock.patch("urllib.request.urlopen", urlopen):
        b.forward({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        b.forward({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert seen[0]["Authorization"] == "Bearer lm_test"
    assert "Mcp-session-id" not in seen[0]
    assert seen[1]["Mcp-session-id"] == "s-1"


def test_cli_version():
    out = subprocess.run([sys.executable, "-m", "logicmem.cli", "--version"], capture_output=True, text=True)
    assert out.returncode == 0
    assert logicmem.__version__ in out.stdout


VERIFY = ROOT / "verify" / "logicmem_verify.py"
FIX = ROOT / "verify" / "fixtures"


@pytest.mark.parametrize(
    "args,code,expect",
    [
        (["export.json"], 0, "VALID"),
        (["export.json", "--receipt", "receipt.json", "--exact"], 0, "VALID"),
        (["tampered_details.json"], 1, "bad_hash"),
        (["truncated.json"], 1, "incomplete_export"),
        (["rewritten_head.json", "--receipt", "receipt.json"], 1, "export_shorter_than_receipt"),
        (["export.json", "--receipt", "receipt_edited.json"], 1, "receipt1_edited"),
        (["duplicate_key.json"], 1, "duplicate_json_key"),
    ],
)
def test_offline_verifier_fixtures(args, code, expect):
    full = [str(FIX / a) if a.endswith(".json") else a for a in args]
    out = subprocess.run([sys.executable, str(VERIFY), *full], capture_output=True, text=True)
    assert out.returncode == code, out.stdout + out.stderr
    assert expect in out.stdout
