# SPDX-License-Identifier: Apache-2.0

"""HTTP contracts for optional job query, diagnostic, and list-summary arguments."""

import json

import anyio
import pytest
import responses
from responses import matchers

from awx_mcp import server
from awx_mcp.exceptions import AnsibleAuthError, AnsibleHTTPError
from awx_mcp.tools import inventories, job_templates, jobs, projects, workflow_jobs

_API = "https://test.example.com/api/v2"
_STDOUT = f"{_API}/jobs/7/stdout/"
_EVENTS = f"{_API}/jobs/7/job_events/"
_EVENTS_QUERY = {"page_size": 100, "order_by": "-counter"}


@responses.activate
def test_combines_job_template_status_and_exclusive_creation_bounds():
    responses.get(
        f"{_API}/jobs/",
        match=[
            matchers.query_param_matcher(
                {
                    "job_template": 21,
                    "status": "failed",
                    "created__gt": "2026-12-31T00:00:00+00:00",
                    "created__lt": "2027-01-01T00:00:00+00:00",
                    "page_size": 20,
                    "order_by": "-created",
                }
            )
        ],
        json={"count": 1, "results": [{"id": 7}]},
    )
    output = jobs.list_jobs(
        status="failed",
        job_template_id=21,
        created_after="2026-12-31T09:00:00+09:00",
        created_before="2027-01-01T00:00:00Z",
    )
    assert json.loads(output) == {
        "count": 1,
        "returned": 1,
        "offset": 0,
        "results": [{"id": 7}],
    }


@pytest.mark.parametrize(
    ("arg", "lookup"), [("created_after", "gt"), ("created_before", "lt")]
)
@responses.activate
def test_workflow_job_creation_bounds_can_be_used_separately(arg, lookup):
    responses.get(
        f"{_API}/workflow_jobs/",
        match=[
            matchers.query_param_matcher(
                {
                    f"created__{lookup}": "2026-12-31T00:00:00+00:00",
                    "page_size": 20,
                    "order_by": "-created",
                }
            )
        ],
        json={"count": 0, "results": []},
    )
    assert json.loads(
        workflow_jobs.list_workflow_jobs(**{arg: "2026-12-31T00:00:00Z"})
    ) == {
        "count": 0,
        "returned": 0,
        "offset": 0,
        "results": [],
    }


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"job_template_id": 0}, "job_template_id must be positive"),
        ({"created_after": "invalid"}, "created_after.*timezone"),
        ({"created_before": "2026-12-31T00:00:00"}, "created_before.*timezone"),
        (
            {
                "created_after": "2026-12-31T09:00:00+09:00",
                "created_before": "2026-12-31T00:00:00Z",
            },
            "created_after must precede created_before",
        ),
    ],
)
@responses.activate
def test_invalid_job_filters_do_not_contact_awx(kwargs, message):
    with pytest.raises(ValueError, match=message):
        jobs.list_jobs(**kwargs)
    assert not responses.calls


@pytest.mark.parametrize(
    ("tool", "endpoint", "row"),
    [
        (
            jobs.list_jobs,
            "jobs",
            {
                "id": 7,
                "name": "例",
                "status": "failed",
                "job_template": 21,
                "elapsed": 2.5,
                "started": None,
            },
        ),
        (
            job_templates.list_job_templates,
            "job_templates",
            {"id": 21, "name": "Checks", "playbook": "checks.yml", "inventory": 8},
        ),
        (
            projects.list_projects,
            "projects",
            {"id": 3, "name": "Runbooks", "scm_type": "git", "scm_revision": "abc123"},
        ),
        (
            inventories.list_inventories,
            "inventories",
            {"id": 8, "name": "Inventory", "kind": "", "total_hosts": 4},
        ),
    ],
)
@pytest.mark.parametrize("summary_only", [True, False])
@responses.activate
def test_summary_is_an_opt_in_field_projection_with_stable_pagination(
    tool, endpoint, row, summary_only
):
    full = {
        **row,
        "related": {"jobs": "/api/v2/jobs/"},
        "extra_vars": '{"key": "value"}',
        "scm_url": "https://example.com/repository",
    }
    query = {"page": 3, "page_size": 2}
    if endpoint == "jobs":
        query["order_by"] = "-created"
    responses.get(
        f"{_API}/{endpoint}/",
        match=[matchers.query_param_matcher(query)],
        json={"count": 5, "results": [full]},
    )

    output = tool(offset=4, limit=2, **({"summary_only": True} if summary_only else {}))

    assert json.loads(output) == {
        "count": 5,
        "returned": 1,
        "offset": 4,
        "results": [row if summary_only else full],
    }


@responses.activate
def test_failed_events_are_filtered_by_awx_before_pagination():
    responses.get(
        _EVENTS,
        match=[
            matchers.query_param_matcher({"failed": "true", "page": 2, "page_size": 2})
        ],
        json={"count": 3, "results": [{"id": 9, "failed": True}]},
    )
    output = jobs.get_job_events(7, limit=2, offset=2, failed_only=True)
    assert json.loads(output) == {
        "count": 3,
        "returned": 1,
        "offset": 2,
        "results": [{"id": 9, "failed": True}],
    }


