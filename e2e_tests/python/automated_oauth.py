"""
Automated OAuth server client for MCP servers requiring OAuth authentication.

This client authenticates with the MCP OAuth Client Credentials extension
(machine-to-machine authentication without browser interaction):
https://github.com/modelcontextprotocol/ext-auth/blob/main/specification/stable/oauth-client-credentials/2026-07-28/oauth-client-credentials.mdx

The MCP Python SDK implements the extension's flow: it discovers the authorization
server from the MCP server's protected resource metadata, selects the scope the
server advertises, and requests a token with the pre-registered client ID and
secret. Dynamic client registration is not used.
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

import httpx2

from mcp.client.auth import TokenStorage
from mcp.client.auth.extensions.client_credentials import (
    ClientCredentialsOAuthProvider,
)
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken


@asynccontextmanager
async def _oauth_streamable_http_client(url: str, auth: httpx2.Auth):
    """Streamable HTTP transport that authenticates with the given OAuth provider."""
    # MCP Python SDK 2.x takes the timeouts and auth on the HTTP client instead of
    # on the transport. Keep the 60s timeout this client used with MCP 1.x, and
    # 1.x's 300s read timeout for the long-lived SSE stream.
    async with httpx2.AsyncClient(
        auth=auth, timeout=httpx2.Timeout(60, read=300)
    ) as http_client:
        async with streamable_http_client(url, http_client=http_client) as streams:
            yield streams


class InMemoryTokenStorage(TokenStorage):
    """
    Simple in-memory token storage implementation for automated OAuth.
    In production, you should persist tokens securely. For the e2e tests,
    it's ok to request a new token each time the tests run.
    """

    def __init__(self):
        self._client_info: Optional[OAuthClientInformationFull] = None
        self._tokens: Optional[OAuthToken] = None

    async def get_client_info(self) -> Optional[OAuthClientInformationFull]:
        return self._client_info

    async def set_client_info(self, client_info: OAuthClientInformationFull) -> None:
        self._client_info = client_info

    async def get_tokens(self) -> Optional[OAuthToken]:
        return self._tokens

    async def set_tokens(self, tokens: OAuthToken) -> None:
        self._tokens = tokens


class AutomatedOAuthClient:
    """
    Manages OAuth authentication for MCP servers requiring automated OAuth.

    This client uses the OAuth client credentials grant (machine-to-machine
    authentication) without browser interaction.
    """

    def __init__(
        self,
        name: str,
        server_url: str,
        client_id: str,
        client_secret: str,
        issuer: str,
    ):
        """
        Args:
            name: The MCP server's name, for logging.
            server_url: The MCP server URL.
            client_id: The pre-registered OAuth client ID.
            client_secret: The pre-registered OAuth client secret.
            issuer: The issuer of the authorization server that registered the
                client. The client credentials are only sent to this authorization
                server, even if the MCP server's metadata points elsewhere.
        """
        if not client_id or not client_secret:
            raise ValueError("client_id and client_secret must be provided")
        self.name = name
        self.server_url = server_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.issuer = issuer

    def create_transport(self):
        """Create OAuth-authenticated transport for MCP communication."""
        logging.debug(
            f"Connecting to OAuth-protected MCP server {self.name}: {self.server_url}"
        )
        oauth_provider = ClientCredentialsOAuthProvider(
            server_url=self.server_url,
            storage=InMemoryTokenStorage(),
            client_id=self.client_id,
            client_secret=self.client_secret,
            token_endpoint_auth_method="client_secret_basic",
            issuer=self.issuer,
        )
        return _oauth_streamable_http_client(self.server_url, oauth_provider)
