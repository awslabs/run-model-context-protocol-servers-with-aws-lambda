"""
Backwards compatibility wrapper for streamable_http_sigv4.

This module provides backwards compatibility for the old streamablehttp_client_with_sigv4
function by wrapping the new aws_iam_streamablehttp_client from mcp-proxy-for-aws.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import timedelta

import httpx2
from botocore.credentials import Credentials
from mcp.client._transport import TransportStreams
from mcp.shared._httpx_utils import McpHttpClientFactory, create_mcp_http_client
from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client


def _seconds(value: float | timedelta) -> float:
    return value.total_seconds() if isinstance(value, timedelta) else value


@asynccontextmanager
async def streamablehttp_client_with_sigv4(
    url: str,
    credentials: Credentials,
    service: str,
    region: str,
    headers: dict[str, str] | None = None,
    timeout: float | timedelta = 30,
    sse_read_timeout: float | timedelta = 60 * 5,
    terminate_on_close: bool = True,
    httpx_client_factory: McpHttpClientFactory = create_mcp_http_client,
) -> AsyncGenerator[TransportStreams, None]:
    """
    Backwards compatibility wrapper for streamablehttp_client_with_sigv4.

    This function wraps the new aws_iam_streamablehttp_client for backwards compatibility.
    It yields a (read_stream, write_stream) tuple; MCP Python SDK 2.x removed the
    get_session_id callback that 1.x yielded as a third element.
    """
    # aws_iam_streamablehttp_client no longer takes sse_read_timeout, so apply it
    # as the read timeout of the HTTP client, as MCP Python SDK 1.x did.
    client_timeout = httpx2.Timeout(_seconds(timeout), read=_seconds(sse_read_timeout))

    def client_factory(
        headers: dict[str, str] | None = None,
        timeout: httpx2.Timeout | None = None,
        auth: httpx2.Auth | None = None,
    ) -> httpx2.AsyncClient:
        return httpx_client_factory(headers=headers, timeout=client_timeout, auth=auth)

    async with aws_iam_streamablehttp_client(
        endpoint=url,
        aws_service=service,
        aws_region=region,
        credentials=credentials,
        headers=headers,
        timeout=timeout,
        terminate_on_close=terminate_on_close,
        httpx_client_factory=client_factory,
    ) as result:
        yield result
