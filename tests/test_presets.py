# SPDX-License-Identifier: Apache-2.0

import sys

import anyio
import pytest
import responses
from mcp.server.mcpserver import MCPServer
from mcp.shared.exceptions import MCPError

import awx_mcp
from awx_mcp import server
from awx_mcp.presets import allows_tool
from awx_mcp.settings import Settings, get_settings
from tests.conftest import set_test_settings
from tests.test_resources_prompts import configured_server, mcp_session


@pytest.mark.parametrize(
    "preset,access,opt_in,count,writes",
    [
        ("normal", None, False, 30, 0),
        ("normal", "write", True, 36, 6),
        ("auditor", None, True, 69, 0),
        ("administrator", None, False, 69, 0),
        ("administrator", "write", False, 141, 72),
        ("administrator", "write", True, 145, 76),
    ],
)
def test_awx_role_preset_catalog(preset, access, opt_in, count, writes):
    target = MCPServer("preset-test")
    settings = Settings(
        preset=preset, access=access, enable_credential_management=opt_in
    )
    names = server.register_tools(target, settings)
    tools = anyio.run(target.list_tools)
    assert len(names) == len(tools) == count
    assert sum(tool.annotations.read_only_hint is False for tool in tools) == writes
    assert not allows_tool(preset, "not_reviewed_yet")
    assert ("list_system_jobs" in names) == (preset != "normal")
    assert ("launch_system_job" in names) == (
        preset == "administrator" and access == "write"
    )
    assert ("create_user" in names) == (preset == "administrator" and opt_in)


def test_preset_composes_with_toolsets_and_read_only():
    target = MCPServer("preset-test")
    names = server.register_tools(
        target,
        Settings(
            preset="normal", access="write", toolsets=("jobs", "users"), read_only=True
        ),
    )
    assert set(names) == {
        "get_job",
        "get_job_events",
        "get_job_host_summaries",
        "get_job_stdout",
        "list_jobs",
    }


@pytest.mark.parametrize(
    "options, message",
    [
        ({"AWX_MCP_PRESET": "root"}, "AWX_MCP_PRESET"),
        ({"AWX_MCP_ACCESS": "custom"}, "AWX_MCP_ACCESS"),
        (
            {"AWX_MCP_PRESET": "auditor", "AWX_MCP_ACCESS": "write"},
            "read access only",
        ),
    ],
)
def test_invalid_preset_settings(options, message):
    with pytest.raises(ValueError, match=message):
        Settings.from_env(options)


def test_access_alone_selects_the_user_preset():
    settings = Settings.from_env({"AWX_MCP_ACCESS": "read"})
    assert settings.preset == "normal"
    assert settings.read_only


def test_custom_catalog_can_select_individual_normal_tools():
    target = MCPServer("custom-test")
    settings = Settings.from_env({"AWX_MCP_TOOLS": "get_job, launch_job, get_job"})
    assert settings.preset == "custom"
    assert set(server.register_tools(target, settings)) == {"get_job"}
    settings = Settings(
        preset="custom", tools=("get_job", "launch_job"), access="write"
    )
    assert set(server.register_tools(target, settings)) == {"get_job", "launch_job"}


@pytest.mark.parametrize(
    "options,message",
    [
        ({"AWX_MCP_PRESET": "custom"}, "requires --tools"),
        ({"AWX_MCP_TOOLS": "get_job,"}, "non-empty"),
        ({"AWX_MCP_TOOLS": "launch_system_job"}, "outside the normal preset"),
        (
            {"AWX_MCP_PRESET": "normal", "AWX_MCP_TOOLS": "get_job"},
            "only available with the custom preset",
        ),
    ],
)
def test_custom_catalog_rejects_invalid_selections(options, message):
    with pytest.raises(ValueError, match=message):
        Settings.from_env(options)


def test_cli_custom_catalog_uses_explicit_tool_names(monkeypatch):
    monkeypatch.setenv("ANSIBLE_BASE_URL", "https://test.example.com")
    monkeypatch.setenv("ANSIBLE_TOKEN", "dummy")
    monkeypatch.setenv("AWX_MCP_TOOLS", "unreviewed")
    monkeypatch.setattr(
        sys, "argv", ["awx-mcp", "--preset", "custom", "--tools", "get_job"]
    )
    monkeypatch.setattr(server.mcp, "run", lambda **kwargs: None)
    awx_mcp.main()
    assert get_settings().tools == ("get_job",)
    assert [tool.name for tool in anyio.run(server.mcp.list_tools)] == ["get_job"]


def test_proxy_rejects_server_side_preset_settings():
    with pytest.raises(ValueError, match="central --serve"):
        Settings(
            preset="normal", remote_url="https://central.test/mcp", token="dummy"
        ).validate_startup()


def test_cli_preset_and_access_override_environment(monkeypatch):
    monkeypatch.setenv("ANSIBLE_BASE_URL", "https://test.example.com")
    monkeypatch.setenv("ANSIBLE_TOKEN", "dummy")
    monkeypatch.setenv("AWX_MCP_PRESET", "auditor")
    monkeypatch.setenv("AWX_MCP_ACCESS", "read")
    monkeypatch.setattr(
        sys, "argv", ["awx-mcp", "--preset", "normal", "--access", "write"]
    )
    monkeypatch.setattr(server.mcp, "run", lambda **kwargs: None)
    awx_mcp.main()
    assert (get_settings().preset, get_settings().access) == ("normal", "write")
    assert not get_settings().read_only


def test_user_preset_has_only_capabilities_with_available_tools():
    target = configured_server(preset="normal")

    async def check():
        async with mcp_session(target) as (session, _):
            prompts = (await session.list_prompts()).prompts
            assert {prompt.name for prompt in prompts} == {"failed_job_triage"}
            templates = (await session.list_resource_templates()).resource_templates
            assert {t.uri_template for t in templates} == {
                "awx://jobs/{id}",
                "awx://jobs/{id}/stdout",
                "awx://inventories/{id}",
                "awx://projects/{id}",
            }
            blocked = await session.call_tool("launch_job", {"template_id": 1})
            assert blocked.is_error is True
            with pytest.raises(MCPError):
                await session.read_resource("awx://inventory-sources/1")

    anyio.run(check)


@pytest.mark.parametrize(
    "preset,body,status,allowed",
    [
        ("auditor", {"results": [{"is_system_auditor": True}]}, 200, True),
        ("auditor", {"results": [{"is_superuser": True}]}, 200, True),
        ("auditor", {"results": [{}]}, 200, False),
        ("administrator", {"results": [{"is_system_auditor": True}]}, 200, False),
        ("administrator", {"results": [{"is_superuser": "true"}]}, 200, False),
        ("administrator", {"results": []}, 200, False),
        ("administrator", {"is_superuser": True}, 200, True),
        ("administrator", {"detail": "Forbidden"}, 403, False),
    ],
)
@responses.activate
def test_mcp_requires_the_awx_role_for_privileged_presets(
    monkeypatch, preset, body, status, allowed
):
    set_test_settings(monkeypatch, preset=preset)
    target = configured_server()
    responses.get("https://test.example.com/api/v2/me/", json=body, status=status)

    async def check():
        async with mcp_session(target) as (session, _):
            if allowed:
                assert len((await session.list_tools()).tools) == 69
            else:
                with pytest.raises(MCPError, match="AWX account"):
                    await session.list_tools()
                with pytest.raises(MCPError, match="AWX account"):
                    await session.call_tool("get_job", {"job_id": 1})

    anyio.run(check)
    assert all(call.request.path_url == "/api/v2/me/" for call in responses.calls)