@responses.activate
def test_registered_job_tool_advertises_optional_filters_and_accepts_them():
    responses.get(
        f"{_API}/jobs/",
        match=[
            matchers.query_param_matcher(
                {"job_template": 21, "page_size": 20, "order_by": "-created"}
            )
        ],
        json={"count": 1, "results": [{"id": 7, "extra_vars": '{"private":"value"}'}]},
    )

    tools = {tool.name: tool for tool in anyio.run(server.mcp.list_tools)}
    schema = tools["list_jobs"].input_schema
    assert {
        "job_template_id",
        "created_after",
        "created_before",
        "summary_only",
    } <= set(schema["properties"])
    assert schema.get("required", []) == []
    assert tools["list_jobs"].annotations.read_only_hint is True

    result = anyio.run(
        server.mcp.call_tool, "list_jobs", {"job_template_id": 21, "summary_only": True}
    )
    assert not result.is_error
    assert json.loads(result.content[0].text)["results"] == [{"id": 7}]


@pytest.mark.parametrize("format", ["txt", "json"])
@responses.activate
def test_stdout_tail_requests_the_awx_json_range_and_keeps_format(format):
    data = {
        "range": {"start": 7, "end": 9, "absolute_end": 9},
        "content": "\x1b[31mlast\x1b[0m\nlines\n",
    }
    responses.get(
        _STDOUT,
        match=[matchers.query_param_matcher({"format": "json", "start_line": -2})],
        json=data,
    )
    output = jobs.get_job_stdout(
        7, format=format, tail_lines=2, fallback_to_events=True
    )
    assert json.loads(output) == (
        data if format == "json" else {"status": "success", "stdout": "last\nlines\n"}
    )
    assert len(responses.calls) == 1


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"tail_lines": 0}, "between 1 and 1000"),
        ({"tail_lines": 1001}, "between 1 and 1000"),
        ({"tail_lines": 1, "format": "ansi"}, "require txt or json"),
        ({"fallback_to_events": True, "format": "html"}, "require txt or json"),
    ],
)
@responses.activate
def test_invalid_stdout_combinations_fail_before_http(kwargs, message):
    with pytest.raises(ValueError, match=message):
        jobs.get_job_stdout(7, **kwargs)
    assert not responses.calls


@pytest.mark.parametrize("payload", [[], {"content": None}])
@responses.activate
def test_malformed_stdout_tail_does_not_fall_back(payload):
    responses.get(_STDOUT, json=payload)
    with pytest.raises(AnsibleHTTPError, match="invalid job stdout response"):
        jobs.get_job_stdout(7, tail_lines=10, fallback_to_events=True)
    assert len(responses.calls) == 1


@pytest.mark.parametrize(
    ("status_code", "enabled", "error"),
    [
        (404, False, AnsibleHTTPError),
        (403, True, AnsibleAuthError),
        (500, True, AnsibleHTTPError),
    ],
)
@responses.activate
def test_only_opt_in_stdout_404_uses_event_fallback(status_code, enabled, error):
    responses.get(_STDOUT, status=status_code)
    with pytest.raises(error) as caught:
        jobs.get_job_stdout(7, fallback_to_events=enabled)
    assert caught.value.status_code == status_code
    assert len(responses.calls) == 1


@responses.activate
def test_stdout_fallback_uses_one_recent_event_page_and_masks_common_secrets():
    responses.get(_STDOUT, status=404)
    responses.get(
        _EVENTS,
        match=[matchers.query_param_matcher(_EVENTS_QUERY)],
        json={
            "next": f"{_EVENTS}?page=2",
            "results": [
                {"stdout": "\x1b[31mtoken=example-test-token\x1b[0m\nDone\n"},
                {},
                None,
                {"stdout": "Start\n"},
            ],
        },
    )
    result = json.loads(jobs.get_job_stdout(7, fallback_to_events=True, tail_lines=2))
    assert result == {
        "source": "job_events",
        "partial": True,
        "status": "success",
        "stdout": "token=***\nDone",
    }
    assert len(responses.calls) == 2


@responses.activate
def test_json_event_fallback_is_labeled_and_bounded():
    records = [{"stdout": "x" * 25_000}] + [{"stdout": "earlier"}] * 100
    responses.get(_STDOUT, status=404)
    responses.get(
        _EVENTS,
        json={"results": records},
        match=[matchers.query_param_matcher(_EVENTS_QUERY)],
    )
    result = json.loads(jobs.get_job_stdout(7, format="json", fallback_to_events=True))
    assert result == {"source": "job_events", "partial": True, "content": "x" * 24_000}
    assert len(responses.calls) == 2


@pytest.mark.parametrize("payload", [[], {"results": None}])
@responses.activate
def test_malformed_fallback_does_not_claim_stdout_recovery(payload):
    responses.get(_STDOUT, status=404)
    responses.get(_EVENTS, json=payload)
    with pytest.raises(AnsibleHTTPError, match="invalid job event list"):
        jobs.get_job_stdout(7, fallback_to_events=True)
