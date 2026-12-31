# Deployment guide

[README](../README.md) | [English](deployment.md) | [한국어](deployment.ko.md) | [日本語](deployment.ja.md)

Use stdio for local clients and Streamable HTTP for new remote deployments. SSE is retained as a legacy compatibility transport (`--serve --sse`, `/sse`).

## Deployment modes

Local stdio supports either a personal API token or username/password. The central server accepts each caller’s personal token. The proxy forwards a personal token only.

### 1. Local (default)

Each user runs a local stdio server that talks to AWX with their own token.

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/lycorp-jp/awx-mcp", "awx-mcp"],
      "env": {
        "ANSIBLE_BASE_URL": "https://awx.example.com/",
        "ANSIBLE_TOKEN": "your_api_token"
      }
    }
  }
}
```

Set `AWX_MCP_USAGE_LOG_FILE` to also record your own tool calls locally.

### 2. Central server - admin (`--serve`)

An admin runs **one** shared server. It holds no AWX credential; each request is authenticated with the **caller's own token**, and every tool call is attributed to that caller in the usage log. TLS is strongly recommended because caller tokens travel in a request header.

```bash
export ANSIBLE_BASE_URL=https://awx.example.com/
export AWX_MCP_USAGE_LOG_FILE=/var/log/awx-mcp/usage.jsonl   # per-user attribution
export AWX_MCP_TLS_ENABLE=true
export AWX_MCP_TLS_CERT=/etc/awx-mcp/cert.pem
export AWX_MCP_TLS_KEY=/etc/awx-mcp/key.pem
uvx --from git+https://github.com/lycorp-jp/awx-mcp awx-mcp --serve --host 127.0.0.1 --port 8443        # add --sse for the sse transport
```

The command above binds to `127.0.0.1` and accepts connections only from the same host. For remote users, place a TLS reverse proxy on that host and forward each caller's `Authorization` header unchanged.

`ANSIBLE_TOKEN` / `ANSIBLE_USERNAME` / `ANSIBLE_PASSWORD` are ignored in `--serve` mode (a warning is logged if set) - the server has no identity of its own.

### 3. Central server - user (`--remote`)

Each user runs a stdio **proxy** that relays to the central server, injecting their own token as an `Authorization: Bearer` header. No local server is started; the central server must be running.

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/lycorp-jp/awx-mcp",
               "awx-mcp", "--remote", "https://awx-mcp.example.com:8443/mcp"],
      "env": { "ANSIBLE_TOKEN": "your_api_token" }
    }
  }
}
```

`ANSIBLE_BASE_URL` is not needed (the central server reaches AWX). Proxy mode is **personal-access-token only** - `ANSIBLE_USERNAME`/`PASSWORD` cannot be forwarded as a Bearer header. `ANSIBLE_SSL_VERIFY`/`ANSIBLE_CA_BUNDLE` here verify the connection to the **central server**, not to AWX. Set `AWX_MCP_USAGE_LOG_FILE` (and optionally `AWX_MCP_USAGE_USER`) to also keep a local usage log.

> MCP clients that support `${VAR}` expansion in a `headers` block may connect to the central server directly, without the proxy: `{ "type": "streamable-http", "url": "https://awx-mcp.example.com:8443/mcp", "headers": { "Authorization": "Bearer ${AWX_TOKEN}" } }`.

### Connecting to a central server

When an admin runs a central `awx-mcp --serve` instance, users connect in one of two ways. Both send the user's own AWX token; the recommended proxy path keeps the token in an env var and works with any MCP client.

**Proxy (recommended)** - a local stdio process; token stays in `ANSIBLE_TOKEN`:

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/lycorp-jp/awx-mcp",
               "awx-mcp", "--remote", "https://awx-mcp.example.com:8443/mcp"],
      "env": { "ANSIBLE_TOKEN": "your_api_token" }
    }
  }
}
```

**Direct HTTP** - for MCP clients that expand `${VAR}` in a `headers` block (no local process):

```json
{
  "mcpServers": {
    "awx": {
      "type": "streamable-http",
      "url": "https://awx-mcp.example.com:8443/mcp",
      "headers": { "Authorization": "Bearer ${AWX_TOKEN}" }
    }
  }
}
```

For the sse transport (`awx-mcp --serve --sse`), use `"type": "sse"` and the `/sse` endpoint.

> **Security (IMPORTANT):** In `--serve` mode each request is authenticated by the caller's own AWX token, and AWX RBAC applies per user. Because that token travels in a request header, protect the transport: enable in-process TLS (`AWX_MCP_TLS_ENABLE`) or front the server with an authenticating TLS reverse proxy, and restrict port access with a firewall. The server binds to `127.0.0.1` by default and logs a warning on a non-local bind without TLS.

## Multiple AWX environments

Give each central server a separate name in the MCP client configuration. The following example uses Claude Code’s `.mcp.json`. Set `AWX_STAGING_TOKEN` and `AWX_PRODUCTION_TOKEN` in the client's environment before it starts. Each endpoint connects to its own AWX instance.

```json
{
  "mcpServers": {
    "awx-staging": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://mcp-staging.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${AWX_STAGING_TOKEN}"}
    },
    "awx-production": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://mcp-production.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${AWX_PRODUCTION_TOKEN}"}
    }
  }
}
```

## Central deployment examples

These examples keep the listener behind a TLS reverse proxy that forwards `/mcp` and preserves each caller’s `Authorization` header. Protect and restrict the proxy-to-server path as well. Use the appropriate CA bundle for private certificates.

### Docker Compose

Save this as `compose.yaml` at the source root and run `docker compose up -d --build`. A reverse proxy on the same host can reach port 8000 over loopback.

```yaml
services:
  awx-mcp:
    build: .
    environment:
      ANSIBLE_BASE_URL: https://awx.example.com/
      AWX_MCP_READ_ONLY: "true"
    ports:
      - "127.0.0.1:8000:8000"
