"""Google credentials, reused from a private folder outside this project.

Files are only read. Refreshed access tokens stay in memory, nothing is
written back, and no browser is ever opened.
"""

import json
import os
from functools import lru_cache
from pathlib import Path

from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

ENV_VAR = "GOOGLE_PRIVATE_DIR"


class GoogleError(Exception):
    """An error whose message is safe to show to the MCP client."""


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # "from None": the original error could quote file contents.
        raise GoogleError(f"Cannot read {path.name} in {ENV_VAR}.") from None
    if not isinstance(data, dict):
        raise GoogleError(f"{path.name} has an unexpected format.")
    return data


@lru_cache(maxsize=1)
def _load() -> Credentials:
    folder = os.environ.get(ENV_VAR, "").strip()
    if not folder or not Path(folder).is_dir():
        raise GoogleError(f"{ENV_VAR} must point to an existing folder.")
    clients = sorted(Path(folder).glob("client_secret*.json"))
    if len(clients) != 1:
        raise GoogleError(
            f"Expected one client_secret*.json in {ENV_VAR}, found {len(clients)}."
        )
    client = _read_json(clients[0]).get("installed")
    token = _read_json(Path(folder) / "token.json")
    if not client:
        raise GoogleError("The Google client must be a Desktop app client.")
    if client.get("client_id") != token.get("client_id"):
        raise GoogleError("token.json was created by a different Google client.")
    if not token.get("refresh_token") or not client.get("client_secret"):
        raise GoogleError("The refresh token or client secret is missing.")
    # No access token is passed, so the first call refreshes. Scopes are left
    # out so that the refresh keeps exactly what was already granted.
    return Credentials(
        token=None,
        refresh_token=token["refresh_token"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client["client_id"],
        client_secret=client["client_secret"],
    )


def credentials() -> Credentials:
    creds = _load()
    if not creds.valid:
        try:
            creds.refresh(Request())
        except RefreshError:
            raise GoogleError(
                "Google rejected the saved token (expired or revoked). "
                "Create a new token.json outside this server."
            ) from None
        except TransportError:
            raise GoogleError("Cannot reach Google to refresh the token.") from None
    return creds


def service(api: str, version: str):
    return build(api, version, credentials=credentials(), cache_discovery=False)


def run(request) -> dict:
    """Execute a Google API request, turning failures into safe messages."""
    try:
        return request.execute()
    except HttpError as exc:
        if exc.status_code == 403 and "insufficient" in str(exc).lower():
            raise GoogleError(
                "The saved token lacks the scope for this tool "
                "(see 'Required scopes' in README.md)."
            ) from None
        raise GoogleError(f"Google API error {exc.status_code}: {exc.reason}") from None
    except RefreshError:
        raise GoogleError("Google rejected the saved token.") from None
    except (OSError, TransportError):
        raise GoogleError("Network error while calling Google.") from None
