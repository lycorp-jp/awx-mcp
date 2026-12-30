# SPDX-License-Identifier: Apache-2.0

"""Exercise SDK argument parsing before the instrumented AWX tools run."""

import json

import anyio
import pytest
import responses
from mcp.server.mcpserver.exceptions import ToolError

from awx_mcp.server import mcp

BASE = "https://test.example.com/api/v2/"
VARS = {"label": "true", "nested": [False, None, 3, "한글"]}


@pytest.mark.parametrize(
    "tool,resource,id_key,field",
    [
        ("launch_job", "job_templates", "template_id", "extra_vars"),
        ("launch_workflow", "workflow_job_templates", "template_id", "extra_vars"),
        ("launch_system_job", "system_job_templates", "template_id", "extra_vars"),
        ("update_job_template", "job_templates", "template_id", "extra_vars"),
        (
            "update_workflow_template",
            "workflow_job_templates",
            "template_id",
            "extra_vars",
        ),
        ("update_host", "hosts", "host_id", "variables"),
        ("update_group", "groups", "group_id", "variables"),
        ("update_inventory", "inventories", "inventory_id", "variables"),
        ("update_inventory_source", "inventory_sources", "source_id", "source_vars"),
        ("update_schedule", "schedules", "schedule_id", "extra_data"),
    ],
)
@responses.activate
def test_json_string_through_sdk(tool, resource, id_key, field):
    launch = tool.startswith("launch_")
    method = "POST" if launch else "PATCH"
    url = f"{BASE}{resource}/7/" + ("launch/" if launch else "")
    responses.add(method, url, json={"id": 42})
    other = {"inventory": 9} if tool == "launch_job" else {}
    args = {id_key: 7, field: json.dumps(VARS), **other}
    result = anyio.run(mcp.call_tool, tool, args)
    assert json.loads(result.content[0].text) == {"id": 42}
    assert len(responses.calls) == 1
    body = json.loads(responses.calls[0].request.body)
    value = body.pop(field)
    assert body == other
    assert (value if field == "extra_data" else json.loads(value)) == VARS


@pytest.mark.parametrize("raw", ["{}", None, "invalid"])
@responses.activate
def test_launch_job_boundaries(raw):
    args = {"template_id": 7, "extra_vars": raw}
    responses.post(BASE + "job_templates/7/launch/", json={"id": 42})
    if raw == "invalid":
        with pytest.raises(ToolError, match="Invalid JSON in extra_vars"):
            anyio.run(mcp.call_tool, "launch_job", args)
        assert not responses.calls
    else:
        anyio.run(mcp.call_tool, "launch_job", args)
        expected = {} if raw is None else {"extra_vars": raw}
        assert json.loads(responses.calls[0].request.body) == expected


def test_launch_job_still_advertises_nullable_string():
    tool = next(t for t in anyio.run(mcp.list_tools) if t.name == "launch_job")
    field = tool.input_schema["properties"]["extra_vars"]
    assert {option["type"] for option in field["anyOf"]} == {"string", "null"}
    assert field["default"] is None


@responses.activate
def test_launch_job_rejects_array_before_http():
    with pytest.raises(ToolError, match="extra_vars"):
        anyio.run(mcp.call_tool, "launch_job", {"template_id": 7, "extra_vars": "[]"})
    assert not responses.calls
