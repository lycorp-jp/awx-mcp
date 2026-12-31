# SPDX-License-Identifier: Apache-2.0

"""
Ansible MCP Server - Job Management Tools
"""

import re
from typing import Any

from ..client import AnsibleClient, get_ansible_client, handle_pagination
from ..exceptions import AnsibleHTTPError
from ..server import read_tool, write_tool
from ..utils import mask_secrets, to_json
from ._helpers import created_range_params, list_resource

_JOB_SUMMARY_FIELDS = (
    "id",
    "name",
    "status",
    "job_template",
    "created",
    "started",
    "finished",
    "elapsed",
)
_MAX_TAIL_LINES = 1000
_EVENT_STDOUT_PAGE_SIZE = 100
_EVENT_STDOUT_MAX_CHARS = 24_000
_ANSI_COLOR = re.compile(r"\x1b\[[0-9:;]*m")


@read_tool
def list_jobs(
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
    order_by: str = "-created",
    job_template_id: int | None = None,
    created_after: str | None = None,
    created_before: str | None = None,
    summary_only: bool = False,
) -> str:
    """List regular playbook runs, newest first.

    For workflows use list_workflow_jobs, for maintenance list_system_jobs.

    Page {count, returned, offset, results}. While offset + returned < count
    (total), advance offset by returned.

    Args:
        limit: Max rows.
        offset: Rows to skip.
        status: pending, waiting, running, successful, failed or canceled.
        order_by: Prefix a field with "-" for descending (e.g. -created).
        job_template_id: Positive Job Template ID.
        created_after: Exclusive lower bound, ISO 8601 timestamp with timezone.
        created_before: Exclusive upper bound, ISO 8601 timestamp with timezone.
        summary_only: Keep IDs, names, status, template ID and timing fields.
    """
    params: dict[str, Any] = {
        "order_by": order_by,
        **created_range_params(created_after, created_before),
    }
    if status is not None:
        params["status"] = status
    if job_template_id is not None:
        if job_template_id <= 0:
            raise ValueError("job_template_id must be positive.")
        params["job_template"] = job_template_id

    with get_ansible_client() as client:
        return list_resource(
            client,
            "/api/v2/jobs/",
            limit=limit,
            offset=offset,
            params=params,
            summary_fields=_JOB_SUMMARY_FIELDS if summary_only else None,
        )


@read_tool
def get_job(job_id: int) -> str:
    """Track a playbook run by job_id from list_jobs, launch_job or relaunch_job.

    Includes state, timings and links. For workflows use get_workflow_job, for
    maintenance get_system_job.
    """
    with get_ansible_client() as client:
        job = client.request("GET", f"/api/v2/jobs/{job_id}/")
        return to_json(job)


@write_tool(destructive=True)
def cancel_job(job_id: int) -> str:
    """Stop a running playbook job.

    Targets may remain partially changed. Use job_id from list_jobs or launch_job.
    Verify final state with get_job. For workflows use cancel_workflow_job.
    """
    with get_ansible_client() as client:
        response = client.request("POST", f"/api/v2/jobs/{job_id}/cancel/")
        return to_json(response)


@write_tool(destructive=True)
def relaunch_job(job_id: int) -> str:
    """Relaunch a completed or failed AWX regular playbook job.

    Use this to rerun one playbook execution with the same template context.
    Returns a new job object with a new job_id for tracking via get_job.
    For multi-step workflow reruns, use relaunch_workflow_job instead.
    A server-configured Job Template allowlist may restrict this operation.

    Args:
        job_id: ID of the job to relaunch (from list_jobs or get_job)
    """
    from ..settings import get_settings
    from ._helpers import require_allowed_job_template

    with get_ansible_client() as client:
        allowed_ids = get_settings().allowed_job_template_ids
        if allowed_ids is not None:
            job = client.request("GET", f"/api/v2/jobs/{job_id}/")
            template_id = job.get("job_template") if isinstance(job, dict) else None
            require_allowed_job_template(template_id, allowed_ids)
        response = client.request("POST", f"/api/v2/jobs/{job_id}/relaunch/")
        return to_json(response)


@read_tool
def get_job_events(
    job_id: int, limit: int = 20, offset: int = 0, failed_only: bool = False
) -> str:
    """Read task history for a regular job.

    Use job_id from list_jobs or launch_job. failed_only filters before paging.
    For logs use get_job_stdout, for host rollups get_job_host_summaries.

    Page {count, returned, offset, results}. While offset + returned < count
    (total), advance offset by returned.

    Args:
        limit: Max rows.
        offset: Rows to skip.
    """
    with get_ansible_client() as client:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if failed_only:
            params["failed"] = "true"
        events = handle_pagination(
            client, f"/api/v2/jobs/{job_id}/job_events/", params, with_meta=True
        )
        return to_json(events)


