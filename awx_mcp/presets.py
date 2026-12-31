# SPDX-License-Identifier: Apache-2.0
"""Tool catalogs reviewed against the AWX 24.6.1 URL and permission classes."""

PRESET_NAMES = ("normal", "custom", "auditor", "administrator")
ACCESS_MODES = ("read", "write")

NORMAL_WRITE_TOOLS = frozenset(
    {
        "launch_job",
        "cancel_job",
        "relaunch_job",
        "launch_workflow",
        "cancel_workflow_job",
        "relaunch_workflow_job",
    }
)

# Explicit allowlist: newly registered tools require an AWX API review before
# they appear in any preset. See docs/deployment.md#awx-role-presets.
_AWX_24_6_1_TOOLS = frozenset(
    """
    cancel_ad_hoc_command get_ad_hoc_command run_ad_hoc_command

    copy_credential create_credential delete_credential get_credential
    list_credential_types list_credentials update_credential

    create_execution_environment delete_execution_environment
    get_execution_environment list_execution_environments
    update_execution_environment

    add_host_to_group create_group delete_group get_group list_groups
    remove_host_from_group update_group

    create_host delete_host get_host list_hosts update_host

    get_instance get_instance_group list_instance_groups list_instances

    cancel_inventory_update create_inventory create_inventory_source delete_inventory
    delete_inventory_source get_inventory get_inventory_source get_inventory_update
    list_inventories list_inventory_sources list_inventory_updates
    sync_inventory_source update_inventory update_inventory_source

    associate_credential_with_template copy_job_template create_job_template
    delete_job_template delete_job_template_survey
    disassociate_credential_from_template get_job_template get_job_template_survey
    launch_job list_job_templates list_template_credentials set_job_template_survey
    update_job_template

    cancel_job get_job get_job_events get_job_host_summaries
    get_job_stdout list_jobs relaunch_job

    create_label list_labels

    get_notification_template list_notification_templates test_notification_template

    create_organization delete_organization get_organization list_organizations
    update_organization

    cancel_project_update create_project delete_project get_project
    get_project_update get_project_update_stdout list_project_playbooks
    list_project_updates list_projects sync_project update_project

    get_role grant_role_to_team grant_role_to_user list_object_roles list_roles
    revoke_role_from_team revoke_role_from_user

    create_schedule delete_schedule get_schedule list_schedules update_schedule

    get_ansible_version get_config get_dashboard_stats get_system_job
    get_system_job_template launch_system_job list_activity_stream
    list_system_job_templates list_system_jobs

    create_team delete_team get_team list_teams update_team

    create_user delete_user get_user list_users update_user

    approve_workflow cancel_workflow_job deny_workflow get_workflow_approval
    get_workflow_approval_template get_workflow_job list_workflow_approval_templates
    list_workflow_approvals list_workflow_job_nodes list_workflow_jobs
    relaunch_workflow_job

    add_workflow_node_always_link add_workflow_node_failure_link
    add_workflow_node_success_link copy_workflow_template create_workflow_template
    create_workflow_template_node delete_workflow_template
    delete_workflow_template_node delete_workflow_template_survey
    get_workflow_template get_workflow_template_node get_workflow_template_survey
    launch_workflow list_workflow_template_nodes list_workflow_templates
    set_workflow_template_survey update_workflow_template
    """.split()
)

# Day-to-day reads and launches of existing templates. AWX checks the
# authenticated account's object-specific read, execute and cancel permissions.
_NORMAL_TOOLS = (
    frozenset(
        """
    list_jobs get_job get_job_events get_job_stdout
    get_job_host_summaries
    list_workflow_jobs get_workflow_job list_workflow_job_nodes
    list_workflow_approvals get_workflow_approval
    list_job_templates get_job_template get_job_template_survey
    list_workflow_templates get_workflow_template get_workflow_template_survey
    list_workflow_template_nodes get_workflow_template_node
    list_inventories get_inventory list_hosts get_host list_groups get_group
    list_projects get_project list_project_playbooks
    list_schedules get_schedule get_ansible_version
    """.split()
    )
    | NORMAL_WRITE_TOOLS
)


def allows_tool(preset: str | None, name: str) -> bool:
    """Check the preset catalog before applying read-only and opt-in gates."""
    if preset is None:
        return True
    if name not in _AWX_24_6_1_TOOLS:
        return False
    if preset in ("normal", "custom"):
        return name in _NORMAL_TOOLS
    return preset in ("auditor", "administrator")
