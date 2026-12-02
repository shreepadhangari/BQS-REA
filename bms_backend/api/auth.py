"""Token authentication dependency for write and control API endpoints."""

from __future__ import annotations

import hmac
import logging
import secrets
from typing import Optional

from fastapi import Depends, HTTPException, Request, status

logger = logging.getLogger(__name__)


class APITokenAuth:
    """Validates Bearer or X-BMS-Token credentials for mutating REST endpoints."""

    def __init__(self, token: Optional[str], *, require_auth_for_writes: bool = True) -> None:
        self._require_auth = require_auth_for_writes
        if token:
            self._token = token
            self._ephemeral = False
        else:
            self._token = secrets.token_urlsafe(24)
            self._ephemeral = True
            logger.warning(
                "No BMS API token configured; generated ephemeral session token for write routes."
            )

    @property
    def token(self) -> str:
        return self._token

    @property
    def is_ephemeral(self) -> bool:
        return self._ephemeral

    def verify_request(self, request: Request) -> None:
        if not self._require_auth:
            return
        header_token = request.headers.get("X-BMS-Token")
        auth_header = request.headers.get("Authorization", "")
        bearer_token = (
            auth_header[7:].strip()
            if auth_header.lower().startswith("bearer ")
            else None
        )
        candidate = header_token or bearer_token
        if not candidate or not hmac.compare_digest(candidate, self._token):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid BMS API authentication token",
                headers={"WWW-Authenticate": "Bearer"},
            )


def get_api_auth(request: Request) -> APITokenAuth:
    return request.app.state.bms.auth


def require_write_auth(
    request: Request,
    auth: APITokenAuth = Depends(get_api_auth),
) -> None:
    auth.verify_request(request)
