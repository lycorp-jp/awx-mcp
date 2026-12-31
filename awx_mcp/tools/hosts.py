# SPDX-License-Identifier: Apache-2.0

"""
Ansible MCP Server - Host Management Tools
"""

from ..client import get_ansible_client
from ..server import read_tool, write_tool
from ..utils import OptionalJsonText, to_json, validate_json_str
from ._helpers import delete_resource, drop_none, get_resource, list_resource


@read_tool
def list_hosts(
    inventory_id: int | None = None,
    limit: int = 20,
    offset: int = 0,
    hostname: str | None = None,
) -> str:
    """List AWX hosts.

    Returns individual managed machines and their IDs, optionally scoped to one
    inventory. For logical collections inside an inventory, use list_groups
    instead.

    Page {count, returned, offset, results}. While offset + returned < count
    (total), advance offset by returned.

    Args:
        inventory_id: Optional ID of inventory to filter hosts
            (from list_inventories response)
        limit: Max rows.
        hostname: Case-insensitive partial hostname match on AWX.
        offset: Rows to skip.
    """
    with get_ansible_client() as client:
        if inventory_id is not None:
            endpoint = f"/api/v2/inventories/{inventory_id}/hosts/"
        else:
            endpoint = "/api/v2/hosts/"
        return list_resource(
            client, endpoint, limit=limit, offset=offset, name=hostname
        )


@read_tool
def get_host(host_id: int) -> str:
    """Inspect host variables, inventory and state before changes.

    Find host_id via list_hosts.
    """
    with get_ansible_client() as client:
        return get_resource(client, f"/api/v2/hosts/{host_id}/")


@write_tool()
def create_host(
    name: str,
    inventory_id: int,
    variables: str = "{}",
    description: str = "",
    enabled: bool = True,
) -> str:
    """Create a machine record by name or IP in an inventory.

    Use inventory_id from list_inventories. Pass variables as JSON text and
    description as host details. enabled controls participation in runs.
    Use the returned ID for update_host or add_host_to_group. For existing hosts
    use add_host_to_group.
    """
    validate_json_str(variables, "variables")

    with get_ansible_client() as client:
        data = {
            "name": name,
            "inventory": inventory_id,
            "variables": variables,
            "description": description,
            "enabled": enabled,
        }
        response = client.request("POST", "/api/v2/hosts/", data=data)
        return to_json(response)


@write_tool(idempotent=True)
def update_host(
    host_id: int,
    name: str | None = None,
    variables: OptionalJsonText = None,
    description: str | None = None,
    enabled: bool | None = None,
) -> str:
    """Update AWX host metadata and variables.

    Use this to modify an existing host's name, description, or variables while
    preserving its inventory and group relationships. For creating a new host,
    use create_host.

    Args:
        host_id: ID of the host (from list_hosts response)
        name: New name for the host
        variables: JSON string of host variables
        description: New description for the host
        enabled: Whether the host is included in job runs
    """
    if variables is not None:
        validate_json_str(variables, "variables")

    with get_ansible_client() as client:
        data = drop_none(
            name=name,
            variables=variables,
            description=description,
            enabled=enabled,
        )
        response = client.request("PATCH", f"/api/v2/hosts/{host_id}/", data=data)
        return to_json(response)


@write_tool(destructive=True)
def delete_host(host_id: int) -> str:
    """Permanently delete the AWX host record and detach all group memberships.

    Find host_id via list_hosts and verify with get_host first.
    """
    with get_ansible_client() as client:
        return delete_resource(
            client, f"/api/v2/hosts/{host_id}/", message=f"Host {host_id} deleted"
        )
