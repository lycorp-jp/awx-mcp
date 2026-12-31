# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com),
and new server releases follow [Semantic Versioning](https://semver.org/)
independently of the AWX API reference version (see [Versioning](#versioning)).

## [Unreleased]

### Changed
- Register newly verified PyPI releases in the MCP Registry for local stdio use.
  PyPI remains the sole channel for installable distributions.

## [1.2.0] - 2026-12-31

### Changed
- Shorten MCP tool descriptions and clarify launch IDs, workflow node inspection,
  and pagination exceptions without changing tool schemas or responses.
- Add optional Job and Workflow Job creation-time filters, Job Template filtering,
  compact list results, failed-event filtering, and bounded stdout with opt-in Event recovery.
- Document running and installing the shared server and client proxy from PyPI
  with uvx, uv tool install, and pip.
- Add a connection diagnostic CLI and document multi-environment setup, deployment,
  and read-only Job triage.

### Added
- Add optional polling for project update completion and a server-side Job Template
  allowlist for regular Job launches and relaunches.

### Fixed
- Send the empty SCM type expected by AWX for manual projects on create and update.
- Reject Job launch verbosity outside 0–5 before sending the request to AWX.
- Reject negative pagination offsets to avoid returning duplicate rows on the next page.

### CI and release
- Consolidate lint and DCO jobs into CI, check documentation parity once per
  matrix and cancel superseded runs for the same pull request.
- Publish the verified Python distributions to PyPI. The OCI package was
  removed and this release has no MCP Registry entry.

## [1.1.0] - 2026-12-31

### Added
- AWX 24.6.1 source-reviewed `normal`, `auditor`, and `administrator` presets
  with read and write access modes where supported. The `custom` preset
  selects individual tools for stdio, central server, and proxy mode.
- GitHub Release downloads and PyPI Trusted Publishing for the same verified
  wheel and source distribution in v1.1.0.
- The `--remote` proxy sends its installed `awx-mcp` version with each request.
  Central tool usage logs record it as `client_version` alongside the existing `server_version`.
- A Star History chart in the main README with light and dark theme support.
- Five read-only MCP resource templates and three operational runbook prompts,
  filtered by enabled toolsets. Local and central startup register them explicitly,
  and the authenticated proxy relays resources and prompts with pagination and
  content metadata preserved.
- Release preparation and manifest checks for the GitHub Container Registry
  and MCP Registry.
- Explicit `--stdio` and `--version` CLI options.
- `--toolsets` / `AWX_MCP_TOOLSETS` selection and a `--read-only` CLI flag for
  local and central servers. Proxy mode rejects toolset subsets rather than
  implying that a local subset can restrict the remote server.
- Generated tool tables and reference documentation derived from actual MCP
  registration, with a non-mutating parity check for stale docs and counts.
- Local pre-commit checks using the locked project dev tools, an adding-a-tool
  contributor guide, and Python CodeQL and OpenSSF Scorecard workflows.
  Security workflow status badges report workflow state, not an achieved score.
- `AWX_HTTP_TIMEOUT_READ` (read timeout per AWX request, default 90s) is now
  documented.
- Name search on every `list_*` tool over a named collection. Each takes an
  optional name argument that AWX applies server-side as a case-insensitive
  partial match, so a name resolves to an ID in one call instead of paging
  through the collection ([#30](https://github.com/lycorp-jp/awx-mcp/issues/30)).
  The argument is named after the resource (`project_name`, `inventory_name`,
  `credential_name`, …); `list_hosts` and `list_instances` use `hostname` and
  `list_users` uses `username`. Omitting it lists everything, unchanged.
  `list_roles` and the execution-record listings are excluded: AWX derives a
  role's name from its role field rather than storing it, and execution records
  are queried by status and parent template.
- Tool-call arguments are recorded in the usage log as a `params` field so you
  can see how each tool was invoked. Secret-named keys (password, token, key,
  `inputs`, …) and inline `token=`/`password=`/`Bearer` values are redacted, and
  each value is truncated to keep log lines bounded.
- Every log record now carries a `type` discriminator (`tool`, `internal_api`,
  `access`, `diagnostic`) so the four record shapes can be separated in a single
  log index. This replaces the usage-only `kind` field. All records also share
  the same `@timestamp` timestamp field (the server diagnostic log previously
  used `timestamp`), so there is one timestamp field across every log line.
- Optional stateless streamable-http mode via `AWX_MCP_STATELESS_HTTP` (default
  off). When enabled, `--serve` keeps no per-session state in-process, so
  multiple replicas can run behind a plain round-robin load balancer without
  sessions 404-ing when a request is routed to a different replica.
- Multi-user central deployment. `awx-mcp --serve` runs one shared server that
  authenticates **each request with the caller's own AWX token** (passthrough),
  sent as `Authorization: Bearer <token>` (or the `X-AWX-Token` fallback header),
  and attributes every tool call to that caller in the usage log. AWX RBAC then
  applies per user, and no shared/static server credential is involved.
- Client proxy mode. `awx-mcp --remote <URL>` runs no local server; it relays
  stdio to a central `--serve` instance, injecting the user's `ANSIBLE_TOKEN`
  as the Bearer header. Same UX as local mode (an `awx-mcp` command plus an env
  token). Optional local usage logging via `AWX_MCP_USAGE_LOG_FILE`
  (`transport: "proxy"`), with the user label from `AWX_MCP_USAGE_USER`.
- Per-user read-only. When the central server is not globally read-only, a user
  may set `AWX_MCP_READ_ONLY=true` in proxy mode; the proxy sends
  `X-AWX-Read-Only: true` and the server rejects that caller's write-tool calls.
  Tighten-only (advisory self-restriction), never loosens server policy.
- Usage records gained `auth_mode`; the `transport` field now reports
  `stdio` / `streamable-http` / `sse` / `proxy`.
- Dockerfile hardening: the container now runs as a non-root user (uid 10001),
  ships a `HEALTHCHECK` probing the streamable-http endpoint (any HTTP response
  counts as healthy; stdio-mode containers show unhealthy — the image is
  `--serve`-focused), and pins the `uv` base image to a versioned digest
  instead of `:latest`.
- CI and release tests require 100% statement coverage of `awx_mcp/`, including
  isolated Python subprocesses. CI retains combined XML/JSON execution records
  per Python version for 14 days. Coverage instrumentation remains dev-only.
- New tests for `warn_if_exposed` (local/non-local × TLS), the proxy relay's
  exception and upstream-error paths, and a session-reuse test suite.
- `scripts/check_doc_parity.py` now also verifies that user-facing
  `AWX_MCP_*`/`ANSIBLE_*` environment variables are documented in the
  environment-variable tables of all three READMEs (internal-only symbols are
  allowlisted).
- Proxy usage records now include an `error` detail when the central server
  returns a tool failure (`isError`) rather than a transport error; the detail
  is secret-masked before logging.
- README (en/ko/ja): documented `AWX_MCP_ACCESS_LOG_FILE` and
  `AWX_MCP_STATELESS_HTTP` in the environment-variable table, plus a warning
  that file logs on shared volumes are not multi-process safe (use per-pod
  paths or stdout collection for multi-replica `--serve`).
- Typed exception hierarchy (`AnsibleAPIError`, `AnsibleAuthError`,
  `AnsibleHTTPError`, `AnsibleValidationError`); error envelopes carry an
  `error_type` discriminator.
- HTTP request timeout (`connect=10s`, `read=90s`; override via
  `AWX_HTTP_TIMEOUT_READ`) and retry policy (3 retries, exponential backoff with
  jitter on 429/502/503/504, honors `Retry-After`, safe methods only).
- Cumulative pagination budget that returns a partial-results envelope when
  exceeded; zero-limit guard (`limit=0` returns `[]` without an HTTP call).
- Best-effort token revocation on shutdown (`atexit`) for tokens minted via
  username/password auth.
- Verbose usage logging: `AWX_MCP_USAGE_LOG_FILE` records one JSON Lines
  document per MCP tool call (`@timestamp`, `type`, `user`, `tool`, `params`,
  `trace_id`, `server_version`, `success`, `latency_ms`, `transport`,
  `awx_host`, `error{type,message}` on failure). Each entry carries a `type`
  of `"tool"` (regular tool calls) or `"internal_api"` (the one-time
  `/api/v2/me/` user-resolution call made at startup, recorded as
  `tool: "me"` with the HTTP verb and path in separate `method`/`endpoint`
  fields), so usage statistics can separate real tool usage from that overhead. `AWX_MCP_SERVER_LOG_FILE` /
  `AWX_MCP_SERVER_LOG_FORMAT` / `AWX_MCP_LOG_BACKUP_COUNT` add a mirrored
  server diagnostic log file with daily rotation. (#13)
- Optional in-process inbound TLS for the `sse`/`streamable-http` transports:
  `AWX_MCP_TLS_ENABLE`, `AWX_MCP_TLS_CERT`, `AWX_MCP_TLS_KEY`,
  `AWX_MCP_TLS_KEY_PASSWORD`. Ignored for `stdio` (no network socket; a
  warning is logged). (#15)

### Changed
- Server versioning uses SemVer independently of the AWX 24.6.1 API reference.
  Release preparation validates stable `vMAJOR.MINOR.PATCH` tags.
- The English, Korean, and Japanese READMEs separate central server and client
  setup, show seven collapsible client configurations, and link to standalone
  troubleshooting guides.
- Startup configuration now uses explicit validated `Settings` and applies
  toolset, read-only, and credential gates during deterministic registration.
- Shared resource helpers now preserve the existing host/group tool contracts,
  with additional endpoint regressions and smoke-driver failure coverage.
- Tool results are sent once. Every tool returns a JSON string; with SDK
  defaults the same JSON was also sent a second time, escaped, as
  `structuredContent.result` under an auto-generated `{"result": string}`
  output schema. Tools now register with `structured_output=False`, and the
  JSON is compact (no `indent=2`, non-ASCII kept as-is). The text content is
  unchanged apart from whitespace.
- Argument-validation failures (invalid JSON in `extra_vars`/`variables`/
  `survey_spec`/`inputs`, unknown `job_type`, `verbosity`, `format`,
  `scm_type`, `resource_type`) now fail the call with `isError: true` and the
  same message, instead of returning `{"status": "error", ...}` as a
  successful result.
- Optional tool parameters are typed `T | None`, so their JSON Schema admits
  the `null` default (`{"type": "string", "default": null}` was rejected by
  strict clients). mypy is now a required CI check.
- The server identifies itself as `awx-mcp` (was `ansible`) with a version,
  title, website URL and `instructions` describing the conventions shared by
  all tools (pagination envelope, name filters, launch-then-poll, 403s).
  Every tool has a human-readable `title` and `openWorldHint: true`. The
  `--remote` proxy relays the central server's instructions.
- With username/password auth, the cached token's `/api/v2/ping/` check now
  runs at most once every 5 minutes instead of before every tool call.
- `get_job_stdout` / `get_project_update_stdout` (text formats) use the
  regular request path, so AWX errors are typed and secret-masked like
  every other call.
- LICENSE now carries the verbatim Apache-2.0 text, so GitHub detects it as
  `Apache-2.0` (it reported `Other`). The license terms are unchanged.
- **BREAKING (tool output shape):** every `list_*` tool now returns a
  pagination envelope `{"count", "returned", "offset", "results"}` instead of
  a bare JSON array. `count` is the server-side total; when
  `offset + returned < count`, call the tool again with
  `offset = offset + returned` to page through. Rationale: LLM clients could
  not tell whether a truncated page was the whole result set.
- The default `limit` for every `list_*` tool dropped from 100 to 20, so a
  default call in a large AWX cannot blow past MCP client token budgets
  (a raw AWX group/user/team object is 1.5–4.5 KB; 100 of them exceeded the
  common 25k-token tool-result cap). Explicit `limit`/`offset` still page
  through everything.
- Running mode is selected by CLI flags: `awx-mcp` (local stdio),
  `awx-mcp --remote <URL>` (proxy), `awx-mcp --serve [--sse]` (central server).
- Upgraded to the `mcp` 2.x SDK (pinned `>=2.0.0,<3`). No behaviour or tool
  surface change; the port covers the SDK's renames: `FastMCP`/`Context` moved
  to `mcp.server.mcpserver.MCPServer`/`Context`, `CallToolResult.isError` became
  `is_error`, `streamable_http_client` yields `(read, write)` without the
  session-id getter, the lowlevel `Server`'s `@list_tools()`/`@call_tool()`
  decorators became the `on_list_tools=`/`on_call_tool=` constructor hooks, and
  the bind host/port/stateless-http settings moved from the server constructor
  to the per-transport app factory. The direct dependency for the proxy's token
  header switched from `httpx` to `httpx2` to match the SDK's HTTP stack.
- Passthrough mode reads the caller's request headers from a ContextVar published
  by an MCPServer middleware, replacing mcp 1.x's process-wide
  `mcp.get_context().request_context.request`, which 2.x removed. `get_request_header()`
  keeps its signature, so tool code and `client.py` are unchanged.
- Static/cached-token paths now reuse a lazily created per-thread
  `requests.Session` (connection pooling / TLS keep-alive across tool calls).
  Passthrough (`--serve`) keeps its per-request session — per-caller token
  isolation is unchanged.
- Usage/access/diagnostic log files are created with `0600` permissions
  (actively created files; rotated backups keep default permissions).
- User-identity resolution for usage logging no longer holds its lock during
  the `/api/v2/me/` HTTP call, so concurrent first-time lookups are not
  serialized (a benign duplicate lookup may occur; last write wins).
- README (en/ko/ja): installation and MCP client examples now use
  `uvx --from git+https://github.com/lycorp-jp/awx-mcp awx-mcp` instead of a
  manual clone + `uv run --directory` (local checkout remains documented for
  development).
- `ANSIBLE_BASE_URL` is accepted with or without a trailing slash.
- Concurrent token refresh is serialized with a lock to avoid minting duplicate
  tokens.

### Removed (BREAKING)
- The `--transport` CLI flag and the `AWX_MCP_TRANSPORT` environment variable.
  The previous "network transport + single static server token" server mode is
  gone (it authenticated every user as one shared identity). **Migration:** run
  `awx-mcp --serve` (add `--sse` for the sse transport) — note the auth model
  changed: each user now supplies their own token. Setting `AWX_MCP_TRANSPORT`
  now fails fast with a message pointing to `--serve`. The sse transport itself
  is retained, reachable via `awx-mcp --serve --sse`.
- Removed the `get_metrics` tool. Prometheus `/metrics/` exposition is a
  scraper-oriented ~53KB payload that overflows the MCP result budget and
  duplicates `get_dashboard_stats` / `get_ansible_version` for the useful
  counts. Tool count: 146 → 145.

### Fixed
- Restore JSON object strings decoded by the MCP SDK before validation in job launches, template updates, inventory edits and schedule updates. Existing clients can keep sending JSON strings.
- Isolated startup and integration subprocesses now contribute coverage data.
  Previously their execution was absent from the aggregate report. Added HTTP
  contract, configuration, cache race and logging failure regressions for
  genuinely untested paths without excluding source files or lines.
- Proxy CLI read-only tests now isolate token and CA settings and cover default,
  enabled and disabled TLS verification, avoiding failures when CI explicitly
  sets `ANSIBLE_SSL_VERIFY=false`.
- The usage decorator docstring now includes central stdout logging when
  describing whether instrumentation is enabled.
- Tool error messages survive the upgrade to mcp >= 2.1. The SDK now masks any
  exception other than `ToolError` as a bare `Error executing tool <name>`
  (python-sdk #3314), which would have hidden every AWX 401/403/400 message,
  the read-only refusal and argument-validation errors from the model.
  `read_tool` / `write_tool` now re-raise those anticipated failures as
  `ToolError`, so the client sees the same `Error executing tool <name>: <text>`
  as before. Unexpected crashes stay masked (and logged with a traceback
  server-side), as the SDK intends.
- `_atexit_revoke_targets` no longer accumulates superseded token entries on
  re-mint: only the latest minted token per AWX base URL is kept for
  shutdown revocation (best-effort: a token superseded after a transient
  ping failure may stay live on AWX until its server-side TTL).
- Stale docstring in the usage module still referring to the removed
  `kind` field (now `type`).
- `list_workflow_approval_templates` now applies filters before `limit`/
  `offset` (previously could return incomplete lists).
- Subpath AWX base URLs (e.g. `https://host/awx`) are now preserved end-to-end
  instead of being collapsed to the host root.
- `_validate_url` normalizes default ports so AWX `next` pagination links
  with an explicit `:443` no longer break pagination.
- Fixed a `resolve_tls_kwargs` type annotation (mypy clean).

### Security
- The four credential/user write tools (`create_credential`, `update_credential`,
  `create_user`, `update_user`) are now opt-in via
  `AWX_MCP_ENABLE_CREDENTIAL_MANAGEMENT=true` (default: `false`). The default
  deployment registers 141 of 145 tools and exposes no tool that handles
  sensitive data.
- When the flag is enabled, the server logs a stderr warning noting that the
  gated tools use Form-mode elicitation, which is not spec-compliant for
  sensitive data per the MCP specification. See [SECURITY.md](SECURITY.md).
- `AWX_MCP_READ_ONLY=true` exposes only read tools (`list_*`/`get_*`); all
  write/destructive tools are unregistered at startup.
- TLS certificate verification (`ANSIBLE_SSL_VERIFY`) is now **on by default**
  (previously effectively off). Added `ANSIBLE_CA_BUNDLE` to trust a
  private/self-signed CA (PEM) without disabling verification; the server
  fails fast at startup if the path doesn't exist. A bare `ANSIBLE_BASE_URL`
  host with no scheme is upgraded to `https://`; an explicit `http://` URL is
  honored but logs a warning since the API token would be sent unencrypted.
  (#14)
- In read-only mode (`AWX_MCP_READ_ONLY=true`), the AWX token minted via
  username/password auth now requests `scope: "read"` instead of `"write"`.
- AWX error response bodies are now secret-masked (bearer tokens, `token=`,
  `password=`) before being surfaced in exceptions or the diagnostic log, not
  just the usage log.

## [24.6.1] - 2026-06-15

Historical AWX-derived version, retained for reference. This predates the
independent SemVer line and does not imply that a release tag was published.

### Changed
- Version scheme tracks the AWX upstream release
  (<https://github.com/ansible/awx/releases/tag/24.6.1>).
- License changed to Apache License 2.0.

### Added
- SPDX-License-Identifier headers on all source files.
- `CODE_OF_CONDUCT.md`, `DCO.md`, and `CONTRIBUTING.md`.

### Improved
- Tool docstrings enhanced with disambiguation cues, return hints, chaining
  guides, and destructive-operation warnings.

## Legacy 1.0.1

Historical label from before the AWX-derived version scheme, not a release
in the new independent SemVer line.

### Fixed
- `create_job_template`: removed the deprecated `credential_id` parameter
  (AWX 24.x uses multi-credential M2M; use
  `associate_credential_with_template()` instead).

### Added
- `create_execution_environment` / `update_execution_environment`: added the
  `pull` parameter (`"always"`, `"missing"`, `"never"`).

## Legacy 1.0.0

Historical label from before the AWX-derived version scheme, not a release
in the new independent SemVer line.

### Added
- Initial release: MCP tools for the AWX REST API v2 across 20 domain modules
  (inventories, hosts, groups, projects, job templates, jobs, credentials,
  organizations, teams, users, workflow templates, workflow jobs, schedules,
  execution environments, notifications, labels, RBAC, instances, system, and
  ad hoc commands).
- `AnsibleClient` with token caching and pagination support.
- Configurable SSL verification.
- Token and username/password authentication.

## Versioning

Server releases use independent SemVer:

- MAJOR increments for incompatible changes to public tools, result contracts,
  resources, prompts, CLI options or configuration.
- MINOR increments for backward-compatible features.
- PATCH increments for backward-compatible fixes.

The README records the AWX API reference version separately. Stable releases
use `vMAJOR.MINOR.PATCH` tags. The first GitHub and PyPI release is `1.1.0`.

[Unreleased]: https://github.com/lycorp-jp/awx-mcp/compare/v1.2.0...main
[1.2.0]: https://github.com/lycorp-jp/awx-mcp/releases/tag/v1.2.0
[1.1.0]: https://github.com/lycorp-jp/awx-mcp/releases/tag/v1.1.0
