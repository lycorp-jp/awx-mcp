# SPDX-License-Identifier: Apache-2.0

"""
Ansible MCP Server - Label Tools
"""

from typing import Any

from ..client import get_ansible_client, handle_pagination
from ..server import read_tool, write_tool
from ..utils import to_json


@read_tool
def list_labels(
    label_name: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> str:
    """List AWX labels.

    Use this to discover reusable tags applied across AWX resources for
    grouping and filtering. Returns label IDs and organization linkage for
    follow-up resource association workflows.

    Page {count, returned, offset, results}. While offset + returned < count
    (total), advance offset by returned.

    Args:
        label_name: Case-insensitive partial label name match on AWX.
        limit: Max rows.
        offset: Rows to skip.
    """
    with get_ansible_client() as client:
        params: dict[str, Any] = {"limit": limit, "offset": offset}

        if label_name and label_name.strip():
            params["name__icontains"] = label_name.strip()

        labels = handle_pagination(client, "/api/v2/labels/", params, with_meta=True)
        return to_json(labels)


@write_tool()
def create_label(name: str, organization_id: int) -> str:
    """Create an AWX label in an organization.

    Use this to define a tag that can be attached to resources such as job
    templates and inventories for organization-level categorization. Returns
    the created label object, including id and organization.

    Args:
        name: Label name (for example, "production" or "pci")
        organization_id: Owning organization ID (from list_organizations)
    """
    with get_ansible_client() as client:
        data = {"name": name, "organization": organization_id}
        response = client.request("POST", "/api/v2/labels/", data=data)
        return to_json(response)
