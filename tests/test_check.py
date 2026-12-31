# SPDX-License-Identifier: Apache-2.0

"""Exercise the diagnostic CLI without communicating with a real AWX."""

import json
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import anyio
import httpx2
import pytest
import requests
import responses
from mcp.types import (
    CallToolResult,
    ListToolsResult,
    TextContent,
    Tool,
    ToolAnnotations,
)

from awx_mcp import main, proxy
from awx_mcp.settings import ENV_VARS
from tests.subprocess_helpers import coverage_env

AWX = "https://awx.example.com"
CENTRAL = "https://central.example.com/mcp"
TOKEN = "test-private-token"
PASSWORD = "test-private-password"


def cli(monkeypatch, *args, **env):
    for name in ENV_VARS:
        monkeypatch.delenv(name.name, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(sys, "argv", ["awx-mcp", "--check", *args])
    return main()


@pytest.mark.parametrize(
    ("identity", "expected"),
    [
        (
            {"results": [{"username": "operator", "is_superuser": True}]},
            '"operator" (role: system administrator)',
        ),
        (
            {"username": "operator", "is_system_auditor": True},
            '"operator" (role: system auditor)',
        ),
        (
            [{"username": TOKEN, "is_superuser": False, "is_system_auditor": False}],
            '"[redacted]" (role: user)',
        ),
        ({"username": "operator"}, '"operator" (role: unavailable)'),
    ],
)
@responses.activate
def test_local_check_validates_ping_and_account(
    monkeypatch, capsys, identity, expected
):
    responses.get(f"{AWX}/api/v2/ping/", json={"version": "24.6.1"})
    responses.get(f"{AWX}/api/v2/me/", json=identity)
    assert cli(monkeypatch, ANSIBLE_BASE_URL=AWX, ANSIBLE_TOKEN=TOKEN) == 0
    out, err = capsys.readouterr()
    assert "AWX ping and authentication verified" in out
    assert expected in out
    assert TOKEN not in out
    assert not err
    for call in responses.calls:
        assert call.request.headers["Authorization"] == f"Bearer {TOKEN}"
        assert call.request.req_kwargs["timeout"][1] == 5


@responses.activate
def test_password_check_uses_session_without_minting_token(monkeypatch, capsys):
    responses.get(
        f"{AWX}/api/login/",
        headers={"Set-Cookie": "csrftoken=sample; Path=/"},
        body="login",
    )
    responses.post(
        f"{AWX}/api/login/",
        status=302,
        headers={"Set-Cookie": "sessionid=sample; Secure; Path=/"},
    )
    responses.get(f"{AWX}/api/v2/ping/", json={"version": "24.6.1"})
    responses.get(
        f"{AWX}/api/v2/me/",
        json={"username": "operator", "email": "private@example.com"},
    )
    assert (
        cli(
            monkeypatch,
            ANSIBLE_BASE_URL=AWX,
            ANSIBLE_USERNAME="operator",
            ANSIBLE_PASSWORD=PASSWORD,
        )
        == 0
    )
    out, err = capsys.readouterr()
    assert not err
    assert "operator" in out
    assert "private@example.com" not in out
    assert PASSWORD not in out
    assert len(responses.calls) == 4
    assert set(responses.calls[-1].request.headers["Cookie"].split("; ")) == {
        "csrftoken=sample",
        "sessionid=sample",
    }


@responses.activate
def test_local_rejected_token_keeps_response_body_private(monkeypatch, capsys, caplog):
    responses.get(f"{AWX}/api/v2/ping/", json={"version": "24.6.1"})
    responses.get(f"{AWX}/api/v2/me/", status=401, body=f"invalid token: {TOKEN}")
    assert cli(monkeypatch, ANSIBLE_BASE_URL=AWX, ANSIBLE_TOKEN=TOKEN) == 1
    out, err = capsys.readouterr()
    assert not out
    assert "AWX account lookup failed (HTTP 401)" in err
    assert TOKEN not in err
    assert TOKEN not in caplog.text


@responses.activate
def test_local_rejected_login_keeps_response_body_private(monkeypatch, capsys):
    responses.get(f"{AWX}/api/login/", headers={"Set-Cookie": "csrftoken=sample"})
    responses.post(f"{AWX}/api/login/", status=403, body=f"bad password: {PASSWORD}")
    assert (
        cli(
            monkeypatch,
            ANSIBLE_BASE_URL=AWX,
            ANSIBLE_USERNAME="operator",
            ANSIBLE_PASSWORD=PASSWORD,
        )
        == 1
    )
    assert "AWX login failed (HTTP 403)" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("ping", "me", "message"),
    [
        ({"wrong": "result"}, None, "ping returned an unexpected response"),
        ({"version": "24.6.1"}, {"results": []}, "exactly one"),
        ({"version": "24.6.1"}, {"id": 1}, "authenticated username"),
        ({"version": "24.6.1"}, {"username": ""}, "authenticated username"),
    ],
)
@responses.activate
def test_local_check_rejects_unexpected_payloads(
    monkeypatch, capsys, ping, me, message
):
    responses.get(f"{AWX}/api/v2/ping/", json=ping)
    if me is not None:
        responses.get(f"{AWX}/api/v2/me/", json=me)
    assert cli(monkeypatch, ANSIBLE_BASE_URL=AWX, ANSIBLE_TOKEN=TOKEN) == 1
    assert message in capsys.readouterr().err


