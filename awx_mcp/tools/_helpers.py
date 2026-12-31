# SPDX-License-Identifier: Apache-2.0

"""Small resource operations shared by tool modules that own the client context."""

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from ..client import AnsibleClient, handle_pagination
from ..utils import to_json


def drop_none(**fields: Any) -> dict[str, Any]:
    """Omit absent optional fields while retaining explicit false/empty values."""
    return {key: value for key, value in fields.items() if value is not None}


def _parse_created_bound(value: str, name: str) -> datetime:
    # Python 3.10 does not accept a terminal "Z" in fromisoformat.
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        bound = datetime.fromisoformat(normalized)
        if bound.utcoffset() is not None:
            return bound.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError(
            f"{name} must be an ISO 8601 timestamp with a timezone."
        ) from exc
    raise ValueError(f"{name} must be an ISO 8601 timestamp with a timezone.")


def created_range_params(
    created_after: str | None, created_before: str | None
) -> dict[str, str]:
    """Make an exclusive AWX creation range from timezone-aware timestamps."""
    start = (
        _parse_created_bound(created_after, "created_after")
        if created_after is not None
        else None
    )
    end = (
        _parse_created_bound(created_before, "created_before")
        if created_before is not None
        else None
    )
    if start is not None and end is not None and start >= end:
        raise ValueError("created_after must precede created_before.")

    params = {}
    if start is not None:
        params["created__gt"] = start.isoformat()
    if end is not None:
        params["created__lt"] = end.isoformat()
    return params


def summarize_results(
    envelope: dict[str, Any], fields: tuple[str, ...]
) -> dict[str, Any]:
    """Project rows to named fields while preserving all pagination metadata."""
    return {
        **envelope,
        "results": [
            {field: row[field] for field in fields if field in row}
            for row in envelope["results"]
        ],
    }


def list_resource(
    client: AnsibleClient,
    endpoint: str,
    *,
    limit: int = 20,
    offset: int = 0,
    name: str | None = None,
    params: Mapping[str, Any] | None = None,
    summary_fields: tuple[str, ...] | None = None,
) -> str:
    """Serialize a paginated resource list with an optional partial-name filter."""
    query = dict(params or {})
    query.update(limit=limit, offset=offset)
    if name and name.strip():
        query["name__icontains"] = name.strip()
    envelope = handle_pagination(client, endpoint, query, with_meta=True)
    if summary_fields is not None:
        envelope = summarize_results(envelope, summary_fields)
    return to_json(envelope)


def get_resource(client: AnsibleClient, endpoint: str) -> str:
    """Serialize one resource without changing the API response fields."""
    return to_json(client.request("GET", endpoint))


def delete_resource(client: AnsibleClient, endpoint: str, *, message: str) -> str:
    """Delete a resource and return its tool-specific success message."""
    client.request("DELETE", endpoint)
    return to_json({"status": "success", "message": message})


def require_allowed_job_template(
    template_id: object, allowed_ids: tuple[int, ...]
) -> None:
    """Reject jobs with an unknown or disallowed source template."""
    if type(template_id) is not int or template_id not in allowed_ids:
        raise PermissionError(
            "Job template denied by AWX_MCP_ALLOWED_JOB_TEMPLATE_IDS."
        )
