# SPDX-License-Identifier: Apache-2.0

"""One-shot AWX and central MCP connection checks."""

from __future__ import annotations

import json
import logging
import sys
from dataclasses import replace
from urllib.parse import urlsplit

import anyio
import httpx2
from mcp import ClientSession
from mcp.types import PaginatedRequestParams, TextContent

from .settings import Settings, configure_settings, get_settings
from .tls_config import resolve_ssl_verify

_HTTP_TIMEOUT = 5
_REMOTE_DEADLINE = 15
_READ_PROBES = frozenset({"list_jobs", "list_job_templates", "list_inventories"})
logger = logging.getLogger("awx-mcp.check")


class _CheckFailed(RuntimeError):
    """A diagnostic that can be printed without exposing response data."""


def _check_awx(settings: Settings, url: str) -> str:
    from requests.exceptions import RequestException

    from .client import AnsibleClient
    from .exceptions import AnsibleAPIError

    previous = get_settings()
    read_timeout = min(settings.http_timeout_read, _HTTP_TIMEOUT)
    configure_settings(replace(settings, http_timeout_read=read_timeout))
    stage = "AWX login"
    try:
        with AnsibleClient(
            url, token=settings.token, retry_reads=False, log_error_bodies=False
        ) as client:
            if not settings.token:
                # The existing cookie-backed login proves the credentials with
                # /me without minting a persistent API token for the diagnostic.
                client.login_session(settings.username, settings.password)
            stage = "AWX ping"
            ping = client.request("GET", "/api/v2/ping/")
            if not isinstance(ping, dict) or not isinstance(ping.get("version"), str):
                raise _CheckFailed("AWX ping returned an unexpected response.")
            stage = "AWX account lookup"
            me = client.request("GET", "/api/v2/me/")
    except AnsibleAPIError as exc:
        status = f" (HTTP {exc.status_code})" if exc.status_code else ""
        raise _CheckFailed(f"{stage} failed{status}.") from None
    except (RequestException, ValueError):
        raise _CheckFailed(f"{stage} failed. Check the URL and TLS settings.") from None
    finally:
        configure_settings(previous)

    accounts = me.get("results", [me]) if isinstance(me, dict) else me
    if (
        not isinstance(accounts, list)
        or len(accounts) != 1
        or not isinstance(accounts[0], dict)
    ):
        raise _CheckFailed("AWX did not return exactly one authenticated account.")
    account = accounts[0]
    username = account.get("username")
    if not isinstance(username, str) or not username:
        raise _CheckFailed("AWX did not return an authenticated username.")
    administrator = account.get("is_superuser")
    auditor = account.get("is_system_auditor")
    if administrator is True:
        role = "system administrator"
    elif auditor is True:
        role = "system auditor"
    elif administrator is False and auditor is False:
        role = "user"
    else:
        role = "unavailable"
    for secret in (settings.token, settings.password):
        if secret:
            username = username.replace(secret, "[redacted]")
    name = json.dumps(username)
    return f"AWX ping and authentication verified for {name} (role: {role})."


async def _find_probe(session: ClientSession, settings: Settings) -> str | None:
    allowed = _READ_PROBES
    if settings.tools is not None:
        allowed = allowed.intersection(settings.tools)
    params: PaginatedRequestParams | None = None
    seen_cursors: set[str] = set()
    while True:
        page = await session.list_tools(params=params)
        for tool in page.tools:
            if (
                tool.name in allowed
                and tool.annotations is not None
                and tool.annotations.read_only_hint is True
            ):
                return tool.name
        if page.next_cursor is None:
            return None
        if page.next_cursor in seen_cursors:
            raise _CheckFailed("MCP tool listing repeated a pagination cursor.")
        seen_cursors.add(page.next_cursor)
        params = PaginatedRequestParams(cursor=page.next_cursor)


async def _check_remote(settings: Settings, url: str, verify: bool | str) -> str:
    from .proxy import _upstream_session

    token = settings.token
    assert token is not None  # validated by the CLI

    # Transport exceptions can contain URLs or response bodies. Emit only the
    # checked stage and our own diagnostic, even on malformed server responses.
    transport_logger = logging.getLogger("mcp.client")
    previous_level = transport_logger.level
    transport_logger.setLevel(logging.CRITICAL)
    stage = "MCP initialization"
    try:
        with anyio.fail_after(_REMOTE_DEADLINE):
            async with _upstream_session(
                url,
                token,
                verify,
                read_only=True,
                timeout=httpx2.Timeout(_HTTP_TIMEOUT),
            ) as upstream:
                initialized = await upstream.initialize()
                stage = "MCP tool listing"
                probe = (
                    await _find_probe(upstream, settings)
                    if initialized.capabilities.tools is not None
                    else None
                )
                if probe is None:
                    return (
                        "MCP session verified. AWX authentication unverified "
                        "(no read probe available)."
                    )
                stage = f"AWX read probe ({probe})"
                result = await upstream.call_tool(probe, {"limit": 1})
    except TimeoutError:
        raise _CheckFailed(f"{stage} timed out.") from None
    except _CheckFailed:
        raise
    except Exception:
        raise _CheckFailed(
            f"{stage} failed. Check the URL, TLS and AWX permissions."
        ) from None
    finally:
        transport_logger.setLevel(previous_level)

    first = next(iter(result.content), None)
    if result.is_error or not isinstance(first, TextContent):
        raise _CheckFailed(f"{stage} did not return a successful result.")
    try:
        payload = json.loads(first.text)
    except ValueError:
        raise _CheckFailed(f"{stage} returned invalid JSON.") from None
    if (
        not isinstance(payload, dict)
        or type(payload.get("count")) is not int
        or not isinstance(payload.get("results"), list)
        or payload.get("partial")
    ):
        raise _CheckFailed(f"{stage} did not return a complete AWX list.")
    return f"MCP session and AWX read access verified using {probe}."


def run_check(settings: Settings) -> int:
    """Check the configured endpoint, print a diagnostic and exit."""
    url = settings.remote_url or settings.base_url
    assert url is not None  # validated by the CLI
    parsed = urlsplit(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    try:
        verify = resolve_ssl_verify(logger, origin, settings)
    except ValueError:
        print(f"Check failed for {origin}. Check ANSIBLE_CA_BUNDLE.", file=sys.stderr)
        return 1
    try:
        result = (
            anyio.run(_check_remote, settings, url, verify)
            if settings.remote_url
            else _check_awx(settings, url)
        )
    except _CheckFailed as exc:
        print(f"Check failed for {origin}. {exc}", file=sys.stderr)
        return 1
    print(f"{origin}: {result}")
    return 0