@responses.activate
def test_network_details_are_not_printed(monkeypatch, capsys):
    responses.get(f"{AWX}/api/login/", body=requests.ConnectTimeout("private details"))
    assert (
        cli(
            monkeypatch,
            ANSIBLE_BASE_URL=AWX,
            ANSIBLE_USERNAME="operator",
            ANSIBLE_PASSWORD=PASSWORD,
        )
        == 1
    )
    error = capsys.readouterr().err
    assert "Check the URL and TLS settings" in error
    assert "private details" not in error


def readable_tool(name="list_jobs", read_only=True):
    return Tool(
        name=name,
        input_schema={"type": "object"},
        annotations=ToolAnnotations(read_only_hint=read_only),
    )


def stub_remote(monkeypatch, *, tools_enabled=True):
    upstream = AsyncMock()
    upstream.initialize.return_value = SimpleNamespace(
        capabilities=SimpleNamespace(tools=object() if tools_enabled else None)
    )
    upstream.list_tools.return_value = ListToolsResult(tools=[readable_tool()])
    upstream.call_tool.return_value = CallToolResult(
        content=[TextContent(type="text", text='{"count": 0, "results": []}')]
    )

    @asynccontextmanager
    async def session(url, token, verify, *, read_only, timeout):
        assert url.startswith(CENTRAL)
        assert token == TOKEN
        assert verify is True
        assert read_only
        assert timeout.read == 5
        yield upstream

    monkeypatch.setattr(proxy, "_upstream_session", session)
    return upstream


def test_remote_check_authenticates_via_read_only_probe(monkeypatch, capsys):
    upstream = stub_remote(monkeypatch)
    upstream.list_tools.side_effect = [
        ListToolsResult(tools=[readable_tool(read_only=False)], next_cursor="next"),
        ListToolsResult(tools=[readable_tool()]),
    ]
    endpoint = f"{CENTRAL}?secret=keep-private"
    assert cli(monkeypatch, "--remote", endpoint, ANSIBLE_TOKEN=TOKEN) == 0
    out, err = capsys.readouterr()
    assert "MCP session and AWX read access verified using list_jobs" in out
    assert not err
    assert "keep-private" not in out
    upstream.list_tools.assert_awaited()
    assert upstream.list_tools.call_args.kwargs["params"].cursor == "next"
    upstream.call_tool.assert_awaited_once_with("list_jobs", {"limit": 1})


def test_remote_check_uses_mcp_protocol_over_authenticated_http(monkeypatch, capsys):
    calls = []

    def handle(request):
        assert str(request.url) == CENTRAL
        assert request.headers["Authorization"] == f"Bearer {TOKEN}"
        assert request.headers["X-AWX-Read-Only"] == "true"
        if request.method == "GET":
            return httpx2.Response(405)
        body = json.loads(request.content)
        method = body["method"]
        calls.append(method)
        if method == "notifications/initialized":
            return httpx2.Response(202)
        if method == "initialize":
            result = {
                "protocolVersion": body["params"]["protocolVersion"],
                "serverInfo": {"name": "fake-awx-mcp", "version": "1.0"},
                "capabilities": {"tools": {}},
            }
        elif method == "tools/list":
            result = {
                "tools": [readable_tool().model_dump(by_alias=True, exclude_none=True)]
            }
        else:
            assert method == "tools/call"
            assert body["params"]["name"] == "list_jobs"
            assert body["params"]["arguments"] == {"limit": 1}
            result = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps({"count": 1, "results": [{"id": 4567}]}),
                    }
                ]
            }
        return httpx2.Response(
            200, json={"jsonrpc": "2.0", "id": body["id"], "result": result}
        )

    async_client = httpx2.AsyncClient
    monkeypatch.setattr(
        proxy.httpx2,
        "AsyncClient",
        lambda **kwargs: async_client(transport=httpx2.MockTransport(handle), **kwargs),
    )
    assert cli(monkeypatch, "--remote", CENTRAL, ANSIBLE_TOKEN=TOKEN) == 0
    out, err = capsys.readouterr()
    assert "MCP session and AWX read access verified using list_jobs" in out
    assert "4567" not in out
    assert not err
    assert calls == [
        "initialize",
        "notifications/initialized",
        "tools/list",
        "tools/call",
    ]


