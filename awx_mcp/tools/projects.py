# SPDX-License-Identifier: Apache-2.0

"""
Ansible MCP Server - Project Management Tools

Project CRUD, SCM sync, playbook listing, and project update monitoring.
"""

from time import monotonic, sleep
from typing import Any

from ..client import (
    get_ansible_client,
    handle_pagination,
)
from ..server import read_tool, write_tool
from ..utils import to_json
from ._helpers import summarize_results

_PROJECT_SUMMARY_FIELDS = (
    "id",
    "name",
    "status",
    "organization",
    "scm_type",
    "scm_revision",
)


@read_tool
def list_projects(
    project_name: str | None = None,
    limit: int = 20,
    offset: int = 0,
    summary_only: bool = False,
) -> str:
    """List AWX projects.

    Returns SCM project records that supply playbooks for job templates and
    workflows. Use returned project_id values with sync_project,
    list_project_playbooks, and create_job_template.

    Project name searches are performed server-side using AWX's
    case-insensitive partial-name filter. Prefer this over paging through the
    whole collection when resolving a name to an ID.

    Returns a JSON envelope {count, returned, offset, results}. count is the
    server-side total; if offset + returned < count, call again with
    offset=offset+returned to page through.

    Args:
        project_name: Optional full or partial project name, matched
            case-insensitively.
        limit: Maximum number of results to return
        offset: Number of results to skip
        summary_only: Keep only IDs, names, status, organization, and SCM details.
    """
    with get_ansible_client() as client:
        params: dict[str, Any] = {"limit": limit, "offset": offset}

        if project_name and project_name.strip():
            params["name__icontains"] = project_name.strip()

        envelope = handle_pagination(
            client, "/api/v2/projects/", params, with_meta=True
        )
        if summary_only:
            envelope = summarize_results(envelope, _PROJECT_SUMMARY_FIELDS)
        return to_json(envelope)


@read_tool
def get_project(project_id: int) -> str:
    """Get details for one AWX project.

    Use this when you need SCM settings, organization linkage, and update
    status for a specific project. For project discovery across AWX,
    use list_projects first.

    Args:
        project_id: ID of the project (from list_projects response)
    """
    with get_ansible_client() as client:
        project = client.request("GET", f"/api/v2/projects/{project_id}/")
        return to_json(project)


def _normalize_scm_type(scm_type: str) -> str:
    if scm_type not in ("", "git", "hg", "svn", "manual"):
        raise ValueError("Invalid SCM type. Must be one of: git, hg, svn, manual")
    return "" if scm_type == "manual" else scm_type


@write_tool()
def create_project(
    name: str,
    organization_id: int,
    scm_type: str,
    scm_url: str | None = None,
    scm_branch: str | None = None,
    credential_id: int | None = None,
    description: str = "",
) -> str:
    """Create an AWX project for playbook content.

    Use this to register an SCM repository (or manual project) under an AWX
    organization. Returns project_id for sync_project and
    list_project_playbooks.

    Args:
        name: Name of the project
        organization_id: ID of the organization (from list_organizations response)
        scm_type: SCM type (git, svn, manual or empty string).
            Legacy hg is unsupported by AWX 24.6.1.
        scm_url: URL for the repository
        scm_branch: Branch/tag/commit to checkout
        credential_id: ID of the credential for SCM access
            (from list_credentials response)
        description: Description of the project
    """
    scm_type = _normalize_scm_type(scm_type)
    if scm_type and not scm_url:
        raise ValueError("SCM URL is required for non-manual SCM types")

    with get_ansible_client() as client:
        data = {
            "name": name,
            "organization": organization_id,
            "scm_type": scm_type,
            "description": description,
        }

        if scm_url is not None:
            data["scm_url"] = scm_url
        if scm_branch is not None:
            data["scm_branch"] = scm_branch
        if credential_id is not None:
            data["credential"] = credential_id

        response = client.request("POST", "/api/v2/projects/", data=data)
        return to_json(response)


@write_tool(idempotent=True)
def update_project(
    project_id: int,
    name: str | None = None,
    scm_type: str | None = None,
    scm_url: str | None = None,
    scm_branch: str | None = None,
    description: str | None = None,
) -> str:
    """Update AWX project metadata and SCM settings.

    Use this to adjust repository details, branch targeting, or project naming
    for an existing AWX project. For pulling latest SCM content after updates,
    use sync_project.

    Args:
        project_id: ID of the project (from list_projects response)
        name: New name for the project
        scm_type: New SCM type (git, svn, manual or empty string).
            Legacy hg is unsupported by AWX 24.6.1.
        scm_url: New URL for the repository
        scm_branch: New branch/tag/commit to checkout
        description: New description
    """
    if scm_type is not None:
        scm_type = _normalize_scm_type(scm_type)

    with get_ansible_client() as client:
        data = {}
        if name is not None:
            data["name"] = name
        if scm_type is not None:
            data["scm_type"] = scm_type
        if scm_url is not None:
            data["scm_url"] = scm_url
        if scm_branch is not None:
            data["scm_branch"] = scm_branch
        if description is not None:
            data["description"] = description

        response = client.request("PATCH", f"/api/v2/projects/{project_id}/", data=data)
        return to_json(response)


