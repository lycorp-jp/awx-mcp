# SPDX-License-Identifier: Apache-2.0

"""
Ansible MCP Server - Notification Template Tools
"""

from typing import Any

from ..client import get_ansible_client, handle_pagination
from ..server import read_tool, write_tool
from ..utils import to_json


@read_tool
def list_notification_templates(
    template_name: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> str:
    """List AWX notification templates.

    Use this to discover alert integrations (email, Slack, webhook, and more)
    available for job and workflow event notifications. Returns template IDs
    for get_notification_template and test_notification_template.

    Page {count, returned, offset, results}. While offset + returned < count
    (total), advance offset by returned.

    Args:
        template_name: Case-insensitive partial notification template name match on AWX.
        limit: Max rows.
        offset: Rows to skip.
    """
    with get_ansible_client() as client:
        params: dict[str, Any] = {"limit": limit, "offset": offset}

        if template_name and template_name.strip():
            params["name__icontains"] = template_name.strip()

        envelope = handle_pagination(
            client, "/api/v2/notification_templates/", params, with_meta=True
        )
        return to_json(envelope)


@read_tool
def get_notification_template(template_id: int) -> str:
    """Get details for one AWX notification template.

    Use this when you need backend type and configuration metadata for a
    specific notifier before testing or attaching it to resources. Pair with
    list_notification_templates to discover template IDs.

    Args:
        template_id: ID of the notification template (from list_notification_templates)
    """
    with get_ansible_client() as client:
        template = client.request(
            "GET", f"/api/v2/notification_templates/{template_id}/"
        )
        return to_json(template)


@write_tool()
def test_notification_template(template_id: int) -> str:
    """Send a test event through an AWX notification template.

    Use this to validate notifier connectivity and credentials before relying
    on event-driven alerts from jobs or workflows. Returns the test result
    payload for troubleshooting delivery behavior.

    Args:
        template_id: ID of the notification template (from list_notification_templates)
    """
    with get_ansible_client() as client:
        response = client.request(
            "POST", f"/api/v2/notification_templates/{template_id}/test/"
        )
        return to_json(response)