@pytest.mark.parametrize("tools_enabled", [True, False])
def test_remote_check_distinguishes_unverified_awx(monkeypatch, capsys, tools_enabled):
    upstream = stub_remote(monkeypatch, tools_enabled=tools_enabled)
    assert (
        cli(
            monkeypatch,
            "--tools",
            "get_job",
            AWX_MCP_REMOTE_URL=CENTRAL,
            ANSIBLE_TOKEN=TOKEN,
        )
        == 0
    )
    out, _ = capsys.readouterr()
    assert "AWX authentication unverified" in out
    upstream.call_tool.assert_not_awaited()


@pytest.mark.parametrize(
    ("value", "is_error", "message"),
    [
        (TOKEN, True, "did not return a successful result"),
        (TOKEN, False, "returned invalid JSON"),
        ('{"count": 1, "results": [], "partial": true}', False, "complete AWX list"),
    ],
)
def test_remote_probe_failure_has_sanitized_output(
    monkeypatch, capsys, value, is_error, message
):
    upstream = stub_remote(monkeypatch)
    upstream.call_tool.return_value = CallToolResult(
        is_error=is_error, content=[TextContent(type="text", text=value)]
    )
    assert cli(monkeypatch, "--remote", CENTRAL, ANSIBLE_TOKEN=TOKEN) == 1
    error = capsys.readouterr().err
    assert message in error
    assert TOKEN not in error


def test_remote_check_rejects_cyclic_tool_pagination(monkeypatch, capsys):
    upstream = stub_remote(monkeypatch)
    upstream.list_tools.return_value = ListToolsResult(tools=[], next_cursor="again")
    assert cli(monkeypatch, "--remote", CENTRAL, ANSIBLE_TOKEN=TOKEN) == 1
    assert "repeated a pagination cursor" in capsys.readouterr().err


def test_remote_check_enforces_deadline(monkeypatch, capsys):
    from awx_mcp import check

    monkeypatch.setattr(check, "_REMOTE_DEADLINE", 0.01)
    upstream = stub_remote(monkeypatch)
    upstream.initialize.side_effect = anyio.sleep_forever
    assert cli(monkeypatch, "--remote", CENTRAL, ANSIBLE_TOKEN=TOKEN) == 1
    assert "MCP initialization timed out" in capsys.readouterr().err


def test_remote_exception_does_not_leak_secrets(monkeypatch, capsys):
    upstream = stub_remote(monkeypatch)
    upstream.initialize.side_effect = RuntimeError(TOKEN)
    assert cli(monkeypatch, "--remote", CENTRAL, ANSIBLE_TOKEN=TOKEN) == 1
    error = capsys.readouterr().err
    assert "MCP initialization failed" in error
    assert TOKEN not in error


def test_check_rejects_an_unavailable_ca_bundle(monkeypatch, capsys, tmp_path):
    assert (
        cli(
            monkeypatch,
            ANSIBLE_BASE_URL=AWX,
            ANSIBLE_TOKEN=TOKEN,
            ANSIBLE_CA_BUNDLE=str(tmp_path / "missing-ca"),
        )
        == 1
    )
    error = capsys.readouterr().err
    assert "ANSIBLE_CA_BUNDLE" in error
    assert "missing-ca" not in error


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--serve"], "--check cannot be combined"),
        (["--remote", CENTRAL], "ANSIBLE_TOKEN is required"),
        ([], "ANSIBLE_BASE_URL"),
    ],
)
def test_check_cli_usage_errors(monkeypatch, capsys, args, message):
    with pytest.raises(SystemExit) as result:
        cli(monkeypatch, *args)
    assert result.value.code == 2
    assert message in capsys.readouterr().err


def test_module_entry_point_propagates_check_failure(tmp_path):
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "awx_mcp", "--check"],
        cwd=root,
        env=coverage_env(
            {
                "ANSIBLE_BASE_URL": AWX,
                "ANSIBLE_TOKEN": TOKEN,
                "ANSIBLE_CA_BUNDLE": str(tmp_path / "missing-ca"),
            }
        ),
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 1
    assert "ANSIBLE_CA_BUNDLE" in result.stderr
