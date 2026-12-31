# SPDX-License-Identifier: Apache-2.0

"""
Ansible MCP Server - Group Management Tools
"""

from ..client import get_ansible_client
from ..server import read_tool, write_tool
from ..utils import OptionalJsonText, to_json, validate_json_str
from ._helpers import delete_resource, drop_none, get_resource, list_resource


@read_tool
def list_groups(
    inventory_id: int | None = None,
    group_name: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> str:
    """List AWX inventory groups.

    Returns logical host groupings within inventories and their group IDs for
    membership operations. For individual machine records, use list_hosts
    instead.

    Page {count, returned, offset, results}. While offset + returned < count
    (total), advance offset by returned.

    Args:
        inventory_id: Optional ID of inventory to filter groups
            (from list_inventories response)
        group_name: Case-insensitive partial group name match on AWX.
        limit: Max rows.
        offset: Rows to skip.
    """
    with get_ansible_client() as client:
        if inventory_id is not None:
            endpoint = f"/api/v2/inventories/{inventory_id}/groups/"
        else:
            endpoint = "/api/v2/groups/"
        return list_resource(
            client, endpoint, limit=limit, offset=offset, name=group_name
        )


@read_tool
def get_group(group_id: int) -> str:
    """Get details for one AWX group.

    Use this when you need group variables, inventory linkage, and related
    hosts before changing membership or metadata. For broad discovery, use
    list_groups first.

    Args:
        group_id: ID of the group (from list_groups response)
    """
    with get_ansible_client() as client:
        return get_resource(client, f"/api/v2/groups/{group_id}/")


@write_tool()
def create_group(
    name: str, inventory_id: int, variables: str = "{}", description: str = ""
) -> str:
    """Create an AWX group inside an inventory.

    Use this to define a logical host collection with shared group variables
    under an inventory. Returns group_id for use with add_host_to_group and
    remove_host_from_group.

    Args:
        name: Name of the group
        inventory_id: ID of the inventory to add the group to
            (from list_inventories response)
        variables: JSON string of group variables
        description: Description of the group
    """
    validate_json_str(variables, "variables")

    with get_ansible_client() as client:
        data = {
            "name": name,
            "inventory": inventory_id,
            "variables": variables,
            "description": description,
        }
        response = client.request("POST", "/api/v2/groups/", data=data)
        return to_json(response)


@write_tool(idempotent=True)
def update_group(
    group_id: int,
    name: str | None = None,
    variables: OptionalJsonText = None,
    description: str | None = None,
) -> str:
    """Update AWX group metadata and variables.

    Use this to modify an existing group's name, description, or variables
    without recreating it. For membership changes, use add_host_to_group or
    remove_host_from_group.

    Args:
        group_id: ID of the group (from list_groups response)
        name: New name for the group
        variables: JSON string of group variables
        description: New description for the group
    """
    if variables is not None:
        validate_json_str(variables, "variables")

    with get_ansible_client() as client:
        data = drop_none(name=name, variables=variables, description=description)
        response = client.request("PATCH", f"/api/v2/groups/{group_id}/", data=data)
        return to_json(response)


@write_tool(destructive=True)
def delete_group(group_id: int) -> str:
    """Delete an AWX group.

    WARNING: This permanently deletes the group and its direct group-level
    variable context for host targeting in AWX. Confirm group identity and
    membership impact with get_group before deletion.

    Args:
        group_id: ID of the group (from list_groups response)
    """
    with get_ansible_client() as client:
        return delete_resource(
            client, f"/api/v2/groups/{group_id}/", message=f"Group {group_id} deleted"
        )


@write_tool(idempotent=True)
def add_host_to_group(group_id: int, host_id: int) -> str:
    """Add an existing inventory host to a group.

    Use host_id from list_hosts and group_id from list_groups. For new hosts use
    create_host.
    """
    with get_ansible_client() as client:
        data = {"id": host_id}
        response = client.request(
            "POST", f"/api/v2/groups/{group_id}/hosts/", data=data
        )
        return to_json(response)


@write_tool(destructive=True)
def remove_host_from_group(group_id: int, host_id: int) -> str:
    """Remove AWX host membership from a group.

    Use this to disassociate a host from a logical group while keeping the host
    itself in the inventory. To remove the host object entirely, use
    delete_host instead.

    Args:
        group_id: ID of the group (from list_groups response)
        host_id: ID of the host (from list_hosts response)
    """
    with get_ansible_client() as client:
        client.request(
            "POST",
            f"/api/v2/groups/{group_id}/hosts/",
            data={"id": host_id, "disassociate": True},
        )
        return to_json(
            {
                "status": "success",
                "message": f"Host {host_id} removed from group {group_id}",
            }
        )