@read_tool
def get_job_stdout(
    job_id: int,
    format: str = "txt",
    tail_lines: int | None = None,
    fallback_to_events: bool = False,
) -> str:
    """Read rendered output of a regular playbook job.

    Use job_id from list_jobs or launch_job. For structured events use get_job_events.

    Args:
        format: txt, html, json, ansi, txt_download or ansi_download.
        tail_lines: Last 1 to 1000 lines from AWX (txt/json only).
        fallback_to_events: On stdout 404 only, recover partial text from up to
            100 recent events, labeled job_events (txt/json only).
    """
    valid_formats = ["txt", "html", "json", "ansi", "txt_download", "ansi_download"]
    if format not in valid_formats:
        raise ValueError(f"Invalid format. Must be one of: {', '.join(valid_formats)}")
    if tail_lines is not None and not 1 <= tail_lines <= _MAX_TAIL_LINES:
        raise ValueError(f"tail_lines must be between 1 and {_MAX_TAIL_LINES}.")
    if (tail_lines is not None or fallback_to_events) and format not in {"txt", "json"}:
        raise ValueError(
            "tail_lines and fallback_to_events require txt or json format."
        )

    with get_ansible_client() as client:
        endpoint = f"/api/v2/jobs/{job_id}/stdout/"
        try:
            if tail_lines is not None:
                data = client.request(
                    "GET",
                    endpoint,
                    params={"format": "json", "start_line": -tail_lines},
                )
                if not isinstance(data, dict) or not isinstance(
                    data.get("content"), str
                ):
                    raise AnsibleHTTPError(
                        "AWX returned an invalid job stdout response."
                    )
                if format == "json":
                    return to_json(data)
                text = _ANSI_COLOR.sub("", data["content"])
                return to_json({"status": "success", "stdout": text})
            if format != "json":
                text = client.request_text("GET", endpoint, params={"format": format})
                return to_json({"status": "success", "stdout": text})
            return to_json(client.request("GET", endpoint, params={"format": "json"}))
        except AnsibleHTTPError as exc:
            if not fallback_to_events or exc.status_code != 404:
                raise
            return _read_stdout_from_events(client, job_id, format, tail_lines)


def _read_stdout_from_events(
    client: AnsibleClient, job_id: int, format: str, tail_lines: int | None
) -> str:
    page = client.request(
        "GET",
        f"/api/v2/jobs/{job_id}/job_events/",
        params={"page_size": _EVENT_STDOUT_PAGE_SIZE, "order_by": "-counter"},
    )
    if not isinstance(page, dict) or not isinstance(page.get("results"), list):
        raise AnsibleHTTPError("AWX returned an invalid job event list.")

    events = page["results"][:_EVENT_STDOUT_PAGE_SIZE]
    parts = []
    for event in reversed(events):
        stdout = event.get("stdout") if isinstance(event, dict) else None
        if isinstance(stdout, str) and stdout:
            plain = mask_secrets(_ANSI_COLOR.sub("", stdout))
            parts.append(plain[-_EVENT_STDOUT_MAX_CHARS:].rstrip("\r\n"))
    text = "\n".join(parts)[-_EVENT_STDOUT_MAX_CHARS:]
    if tail_lines is not None:
        text = "\n".join(text.splitlines()[-tail_lines:])

    result: dict[str, Any] = {"source": "job_events", "partial": True}
    if format == "json":
        result["content"] = text
    else:
        result.update(status="success", stdout=text)
    return to_json(result)


@read_tool
def get_job_host_summaries(job_id: int, limit: int = 20, offset: int = 0) -> str:
    """Read per-host successes, changes and failures for a regular job.

    Use job_id from list_jobs or launch_job. For tasks use get_job_events, for
    logs get_job_stdout.

    Page {count, returned, offset, results}. While offset + returned < count
    (total), advance offset by returned.

    Args:
        limit: Max rows.
        offset: Rows to skip.
    """
    with get_ansible_client() as client:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        summaries = handle_pagination(
            client,
            f"/api/v2/jobs/{job_id}/job_host_summaries/",
            params,
            with_meta=True,
        )
        return to_json(summaries)
