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
    """List AWX regular playbook jobs, optionally filtered by status.

    Newest first by default (order_by="-created") — without an explicit
    ordering AWX returns jobs oldest-first, which is rarely what "recent
    jobs" means.

    Use this for single playbook executions launched from job templates.
    For multi-step orchestration runs, use list_workflow_jobs instead.
    For AWX maintenance runs, use list_system_jobs instead.

    Returns a JSON envelope {count, returned, offset, results}. count is the
    server-side total; if offset + returned < count, call again with
    offset=offset+returned to page through.

    Args:
        status: Filter by job status
            (pending, waiting, running, successful, failed, canceled)
        limit: Maximum number of results to return
        offset: Number of results to skip
        order_by: Sort field; prefix with "-" for descending
            (e.g. -created, created, -finished, id, status)
        job_template_id: Filter by AWX job template ID.
        created_after: Return jobs created strictly after this ISO 8601 timestamp
            with a timezone, e.g. 2026-12-31T09:00:00+09:00.
        created_before: Return jobs created strictly before this ISO 8601 timestamp
            with a timezone.
        summary_only: Keep only IDs, names, status, template ID, and timing fields.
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
    """Get details for a single AWX playbook execution job.

    Use this after launch_job or relaunch_job to track state, timings, and
    related resources.
    For workflow run details, use get_workflow_job instead.
    For system maintenance run details, use get_system_job instead.

    Args:
        job_id: ID of the job (from list_jobs, launch_job, or relaunch_job response)
    """
    with get_ansible_client() as client:
        job = client.request("GET", f"/api/v2/jobs/{job_id}/")
        return to_json(job)


@write_tool(destructive=True)
def cancel_job(job_id: int) -> str:
    """Cancel a running AWX regular playbook job.

    WARNING: This stops an in-flight execution and may leave target systems
    partially changed.
    Use get_job to confirm the terminal status after cancellation.
    For workflow-run cancellation, use cancel_workflow_job instead.

    Args:
        job_id: ID of the job (from list_jobs or launch_job response)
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
    """Get event stream records for a specific AWX regular job.

    Use this for task-level execution history when status alone is not enough.
    Pair with get_job_stdout for readable logs and get_job_host_summaries for
    per-host rollups.

    Returns a JSON envelope {count, returned, offset, results}. count is the
    server-side total; if offset + returned < count, call again with
    offset=offset+returned to page through.

    Args:
        job_id: ID of the job (from list_jobs or launch_job response)
        limit: Maximum number of results to return
        offset: Number of results to skip
        failed_only: Apply AWX's failed-event filter before pagination.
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
    """Get stdout logs for a specific AWX regular playbook job.

    Use this to read rendered execution output after launch_job, relaunch_job,
    or get_job.
    Returns stdout content in the requested format for troubleshooting or reporting.
    For structured event-level detail, use get_job_events.

    Args:
        job_id: ID of the job (from list_jobs or launch_job response)
        format: Output format (txt, html, json, ansi, txt_download, ansi_download)
        tail_lines: Request 1 to 1000 trailing lines directly from AWX.
            Supported for txt and json formats.
        fallback_to_events: On an AWX stdout 404, reconstruct partial text from
            up to 100 recent job events and label its source as job_events.
            Supported for txt and json formats.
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
    """Get AWX per-host result summaries for a regular playbook job.

    Use this to quickly identify which hosts succeeded, changed, or failed in one run.
    Pair with get_job_events for task-level detail and get_job_stdout for full logs.

    Returns a JSON envelope {count, returned, offset, results}. count is the
    server-side total; if offset + returned < count, call again with
    offset=offset+returned to page through.

    Args:
        job_id: ID of the job (from list_jobs or launch_job response)
        limit: Maximum number of results to return
        offset: Number of results to skip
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
