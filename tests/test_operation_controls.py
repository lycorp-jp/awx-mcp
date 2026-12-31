# SPDX-License-Identifier: Apache-2.0

"""Mock AWX contracts for project polling and the Job Template allowlist."""

import json
from dataclasses import replace
from unittest.mock import Mock

import anyio
import pytest
import responses
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from responses import matchers

from awx_mcp import client, server
from awx_mcp.exceptions import AnsibleAuthError
from awx_mcp.settings import Settings
from awx_mcp.tools import job_templates, jobs, projects, workflow_templates
from tests.conftest import set_test_settings

BASE = "https://test.example.com/api/v2"
ALLOWLIST_ENV = "AWX_MCP_ALLOWED_JOB_TEMPLATE_IDS"
UPDATE_URL = f"{BASE}/project_updates/2/"


def test_allowlist_parses_unique_positive_ids():
    settings = Settings.from_env({ALLOWLIST_ENV: " 12,48,12 "})
    assert settings.allowed_job_template_ids == (12, 48)
    assert Settings.from_env({}).allowed_job_template_ids is None


@pytest.mark.parametrize("value", ["", "0", "-1", "12,", "7.5", "12_48", "１２"])
def test_malformed_allowlist_rejected_at_startup(value):
    with pytest.raises(ValueError, match=ALLOWLIST_ENV):
        Settings.from_env({ALLOWLIST_ENV: value})


@pytest.mark.parametrize("ids", [(), (True,), (-1,)])
def test_invalid_typed_allowlist_rejected(ids):
    with pytest.raises(ValueError, match=ALLOWLIST_ENV):
        Settings(allowed_job_template_ids=ids)


def test_allowlist_is_configured_on_the_server():
    settings = Settings.from_env(
        {
            ALLOWLIST_ENV: "12",
            "ANSIBLE_TOKEN": "mock",
            "AWX_MCP_REMOTE_URL": "https://mcp.example.com/mcp",
        }
    )
    with pytest.raises(ValueError, match=f"{ALLOWLIST_ENV} on the central"):
        settings.validate_startup()


@responses.activate
def test_allowed_launch_preserves_payload(monkeypatch):
    set_test_settings(monkeypatch, allowed_job_template_ids=(12,))
    responses.post(
        f"{BASE}/job_templates/12/launch/",
        status=201,
        json={"id": 3},
        match=[matchers.json_params_matcher({"extra_vars": '{"enabled":true}'})],
    )
    assert json.loads(job_templates.launch_job(12, extra_vars='{"enabled":true}')) == {
        "id": 3
    }
    assert len(responses.calls) == 1


@responses.activate
def test_denied_launch_returns_an_mcp_error_without_awx_call(monkeypatch):
    set_test_settings(monkeypatch, allowed_job_template_ids=(12,))
    with pytest.raises(ToolError, match=ALLOWLIST_ENV):
        anyio.run(server.mcp.call_tool, "launch_job", {"template_id": 48})
    assert len(responses.calls) == 0


@responses.activate
def test_relaunch_uses_callers_token_for_template_lookup_and_post(monkeypatch):
    set_test_settings(
        monkeypatch, allowed_job_template_ids=(12,), auth_mode="passthrough"
    )
    headers = {"authorization": "Bearer mock-caller-token"}
    monkeypatch.setattr(client, "get_request_header", headers.get)
    match = [matchers.header_matcher({"Authorization": "Bearer mock-caller-token"})]
    responses.get(f"{BASE}/jobs/2/", match=match, json={"id": 2, "job_template": 12})
    responses.post(f"{BASE}/jobs/2/relaunch/", match=match, status=201, json={"id": 3})

    assert json.loads(jobs.relaunch_job(2)) == {"id": 3}
    assert [call.request.method for call in responses.calls] == ["GET", "POST"]


@pytest.mark.parametrize(
    "job",
    [
        {"job_template": 48},
        {"job_template": "12"},
        {"job_template": 12.0},
        {"job_template": True},
        {"job_template": None},
        {},
        [],
    ],
)
@responses.activate
def test_disallowed_or_unverifiable_relaunch_sends_no_post(monkeypatch, job):
    set_test_settings(monkeypatch, allowed_job_template_ids=(12,))
    responses.get(f"{BASE}/jobs/2/", json=job)
    with pytest.raises(PermissionError, match=ALLOWLIST_ENV):
        jobs.relaunch_job(2)
    assert [call.request.method for call in responses.calls] == ["GET"]