```

### Kubernetes

Build the repository’s `Dockerfile` and push the image to a registry accessible to your cluster. Replace the image and AWX URL before applying the manifest. Expose the ClusterIP Service only to the trusted TLS proxy. The TCP readiness probe checks the listener. Run the connection check separately from a client to verify AWX access.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: awx-mcp
spec:
  replicas: 2
  selector:
    matchLabels:
      app: awx-mcp
  template:
    metadata:
      labels:
        app: awx-mcp
    spec:
      containers:
        - name: awx-mcp
          image: registry.example.com/awx-mcp:your-version
          env:
            - name: ANSIBLE_BASE_URL
              value: https://awx.example.com/
            - name: AWX_MCP_READ_ONLY
              value: "true"
            - name: AWX_MCP_STATELESS_HTTP
              value: "true"
          ports:
            - name: mcp
              containerPort: 8000
          readinessProbe:
            tcpSocket:
              port: mcp
---
apiVersion: v1
kind: Service
metadata:
  name: awx-mcp
spec:
  type: ClusterIP
  selector:
    app: awx-mcp
  ports:
    - name: mcp
      port: 8000
      targetPort: mcp
```

### systemd

Install `awx-mcp` in a virtual environment at `/opt/awx-mcp`, and save the unit as `/etc/systemd/system/awx-mcp.service`. Update the AWX URL, reload systemd and enable the unit with `sudo systemctl enable --now awx-mcp.service`. Point the local TLS proxy at port 8000.

```ini
[Unit]
Description=AWX MCP server
After=network-online.target
Wants=network-online.target

[Service]
Type=exec
DynamicUser=yes
Environment=ANSIBLE_BASE_URL=https://awx.example.com/
Environment=AWX_MCP_READ_ONLY=true
ExecStart=/opt/awx-mcp/bin/awx-mcp --serve --host 127.0.0.1 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

## AWX role presets

Select `--preset normal`, `--preset auditor`, or `--preset administrator` on the
local stdio server or the central `--serve` server. A preset defaults to
`--access read`. The `--access write` mode includes the preset's reads and writes.
`--access` alone selects `normal`. Use `AWX_MCP_PRESET` and `AWX_MCP_ACCESS` for the
same settings through the environment. Without either setting, the regular
toolset and read-only settings determine the catalog.

| Preset | Read | Write | Scope |
|--------|------|-------|-------|
| `normal` | 30 | 36 | Job, workflow and template reads, inventory and project lookups, schedules and version. Write access adds job and workflow launch, cancel and relaunch. |
| `auditor` | 69 | unavailable | Audit and other reviewed reads. AWX requires a system auditor or system administrator account. |
| `administrator` | 69 | 141 | Reviewed reads and writes. AWX requires a system administrator account. The credential-management opt-in can add four tools in write mode. |

The allowlists cover routes and methods reviewed in AWX 24.6.1. AWX still
enforces token scope and object permissions. For example, a normal user needs
Execute on the job template to launch it, and a relaunch may also depend on
access to its launch-time inputs. The MCP server verifies privileged presets
against `/api/v2/me/` when listing or invoking capabilities. Toolset selections
and server read-only mode narrow the selected preset. A proxy inherits the
central server's preset. Configure separate central endpoints to offer a choice
of presets to remote clients.

### Custom tool selection

Choose exact tool names from the normal preset. Read is the default, and
`--access write` enables selected write tools within the caller's AWX permissions.
The central server's tool and access limits still apply when using the proxy.

```bash
awx-mcp --preset custom --tools list_jobs,get_job_stdout
awx-mcp --remote https://awx-mcp.example.com/mcp --preset custom --tools list_jobs,get_job_stdout
```

Use `AWX_MCP_TOOLS` instead of `--tools` to configure the comma-separated list
through the environment. A custom proxy exposes only its selected tools.

- AWX permission dispatch and role-specific access checks. <https://github.com/ansible/awx/blob/24.6.1/awx/api/permissions.py> <https://github.com/ansible/awx/blob/24.6.1/awx/main/access.py>
- AWX API routes and method implementations. <https://github.com/ansible/awx/tree/24.6.1/awx/api/urls> <https://github.com/ansible/awx/tree/24.6.1/awx/api/views>

## Read-only boundaries and replicas

Set `AWX_MCP_READ_ONLY=true` on the central server to remove write/destructive tools globally. A proxy-side setting sends `X-AWX-Read-Only` for that caller only. It is an advisory self-limit because a caller who controls their client can omit the header. Enforce authorization with AWX RBAC and server-side policy.

For multiple Streamable HTTP replicas behind round-robin load balancing, set `AWX_MCP_STATELESS_HTTP=true`. Otherwise, keep requests for a stateful MCP session on its original replica. Use a separate log path per process or pod. `TimedRotatingFileHandler` is not safe for concurrent rotation by multiple processes.

[TLS / logs](security.md)
