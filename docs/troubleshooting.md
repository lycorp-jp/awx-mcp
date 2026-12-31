# Troubleshooting

[Setup and configuration](https://github.com/lycorp-jp/awx-mcp#configuration)

## Check a connection

With a build that includes `--check`, run the command in the same environment as the failing client. Supply your credentials through its environment. The command exits after the diagnostic.

```bash
ANSIBLE_BASE_URL=https://awx.example.com/ awx-mcp --check
awx-mcp --check --remote https://awx-mcp.example.com/mcp
```

The direct check verifies AWX ping and the authenticated username and role. Username/password checks use the AWX session login and read the current account without minting a token. The remote check initializes a Streamable HTTP MCP session and, when it recognizes an available read-only list tool, uses one result at most to verify AWX access. A successful MCP session with `AWX authentication unverified` confirms reachability only.

## Investigate a failed job

1. Use `list_jobs(status="failed", limit=5)` to find the regular job ID. For a workflow, use `get_workflow_job(job_id=...)` and `list_workflow_job_nodes(job_id=...)` to find the failed child job.
2. Call `get_job(job_id=...)` and `get_job_events(job_id=..., limit=20)` for the status and task timeline. If more events are available, use `offset + returned` as the next offset.
3. Use `get_job_host_summaries(job_id=...)` for affected hosts and `get_job_stdout(job_id=..., format="txt")` for additional error context. Record the job and event IDs, the first failing task and what evidence is still missing before considering a rerun.

## The process exits on startup

- **Missing AWX URL.** Set `ANSIBLE_BASE_URL` for the local stdio server or the central server. A proxy takes the central MCP URL from `--remote` or `AWX_MCP_REMOTE_URL`.
- **Authentication is required.** Set a personal `ANSIBLE_TOKEN` for a proxy. A local server can also use `ANSIBLE_USERNAME` and `ANSIBLE_PASSWORD` together. For direct central connections, send the caller's token in the `Authorization` header.
- **The client cannot find `uvx`.** Check that the MCP client can find uv in its process environment. If it starts with a different `PATH`, configure the absolute path to `uvx`.

## Connection refused or timeout

Check the endpoint in the failing process. The proxy connects to the central `/mcp` endpoint and the server connects to `ANSIBLE_BASE_URL`. Verify the listener and network path before adjusting `AWX_HTTP_TIMEOUT_READ` for slow AWX requests.

## Invalid MCP client configuration

Use the configuration schema for the specific client. Values in JSON `env` blocks must be strings. Use `"true"` or `"false"` for boolean environment settings.

## 403 Forbidden or a tool is missing

Check the AWX token scope and permissions on the object. A launch needs a Write-scoped token and permission to execute the template. Check the central preset, read-only setting, or custom list if the caller cannot see a tool.

## Diagnostic logs

Set `ANSIBLE_LOG_LEVEL=DEBUG` to inspect a failing request. When sharing diagnostics, omit tokens, sensitive variables, and job data.