@write_tool(destructive=True)
def delete_project(project_id: int) -> str:
    """Delete an AWX project.

    WARNING: This permanently removes the project record and its SCM sync
    history reference in AWX. Verify dependencies (such as job templates) and
    confirm target with get_project before deletion.

    Args:
        project_id: ID of the project (from list_projects response)
    """
    with get_ansible_client() as client:
        client.request("DELETE", f"/api/v2/projects/{project_id}/")
        return to_json(
            {"status": "success", "message": f"Project {project_id} deleted"}
        )


@write_tool(destructive=True)
def sync_project(project_id: int) -> str:
    """Start an AWX project SCM sync.

    Use this to fetch playbook content from a project's SCM source into AWX.
    For dynamic host discovery syncs, use sync_inventory_source instead.
    Returns a project update record trackable via get_project_update.

    Args:
        project_id: ID of the project (from list_projects response)
    """
    with get_ansible_client() as client:
        response = client.request("POST", f"/api/v2/projects/{project_id}/update/")
        return to_json(response)


# =============================================================================
# Project Playbooks
# =============================================================================


@read_tool
def list_project_playbooks(project_id: int) -> str:
    """List AWX playbooks discovered in a project.

    Use this after sync_project to see playbook filenames currently available
    for job template configuration. For SCM sync run history, use
    list_project_updates.

    Args:
        project_id: ID of the project (from list_projects response)
    """
    with get_ansible_client() as client:
        playbooks = client.request("GET", f"/api/v2/projects/{project_id}/playbooks/")
        return to_json(playbooks)


# =============================================================================
# Project Update Monitoring
# =============================================================================


@read_tool
def list_project_updates(
    project_id: int, limit: int = 20, offset: int = 0, order_by: str = "-created"
) -> str:
    """List AWX project SCM sync history.

    Newest first by default (order_by="-created"); AWX's own default is
    oldest-first.

    Returns update records for repository fetch/update runs on a project. For
    inventory source host-discovery sync history, use list_inventory_updates
    instead.

    Returns a JSON envelope {count, returned, offset, results}. count is the
    server-side total; if offset + returned < count, call again with
    offset=offset+returned to page through.

    Args:
        project_id: ID of the project (from list_projects response)
        limit: Maximum number of results to return
        offset: Number of results to skip
        order_by: Sort field; prefix with "-" for descending
            (e.g. -created, created, -finished, id, status)
    """
    with get_ansible_client() as client:
        params = {"limit": limit, "offset": offset, "order_by": order_by}
        envelope = handle_pagination(
            client,
            f"/api/v2/projects/{project_id}/project_updates/",
            params,
            with_meta=True,
        )
        return to_json(envelope)


@read_tool
def get_project_update(update_id: int, wait_timeout_seconds: int | None = None) -> str:
    """Get details for one AWX project update.

    Use this to inspect status, timing, and result metadata for an SCM sync
    run. For inventory source sync runs, use get_inventory_update instead.
    When polling expires while the update is active, the last AWX response
    includes wait_timed_out=true. An in-flight AWX request uses its normal
    HTTP timeouts. Polling does not start, cancel, or restart the sync.

    Args:
        update_id: ID of the project update (from sync_project or list_project_updates)
        wait_timeout_seconds: Optional polling budget of 1 to 120 seconds.
    """
    if wait_timeout_seconds is not None and (
        type(wait_timeout_seconds) is not int or not 1 <= wait_timeout_seconds <= 120
    ):
        raise ValueError("wait_timeout_seconds must be an integer between 1 and 120.")

    endpoint = f"/api/v2/project_updates/{update_id}/"
    with get_ansible_client() as client:
        deadline = (
            monotonic() + wait_timeout_seconds
            if wait_timeout_seconds is not None
            else None
        )
        update = client.request("GET", endpoint)
        while (
            deadline is not None
            and isinstance(update, dict)
            and update.get("status") in ("new", "pending", "waiting", "running")
        ):
            remaining = deadline - monotonic()
            if remaining > 0:
                sleep(min(remaining, 1))
            if monotonic() >= deadline:
                return to_json({**update, "wait_timed_out": True})
            update = client.request("GET", endpoint)
        return to_json(update)


@write_tool(destructive=True)
def cancel_project_update(update_id: int) -> str:
    """Cancel a running AWX project update.

    WARNING: Cancels an in-flight SCM sync and may leave project content only
    partially refreshed for that run. Use get_project_update to verify the
    final canceled state.

    Args:
        update_id: ID of the project update (from list_project_updates response)
    """
    with get_ansible_client() as client:
        response = client.request(
            "POST", f"/api/v2/project_updates/{update_id}/cancel/"
        )
        return to_json(response)


@read_tool
def get_project_update_stdout(update_id: int, format: str = "txt") -> str:
    """Get AWX stdout logs for a project update.

    Use this when sync status alone is not enough and you need detailed SCM
    fetch output for troubleshooting. Pair with get_project_update to locate
    the relevant update_id and status.

    Args:
        update_id: ID of the project update (from list_project_updates response)
        format: Output format (txt, html, json, ansi)
    """
    valid_formats = ["txt", "html", "json", "ansi", "txt_download", "ansi_download"]
    if format not in valid_formats:
        raise ValueError(f"Invalid format. Must be one of: {', '.join(valid_formats)}")

    with get_ansible_client() as client:
        endpoint = f"/api/v2/project_updates/{update_id}/stdout/"
        if format != "json":
            text = client.request_text("GET", endpoint, params={"format": format})
            return to_json({"status": "success", "stdout": text})
        return to_json(client.request("GET", endpoint, params={"format": "json"}))
