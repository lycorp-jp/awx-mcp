# AWX MCP Server

<!-- mcp-name: io.github.lycorp-jp/awx-mcp -->

Use AWX from an MCP client through a local stdio server or a shared Streamable HTTP server with each caller's AWX permissions.

[![CI](https://github.com/lycorp-jp/awx-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/ci.yml)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/lycorp-jp/awx-mcp/codeql.yml?branch=main&label=CodeQL)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://img.shields.io/github/actions/workflow/status/lycorp-jp/awx-mcp/scorecard.yml?branch=main&label=OpenSSF%20Scorecard)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/scorecard.yml)
[![Release](https://img.shields.io/github/v/release/lycorp-jp/awx-mcp)](https://github.com/lycorp-jp/awx-mcp/releases)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-Apache_2.0-blue)
![MCP Tools](https://img.shields.io/badge/MCP_Tools-145-blue)
![AWX API v2 / 24.6.1 reference](https://img.shields.io/badge/AWX_API_v2-24.6.1_reference-EE0000?logo=redhat&logoColor=white)

[한국어](https://github.com/lycorp-jp/awx-mcp/blob/main/README.ko.md) | [日本語](https://github.com/lycorp-jp/awx-mcp/blob/main/README.ja.md)

## Quick Start

The Quick Start commands use [uv](https://docs.astral.sh/uv/). For a persistent executable, see [uv tool install](#uv-tool-install) or [pip](#pip).

### For Admin (awx-mcp server)

Start the shared server with the normal preset in read mode. It listens on `127.0.0.1:8000` by default.

```bash
ANSIBLE_BASE_URL=https://awx.example.com/ \
  uvx awx-mcp --serve --preset normal --access read
```

Give users the published `/mcp` endpoint. Each request uses the caller's AWX token.

### For User (awx-mcp Client)

Keep your personal AWX token in `ANSIBLE_TOKEN` in the client's environment. Replace the example URL with your admin's endpoint.

- [Codex](#codex) reads the TOML configuration.
- [Claude Code](#claude-code) reads the project `.mcp.json`.

Start your client and ask it to list recent failed AWX jobs.

## Compatibility

| Component | Reference |
|-----------|-----------|
| AWX REST API v2 | [AWX 24.6.1](https://github.com/ansible/awx/releases/tag/24.6.1). Preset routes and permissions were reviewed against this source tag. CI exercises the integration with mock AWX HTTP responses. |
| Python | 3.10 or newer. CI runs 3.10 through 3.13. |
| MCP transport | stdio and Streamable HTTP. Legacy SSE uses `--serve --sse` and `/sse`. |

## Features

| Capability | What it provides |
|------------|------------------|
| 145 MCP tools for AWX REST API v2 | Inspect or manage jobs, inventories, workflows, projects, and other AWX resources. |
| User presets | Choose `normal`, `auditor`, `administrator`, or `custom`. |
| stdio and Streamable HTTP | Run locally or use a shared endpoint. |
| Read-only access | Set `AWX_MCP_READ_ONLY=true` for a read-only server or proxy session. |
| One package for server and client | Use `--serve` for the central server and `--remote` for the client-side stdio proxy. |
| Server usage data | Central mode writes per-user tool usage and HTTP access records as JSONL to stdout. |

## Installation

### For Admin (awx-mcp server)

`uvx awx-mcp` runs the [PyPI](https://pypi.org/project/awx-mcp/) package and may reuse a cached or installed version. Use `uvx awx-mcp@latest --version` to check the latest available release.

To run from the project's Git repository, use this launcher with the same mode flags.

```bash
uvx --from 'git+https://github.com/lycorp-jp/awx-mcp@main' awx-mcp
```

See the [deployment guide](https://github.com/lycorp-jp/awx-mcp/blob/main/docs/deployment.md) for direct HTTP clients, replicas, and server operation. You can also build a local image with `docker build -t awx-mcp:local .`.

#### uv tool install

Install the `awx-mcp` executable with uv and use `uv tool upgrade awx-mcp` when you want to update it.

```bash
uv tool install awx-mcp
awx-mcp --version
```

Set `ANSIBLE_BASE_URL` and run `awx-mcp --serve --preset normal --access read` to start the shared server.

#### pip

Install `awx-mcp` from [PyPI](https://pypi.org/project/awx-mcp/) in a virtual environment on the server or client host.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install awx-mcp
awx-mcp --version
```

With the environment active, set `ANSIBLE_BASE_URL` and run `awx-mcp --serve --preset normal`. On Windows, create the environment with `py -3 -m venv .venv` and use `.\.venv\Scripts\python.exe -m pip install awx-mcp`.

### For User (awx-mcp Client)

The examples use the shared server in read-only mode. For local stdio, set `ANSIBLE_BASE_URL` and replace `--remote <URL>` with `--stdio --preset normal`.

To request the latest available release each time the client launches, use `awx-mcp@latest` as the first argument to `uvx`.

With [uv tool install](#uv-tool-install) or [pip](#pip), replace the `uvx awx-mcp` launcher with the absolute path to the installed executable. `uv tool dir --bin` shows the directory for uv tools. A pip virtual environment places the executable under `.venv/bin/` on macOS and Linux or `.venv\Scripts\` on Windows. Keep `--remote <URL> --read-only` and the client’s `ANSIBLE_TOKEN` setting.

<a name="codex"></a>

<details open>
<summary>Codex</summary>

`~/.codex/config.toml`

```toml
[mcp_servers.awx]
command = "uvx"
args = ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"]
env_vars = ["ANSIBLE_TOKEN"]
```

</details>

<a name="claude-code"></a>

<details>
<summary>Claude Code</summary>

`.mcp.json`

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>GitHub Copilot</summary>

`~/.copilot/mcp-config.json`

```json
{
  "mcpServers": {
    "awx": {
      "type": "stdio",
      "tools": ["*"],
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>OpenCode</summary>

`opencode.jsonc`

```json
{
  "mcp": {
    "servers": {
      "awx": {
        "type": "local",
        "command": ["uvx", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
        "environment": {"ANSIBLE_TOKEN": "{env:ANSIBLE_TOKEN}"}
      }
    }
  }
}
```

</details>

<details>
<summary>Cline</summary>

`cline_mcp_settings.json`

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${env:ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>Cursor</summary>

`.cursor/mcp.json`

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${env:ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>agy cli (Gemini)</summary>

Run `agy` from the environment where you set `ANSIBLE_TOKEN`.

```bash
agy mcp add awx -- uvx awx-mcp \
  --remote https://awx-mcp.example.com/mcp --read-only
```

</details>

## Configuration

Set environment variables on the process that uses them. Add a personal token in AWX under **User Profile** > **Tokens** > **Add**. Read scope is suitable for inspection. Writes require Write scope and the relevant AWX permissions.

| Settings | Description | Example |
|----------|-------------|---------|
| `ANSIBLE_BASE_URL` (required) | AWX base URL for local and central servers. | `https://awx.example.com/`<ul><li><code>https://awx.example.com/</code> for an HTTPS URL.</li><li><code>http://127.0.0.1:8052/</code> for a local HTTP instance.</li><li><code>awx.example.com</code> expands to an HTTPS URL.</li></ul> |
| `ANSIBLE_TOKEN` (required for proxy) | Personal AWX API token for the proxy or local authentication. | `your-awx-token`<ul><li>Read scope for queries.</li><li>Write scope for writes allowed by AWX permissions.</li></ul> |
| `ANSIBLE_USERNAME` (required for local password auth) | AWX username for local password authentication. | `awx-operator`<ul><li>An AWX account name paired with <code>ANSIBLE_PASSWORD</code>.</li></ul> |
| `ANSIBLE_PASSWORD` (required for local password auth) | AWX account password for local authentication. | `your-awx-password`<ul><li>The password for the account in <code>ANSIBLE_USERNAME</code>.</li></ul> |
| `AWX_MCP_REMOTE_URL` (required for proxy if `--remote` is omitted) | Streamable HTTP endpoint that the proxy connects to. | `https://awx-mcp.example.com/mcp`<ul><li><code>https://awx-mcp.example.com/mcp</code> for a shared server.</li><li><code>http://127.0.0.1:8000/mcp</code> for a local server.</li></ul> |
| `AWX_MCP_PRESET` (optional) | Selects the AWX role or custom tool catalog. | `normal`<ul><li><code>normal</code> for day-to-day operations.</li><li><code>auditor</code> for system-wide, read-only auditing.</li><li><code>administrator</code> for system administration.</li><li><code>custom</code> for individually selected tools.</li></ul> |
| `AWX_MCP_ACCESS` (optional) | Sets the access mode for a preset. | `read`<ul><li><code>read</code> is the preset default and the only mode for <code>auditor</code>.</li><li><code>write</code> includes allowed writes for <code>normal</code>, <code>custom</code>, and <code>administrator</code>.</li></ul> |
| `AWX_MCP_TOOLS` (required for `custom` if `--tools` is omitted) | Selects individual tools for the custom preset as comma-separated names. | `list_jobs,get_job,get_job_events,get_job_stdout`<details><summary>Tool names</summary><ul><li><strong>Read</strong> <ul><li><code>groups</code>: <code>get_group</code>, <code>list_groups</code></li><li><code>hosts</code>: <code>get_host</code>, <code>list_hosts</code></li><li><code>inventories</code>: <code>get_inventory</code>, <code>list_inventories</code></li><li><code>job_templates</code>: <code>get_job_template</code>, <code>get_job_template_survey</code>, <code>list_job_templates</code></li><li><code>jobs</code>: <code>get_job</code>, <code>get_job_events</code>, <code>get_job_host_summaries</code>, <code>get_job_stdout</code>, <code>list_jobs</code></li><li><code>projects</code>: <code>get_project</code>, <code>list_project_playbooks</code>, <code>list_projects</code></li><li><code>schedules</code>: <code>get_schedule</code>, <code>list_schedules</code></li><li><code>system</code>: <code>get_ansible_version</code></li><li><code>workflow_jobs</code>: <code>get_workflow_approval</code>, <code>get_workflow_job</code>, <code>list_workflow_approvals</code>, <code>list_workflow_job_nodes</code>, <code>list_workflow_jobs</code></li><li><code>workflow_templates</code>: <code>get_workflow_template</code>, <code>get_workflow_template_node</code>, <code>get_workflow_template_survey</code>, <code>list_workflow_template_nodes</code>, <code>list_workflow_templates</code></li></ul></li><li><strong>Write</strong> <ul><li><code>job_templates</code>: <code>launch_job</code></li><li><code>jobs</code>: <code>cancel_job</code>, <code>relaunch_job</code></li><li><code>workflow_jobs</code>: <code>cancel_workflow_job</code>, <code>relaunch_workflow_job</code></li><li><code>workflow_templates</code>: <code>launch_workflow</code></li></ul></li></ul></details> |
| `AWX_MCP_TOOLSETS` (optional) | Limits the modules registered by a local or central server. | `jobs,job_templates`<details><summary>Module names</summary><ul><li><code>all</code> (default)</li><li><code>ad_hoc</code></li><li><code>credentials</code></li><li><code>execution_environments</code></li><li><code>groups</code></li><li><code>hosts</code></li><li><code>instances</code></li><li><code>inventories</code></li><li><code>job_templates</code></li><li><code>jobs</code></li><li><code>labels</code></li><li><code>notifications</code></li><li><code>organizations</code></li><li><code>projects</code></li><li><code>rbac</code></li><li><code>schedules</code></li><li><code>system</code></li><li><code>teams</code></li><li><code>users</code></li><li><code>workflow_jobs</code></li><li><code>workflow_templates</code></li></ul></details> |
| `AWX_MCP_READ_ONLY` (optional) | Removes server write tools or restricts the caller’s proxy session. | `true`<ul><li><code>true</code>, <code>1</code>, <code>yes</code>, <code>on</code> enable read-only access.</li><li><code>false</code>, <code>0</code>, <code>no</code>, <code>off</code>, or an empty value, follow the selected preset and server permissions. The default is <code>false</code>.</li></ul> |
| `AWX_MCP_ALLOWED_JOB_TEMPLATE_IDS` (optional) | Limits regular job launches and relaunches to these templates on the local or central server. | `12,48`<ul><li>Comma-separated positive template IDs.</li><li>Leave unset for AWX permissions alone.</li></ul> |
| `AWX_MCP_HOST` (optional) | Bind address for the central server. | `127.0.0.1`<ul><li><code>127.0.0.1</code> is the default IPv4 loopback address.</li><li><code>::1</code> for IPv6 loopback.</li><li>An IP address or host name that can bind on the server.</li></ul> |
| `AWX_MCP_PORT` (optional) | Listen port for the central server. | `8000`<ul><li><code>8000</code> is the default.</li><li>Any integer from <code>1</code> to <code>65535</code>, such as <code>8443</code>.</li></ul> |
| `AWX_MCP_STATELESS_HTTP` (optional) | Enables stateless Streamable HTTP on the central server. | `false`<ul><li><code>true</code>, <code>1</code>, <code>yes</code>, <code>on</code> use stateless HTTP.</li><li><code>false</code>, <code>0</code>, <code>no</code>, <code>off</code>, or an empty value, use stateful HTTP. The default is <code>false</code>.</li></ul> |
| `AWX_HTTP_TIMEOUT_READ` (optional) | Read timeout in seconds for AWX HTTP responses. | `90`<ul><li><code>90</code> seconds is the default.</li><li>Any positive integer, such as <code>30</code> or <code>120</code>.</li></ul> |
| `ANSIBLE_LOG_LEVEL` (optional) | Controls diagnostic log verbosity. | `INFO`<ul><li><code>NOTSET</code></li><li><code>DEBUG</code></li><li><code>INFO</code> (default)</li><li><code>WARNING</code> or <code>WARN</code></li><li><code>ERROR</code></li><li><code>CRITICAL</code> or <code>FATAL</code></li></ul> |
| `AWX_MCP_USAGE_LOG_FILE` (optional) | Adds a JSONL file for tool usage records. | `/var/log/awx-mcp/usage.jsonl`<ul><li>A writable absolute path or a relative path such as <code>./usage.jsonl</code>.</li></ul> |
| `AWX_MCP_USAGE_USER` (optional) | Labels tool usage records in the local proxy log. | `operator`<ul><li>Any label, such as <code>on-call</code>. The default is <code>local</code>.</li></ul> |
| `AWX_MCP_ACCESS_LOG_FILE` (optional) | Adds a JSONL file for central server HTTP access logs. | `/var/log/awx-mcp/access.jsonl`<ul><li>A writable absolute path or a relative path such as <code>./access.jsonl</code>.</li></ul> |
| `AWX_MCP_SERVER_LOG_FILE` (optional) | Adds a diagnostic log file. | `/var/log/awx-mcp/server.log`<ul><li>A writable absolute path or a relative path such as <code>./server.log</code>.</li></ul> |
| `AWX_MCP_SERVER_LOG_FORMAT` (optional) | Sets the diagnostic log file format. | `json`<ul><li><code>plain</code> is the default text format.</li><li><code>json</code> for structured log records.</li></ul> |
| `AWX_MCP_LOG_BACKUP_COUNT` (optional) | Sets how many daily rotated log files to retain. | `7`<ul><li><code>7</code> is the default.</li><li><code>0</code> keeps all rotated files.</li><li>A positive integer, such as <code>14</code>, limits the number of files kept.</li></ul> |

## TLS

- **Inbound to the central server.** Protect each caller's token with an authenticating TLS reverse proxy or set `AWX_MCP_TLS_ENABLE` to `true` for in-process TLS. Set `AWX_MCP_TLS_CERT` and `AWX_MCP_TLS_KEY` to the PEM paths. Use `AWX_MCP_TLS_KEY_PASSWORD` for an encrypted key.
- **Outbound from the server or proxy.** `ANSIBLE_SSL_VERIFY` defaults to `true`. For a private CA or certificate verification error, point `ANSIBLE_CA_BUNDLE` to the CA's PEM file. The server verifies AWX and the proxy verifies the central endpoint.

## Credential Management (opt-in)

The default catalog registers 141 tools. Set `AWX_MCP_ENABLE_CREDENTIAL_MANAGEMENT` to `true` to enable `create_credential`, `update_credential`, `create_user`, and `update_user` where the tool selection and AWX role allow them.

These tools collect sensitive inputs through Form-mode elicitation. Inputs can reach the client or its logs. Use the opt-in only in a trusted, isolated local deployment. [Security policy](https://github.com/lycorp-jp/awx-mcp/blob/main/SECURITY.md)

<details>
<summary>Tool counts by module</summary>

<!-- TOOLSET_SUMMARY:BEGIN -->
<!-- Generated by scripts/gen_tool_docs.py. Do not edit by hand. -->

| Toolset | Default tools | With credential opt-in |
|---------|---------------|------------------------|
| `ad_hoc` | 3 | 3 |
| `credentials` | 5 | 7 |
| `execution_environments` | 5 | 5 |
| `groups` | 7 | 7 |
| `hosts` | 5 | 5 |
| `instances` | 4 | 4 |
| `inventories` | 14 | 14 |
| `job_templates` | 13 | 13 |
| `jobs` | 7 | 7 |
| `labels` | 2 | 2 |
| `notifications` | 3 | 3 |
| `organizations` | 5 | 5 |
| `projects` | 11 | 11 |
| `rbac` | 7 | 7 |
| `schedules` | 5 | 5 |
| `system` | 9 | 9 |
| `teams` | 5 | 5 |
| `users` | 3 | 5 |
| `workflow_jobs` | 11 | 11 |
| `workflow_templates` | 17 | 17 |
<!-- TOOLSET_SUMMARY:END -->

</details>

## Preset

Use `--preset` on a local or central server. Presets default to `--access read`. Set `--access write` on the server when the preset supports it and the caller's AWX permissions allow the operation.

| Preset | Access | Scope |
|--------|--------|-------|
| `normal` | Read, write | Routine job, workflow, inventory, and project reads. Write access adds launch, cancel, and relaunch for existing templates and jobs. |
| `auditor` | Read | Audit and system reads for an AWX system auditor or administrator. |
| `administrator` | Read, write | Controller administration for an AWX system administrator. |
| `custom` | Read, write | Individual tools selected from the normal catalog. The central server's catalog and access limits apply to proxy connections. |

### custom

Select `custom` and set `AWX_MCP_TOOLS` or `--tools` to the comma-separated names of the tools you want to enable. This selection covers job lookup, events, and stdout.

`list_jobs,get_job,get_job_events,get_job_stdout`

## Usage Examples

### normal

The launch example requires write mode and Execute permission on the job template.

```text
### Example 1
Check the status of job 42, show its first five failed events, and fetch the last 30 lines of stdout. If the stdout endpoint returns 404, use Job Events and label that output as partial.

### Example 2
Find the Daily Inventory Check job template I can execute. Show me the template and its launch inputs. After I confirm, launch it and report the job ID.
```

### auditor

```text
### Example 1
Review the 20 most recent inventory changes in the AWX activity stream. Show who made each change and when.

### Example 2
Summarize the controller-wide job and inventory counts from the AWX dashboard.
```

### administrator

These examples require a system administrator account and write mode.

```text
### Example 1
Check whether the Platform Sandbox organization already exists. If it is missing, show me the proposed settings and create it after I confirm.

### Example 2
Check for an existing Shared Automation execution environment. After I confirm, register registry.example.com/awx/ee:1.1.0 as a global execution environment and report its ID.
```

## Resources and runbook prompts

Discover read-only resource templates with `resources/templates/list`. Use `prompts/list` to find the failed-job triage, pre-change inventory, and project sync runbooks. A custom proxy exposes its selected tools.

## Tools

The preset, toolset, and AWX permissions determine which tools a caller can use.

<details>
<summary><strong>Show all 145 tools</strong></summary>

<!-- TOOL_TABLES:BEGIN -->
<!-- Generated by scripts/gen_tool_docs.py. Do not edit by hand. -->

### `ad_hoc` (3 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_ad_hoc_command` | Write | Cancel a running AWX ad hoc command. |
| `get_ad_hoc_command` | Read | Get details for one AWX ad hoc command. |
| `run_ad_hoc_command` | Write | Run an AWX ad hoc command. |

### `credentials` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `copy_credential` | Write | Copy an AWX credential. |
| `create_credential` | Write | Create an AWX credential. |
| `delete_credential` | Write | Delete an AWX credential. |
| `get_credential` | Read | Inspect credential metadata and input structure before assignment or updates. |
| `list_credential_types` | Read | List AWX credential types. |
| `list_credentials` | Read | List AWX credentials. |
| `update_credential` | Write | Update AWX credential metadata or inputs. |

### `execution_environments` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_execution_environment` | Write | Create an AWX execution environment. |
| `delete_execution_environment` | Write | Delete an AWX execution environment. |
| `get_execution_environment` | Read | Get details for one AWX execution environment. |
| `list_execution_environments` | Read | List AWX execution environments. |
| `update_execution_environment` | Write | Update an AWX execution environment. |

### `groups` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `add_host_to_group` | Write | Add an existing inventory host to a group. |
| `create_group` | Write | Create an AWX group inside an inventory. |
| `delete_group` | Write | Delete an AWX group. |
| `get_group` | Read | Get details for one AWX group. |
| `list_groups` | Read | List AWX inventory groups. |
| `remove_host_from_group` | Write | Remove AWX host membership from a group. |
| `update_group` | Write | Update AWX group metadata and variables. |

### `hosts` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_host` | Write | Create a machine record by name or IP in an inventory. |
| `delete_host` | Write | Permanently delete the AWX host record and detach all group memberships. |
| `get_host` | Read | Inspect host variables, inventory and state before changes. |
| `list_hosts` | Read | List AWX hosts. |
| `update_host` | Write | Update AWX host metadata and variables. |

### `instances` (4 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_instance` | Read | Get details for one AWX cluster instance. |
| `get_instance_group` | Read | Get details for one AWX instance group. |
| `list_instance_groups` | Read | List AWX instance groups. |
| `list_instances` | Read | List AWX cluster instances. |

### `inventories` (14 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_inventory_update` | Write | Cancel a running AWX inventory update. |
| `create_inventory` | Write | Create an AWX inventory in an organization. |
| `create_inventory_source` | Write | Create an AWX inventory source for dynamic host sync. |
| `delete_inventory` | Write | Delete an AWX inventory. |
| `delete_inventory_source` | Write | Delete an AWX inventory source. |
| `get_inventory` | Read | Read inventory metadata, variables and related URLs before changes. |
| `get_inventory_source` | Read | Get details for one AWX inventory source. |
| `get_inventory_update` | Read | Get details for one AWX inventory update. |
| `list_inventories` | Read | List AWX inventories. |
| `list_inventory_sources` | Read | List AWX inventory sources. |
| `list_inventory_updates` | Read | List AWX inventory source sync history. |
| `sync_inventory_source` | Write | Start an AWX inventory source sync. |
| `update_inventory` | Write | Update AWX inventory metadata. |
| `update_inventory_source` | Write | Update an existing AWX inventory source. |

### `job_templates` (13 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `associate_credential_with_template` | Write | Associate a credential with an AWX job template. |
| `copy_job_template` | Write | Create a copy of an AWX job template. |
| `create_job_template` | Write | Create an AWX job template for single playbook execution. |
| `delete_job_template` | Write | Delete an AWX job template. |
| `delete_job_template_survey` | Write | Delete the survey spec from an AWX job template. |
| `disassociate_credential_from_template` | Write | Disassociate a credential from an AWX job template. |
| `get_job_template` | Read | Inspect playbook, inventory and launch settings before launch_job. |
| `get_job_template_survey` | Read | Get the survey spec for an AWX job template. |
| `launch_job` | Write | Launch a single AWX playbook execution from a job template. |
| `list_job_templates` | Read | List AWX job templates for single playbook executions. |
| `list_template_credentials` | Read | List credentials attached to an AWX job template. |
| `set_job_template_survey` | Write | Set the survey spec for an AWX job template. |
| `update_job_template` | Write | Update an existing AWX job template. |

### `jobs` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_job` | Write | Stop a running playbook job. |
| `get_job` | Read | Track a playbook run by job_id from list_jobs, launch_job or relaunch_job. |
| `get_job_events` | Read | Read task history for a regular job. |
| `get_job_host_summaries` | Read | Read per-host successes, changes and failures for a regular job. |
| `get_job_stdout` | Read | Read rendered output of a regular playbook job. |
| `list_jobs` | Read | List regular playbook runs, newest first. |
| `relaunch_job` | Write | Relaunch a completed or failed AWX regular playbook job. |

### `labels` (2 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_label` | Write | Create an AWX label in an organization. |
| `list_labels` | Read | List AWX labels. |

### `notifications` (3 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_notification_template` | Read | Get details for one AWX notification template. |
| `list_notification_templates` | Read | List AWX notification templates. |
| `test_notification_template` | Write | Send a test event through an AWX notification template. |

### `organizations` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_organization` | Write | Create an AWX organization. |
| `delete_organization` | Write | Delete an AWX organization. |
| `get_organization` | Read | Get details for one AWX organization. |
| `list_organizations` | Read | List AWX organizations. |
| `update_organization` | Write | Update an AWX organization. |

### `projects` (11 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_project_update` | Write | Cancel a running AWX project update. |
| `create_project` | Write | Create an AWX project for playbook content. |
| `delete_project` | Write | Delete an AWX project. |
| `get_project` | Read | Inspect SCM settings, organization and update status. |
| `get_project_update` | Read | Get details for one AWX project update. |
| `get_project_update_stdout` | Read | Get AWX stdout logs for a project update. |
| `list_project_playbooks` | Read | List AWX playbooks discovered in a project. |
| `list_project_updates` | Read | List AWX project SCM sync history. |
| `list_projects` | Read | List AWX projects. |
| `sync_project` | Write | Start an AWX project SCM sync. |
| `update_project` | Write | Update AWX project metadata and SCM settings. |

### `rbac` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_role` | Read | Get details for one AWX RBAC role. |
| `grant_role_to_team` | Write | Grant an AWX role to a team. |
| `grant_role_to_user` | Write | Grant an AWX role to a user. |
| `list_object_roles` | Read | List AWX RBAC roles for one specific resource. |
| `list_roles` | Read | List all AWX RBAC roles. |
| `revoke_role_from_team` | Write | Revoke an AWX role from a team. |
| `revoke_role_from_user` | Write | Revoke an AWX role from a user. |

### `schedules` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_schedule` | Write | Create an AWX schedule for recurring launches. |
| `delete_schedule` | Write | Delete an AWX schedule. |
| `get_schedule` | Read | Get details for one AWX schedule. |
| `list_schedules` | Read | List AWX schedules, optionally filtered by template. |
| `update_schedule` | Write | Update an AWX schedule. |

### `system` (9 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_ansible_version` | Read | Get AWX/Ansible controller version and health information. |
| `get_config` | Read | Get AWX instance configuration metadata. |
| `get_dashboard_stats` | Read | Get AWX dashboard summary statistics. |
| `get_system_job` | Read | Track maintenance status, result and timing by job_id. |
| `get_system_job_template` | Read | Get details for a specific AWX system job template. |
| `launch_system_job` | Write | Launch an AWX maintenance system job from a system job template. |
| `list_activity_stream` | Read | List AWX activity stream audit entries. |
| `list_system_job_templates` | Read | List AWX system job templates for maintenance operations. |
| `list_system_jobs` | Read | List AWX system job executions. |

### `teams` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_team` | Write | Create an AWX team within an organization. |
| `delete_team` | Write | Delete an AWX team. |
| `get_team` | Read | Get details for one AWX team. |
| `list_teams` | Read | List AWX teams, optionally scoped to an organization. |
| `update_team` | Write | Update an AWX team. |

### `users` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_user` | Write | Create an AWX user account. |
| `delete_user` | Write | Delete an AWX user account. |
| `get_user` | Read | Get details for one AWX user. |
| `list_users` | Read | List AWX users. |
| `update_user` | Write | Update an AWX user account. |

### `workflow_jobs` (11 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `approve_workflow` | Write | Approve a pending AWX workflow approval request. |
| `cancel_workflow_job` | Write | Cancel a running AWX workflow orchestration run. |
| `deny_workflow` | Write | Deny a pending AWX workflow approval request. |
| `get_workflow_approval` | Read | Get details for a specific AWX workflow approval request. |
| `get_workflow_approval_template` | Read | Get a workflow job template node by ID (may or may not be an approval node). |
| `get_workflow_job` | Read | Track workflow status and node progress by job_id. |
| `list_workflow_approval_templates` | Read | List AWX workflow approval template nodes. |
| `list_workflow_approvals` | Read | List AWX workflow approval requests, optionally filtered by status. |
| `list_workflow_job_nodes` | Read | List node outcomes for an executed AWX workflow job. |
| `list_workflow_jobs` | Read | List AWX workflow orchestration runs, optionally filtered by status. |
| `relaunch_workflow_job` | Write | Relaunch a completed or failed AWX workflow orchestration run. |

### `workflow_templates` (17 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `add_workflow_node_always_link` | Write | Add an AWX workflow always-run edge between template nodes. |
| `add_workflow_node_failure_link` | Write | Add an AWX workflow failure edge between template nodes. |
| `add_workflow_node_success_link` | Write | Add an AWX workflow success edge between template nodes. |
| `copy_workflow_template` | Write | Create a copy of an AWX workflow template. |
| `create_workflow_template` | Write | Create an AWX workflow template for multi-step orchestration. |
| `create_workflow_template_node` | Write | Create a node in an AWX workflow template. |
| `delete_workflow_template` | Write | Delete an AWX workflow template. |
| `delete_workflow_template_node` | Write | Delete an AWX workflow template node. |
| `delete_workflow_template_survey` | Write | Delete the survey spec from an AWX workflow template. |
| `get_workflow_template` | Read | Inspect orchestration and readiness before launch_workflow. |
| `get_workflow_template_node` | Read | Get details for a specific AWX workflow template node. |
| `get_workflow_template_survey` | Read | Get the survey spec for an AWX workflow template. |
| `launch_workflow` | Write | Launch an AWX multi-step workflow from a workflow template. |
| `list_workflow_template_nodes` | Read | List nodes defined in an AWX workflow template. |
| `list_workflow_templates` | Read | List AWX workflow templates for multi-step orchestration. |
| `set_workflow_template_survey` | Write | Set the survey spec for an AWX workflow template. |
| `update_workflow_template` | Write | Update an existing AWX workflow template. |
<!-- TOOL_TABLES:END -->

</details>

## Troubleshooting

[Troubleshooting guide](https://github.com/lycorp-jp/awx-mcp/blob/main/docs/troubleshooting.md)

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](https://github.com/lycorp-jp/awx-mcp/blob/main/CONTRIBUTING.md) for guidelines on how to submit issues, propose changes, and open pull requests.

## Code of Conduct

This project follows the [Code of Conduct](https://github.com/lycorp-jp/awx-mcp/blob/main/CODE_OF_CONDUCT.md). By participating you agree to abide by its terms.

## Changelog

See [CHANGELOG.md](https://github.com/lycorp-jp/awx-mcp/blob/main/CHANGELOG.md) for a history of notable changes.

## Security Policy

For vulnerability disclosure, the threat model, and security history, see [SECURITY.md](https://github.com/lycorp-jp/awx-mcp/blob/main/SECURITY.md).

---

## Star History

<a href="https://www.star-history.com/?repos=lycorp-jp%2Fawx-mcp&amp;type=date&amp;legend=top-left">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=lycorp-jp/awx-mcp&amp;type=Date&amp;legend=top-left&amp;theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=lycorp-jp/awx-mcp&amp;type=Date&amp;legend=top-left" />
    <img alt="Star History chart for lycorp-jp/awx-mcp" src="https://api.star-history.com/svg?repos=lycorp-jp/awx-mcp&amp;type=Date&amp;legend=top-left" />
  </picture>
</a>

---

## License

Apache License 2.0. See [LICENSE](https://github.com/lycorp-jp/awx-mcp/blob/main/LICENSE) for details.