@pytest.mark.parametrize("deny_lookup", [True, False])
@responses.activate
def test_relaunch_still_enforces_awx_permissions(monkeypatch, deny_lookup):
    set_test_settings(monkeypatch, allowed_job_template_ids=(12,))
    if deny_lookup:
        responses.get(
            f"{BASE}/jobs/2/", status=403, json={"detail": "AWX denied lookup"}
        )
    else:
        responses.get(f"{BASE}/jobs/2/", json={"job_template": 12})
        responses.post(
            f"{BASE}/jobs/2/relaunch/",
            status=403,
            json={"detail": "AWX denied relaunch"},
        )

    with pytest.raises(AnsibleAuthError, match="AWX denied"):
        jobs.relaunch_job(2)
    assert len(responses.calls) == (1 if deny_lookup else 2)


@responses.activate
def test_regular_job_template_allowlist_leaves_workflow_policy_separate(monkeypatch):
    set_test_settings(monkeypatch, allowed_job_template_ids=(12,))
    responses.post(
        f"{BASE}/workflow_job_templates/48/launch/", status=201, json={"id": 3}
    )
    assert json.loads(workflow_templates.launch_workflow(48)) == {"id": 3}


@responses.activate
def test_read_only_session_still_blocks_allowed_job_launch_and_relaunch(monkeypatch):
    settings = set_test_settings(
        monkeypatch, allowed_job_template_ids=(12,), auth_mode="passthrough"
    )
    monkeypatch.setattr(server, "get_request_header", {"x-awx-read-only": "true"}.get)
    target = MCPServer("isolated")
    server.register_tools(target, settings)
    with pytest.raises(ToolError, match="read-only"):
        anyio.run(target.call_tool, "launch_job", {"template_id": 12})
    with pytest.raises(ToolError, match="read-only"):
        anyio.run(target.call_tool, "relaunch_job", {"job_id": 2})
    assert len(responses.calls) == 0

    read_only_names = server.register_tools(target, replace(settings, read_only=True))
    assert "get_project_update" in read_only_names
    assert "launch_job" not in read_only_names
    assert "relaunch_job" not in read_only_names


@responses.activate
def test_project_update_defaults_to_one_get(monkeypatch):
    response = {"id": 2, "status": "running", "scm_revision": "123abc"}
    responses.get(UPDATE_URL, json=response)
    clock = Mock()
    monkeypatch.setattr(projects, "monotonic", clock)
    assert json.loads(projects.get_project_update(2)) == response
    assert len(responses.calls) == 1
    clock.assert_not_called()


@pytest.mark.parametrize("status", ["successful", "failed", "error", "canceled"])
@responses.activate
def test_project_update_polls_until_awx_reaches_a_terminal_state(monkeypatch, status):
    responses.get(UPDATE_URL, json={"id": 2, "status": "pending"})
    responses.get(UPDATE_URL, json={"id": 2, "status": "running"})
    terminal = {"id": 2, "status": status, "scm_revision": "123abc"}
    responses.get(UPDATE_URL, json=terminal)
    monkeypatch.setattr(projects, "monotonic", Mock(side_effect=[0, 0, 1, 1, 2]))
    pause = Mock()
    monkeypatch.setattr(projects, "sleep", pause)
    result = anyio.run(
        server.mcp.call_tool,
        "get_project_update",
        {"update_id": 2, "wait_timeout_seconds": 10},
    )
    assert json.loads(result.content[0].text) == terminal
    assert [call.request.method for call in responses.calls] == ["GET", "GET", "GET"]
    assert [args.args for args in pause.call_args_list] == [(1,), (1,)]


@pytest.mark.parametrize("time_after_first_request", [0.5, 1.5])
@responses.activate
def test_project_update_returns_last_status_without_polling_past_deadline(
    monkeypatch, time_after_first_request
):
    running = {"id": 2, "status": "running"}
    responses.get(UPDATE_URL, json=running)
    clock = Mock(side_effect=[0, time_after_first_request, 1.5])
    monkeypatch.setattr(projects, "monotonic", clock)
    pause = Mock()
    monkeypatch.setattr(projects, "sleep", pause)
    assert json.loads(projects.get_project_update(2, wait_timeout_seconds=1)) == {
        **running,
        "wait_timed_out": True,
    }
    assert len(responses.calls) == 1
    if time_after_first_request < 1:
        pause.assert_called_once_with(0.5)
    else:
        pause.assert_not_called()


@pytest.mark.parametrize("value", [-1, 0, 121, True, 1.5])
@responses.activate
def test_project_update_rejects_invalid_wait_budget_without_http(value):
    with pytest.raises(ValueError, match="wait_timeout_seconds"):
        projects.get_project_update(2, wait_timeout_seconds=value)
    assert len(responses.calls) == 0
