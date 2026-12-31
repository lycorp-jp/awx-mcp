# SPDX-License-Identifier: Apache-2.0

"""Server identity, instructions and per-tool metadata advertised to clients."""

import anyio
import pytest
from mcp import Client

import awx_mcp.tools  # noqa: F401  (registers the tools on server.mcp)
from awx_mcp import server
from awx_mcp.utils import package_version
from tests.test_resources_prompts import mcp_session


def test_server_identity_and_instructions():
    assert server.mcp.name == "awx-mcp"
    assert server.mcp.version == package_version()
    instructions = server.mcp.instructions or ""
    # the conventions the model needs before its first call
    for needle in ("offset + returned < count", "get_job_stdout", "403"):
        assert needle in instructions


@pytest.mark.parametrize(
    ("name", "title"),
    [
        ("list_job_templates", "List job templates"),
        ("list_object_roles", "List object roles"),
        ("get_project_update_stdout", "Get project update stdout"),
        ("list_rbac_x", "List RBAC x"),
    ],
)
def test_tool_title(name, title):
    assert server.tool_title(name) == title


def test_every_tool_has_a_title_and_open_world_hint():
    tools = anyio.run(server.mcp.list_tools)
    missing_title = [t.name for t in tools if not t.title]
    not_open_world = [
        t.name for t in tools if not (t.annotations and t.annotations.open_world_hint)
    ]
    assert missing_title == []
    assert not_open_world == []


def test_catalog_and_guidance_match_across_sdk_clients():
    async def compare():
        async with mcp_session(server.mcp) as (legacy, initialized):
            original = await legacy.list_tools()
        async with Client(server.mcp, mode="auto") as client:
            discovered = await client.list_tools()
            assert (
                client.instructions
                == initialized.instructions
                == server.SERVER_INSTRUCTIONS
            )
            assert discovered.tools == original.tools
        return {tool.name: tool.description for tool in original.tools}

    descriptions = anyio.run(compare)
    assert "workflow_job to get_workflow_job(job_id)" in descriptions["launch_job"]
    assert "list_workflow_job_nodes" in descriptions["launch_workflow"]
    assert "filename array" in descriptions["list_project_playbooks"]
    assert "offset + returned < count" in descriptions["list_jobs"]
    assert "1 to 1000" in descriptions["get_job_stdout"]
    assert "404" in descriptions["get_job_stdout"]
    assert "partially changed" in descriptions["cancel_job"]
    assert "Permanently" in descriptions["delete_host"]
    assert "Args:" not in descriptions["list_jobs"]
    assert "\nlimit: " in descriptions["list_jobs"]
