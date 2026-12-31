# Troubleshooting

[Setup and configuration](https://github.com/lycorp-jp/awx-mcp#configuration)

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
