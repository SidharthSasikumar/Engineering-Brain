import time
from functools import lru_cache
from typing import Any, Dict, Tuple

import httpx
from fastapi import Depends, HTTPException, Request, status
from jose import jwt

from core.config import get_settings


class JWKS:
    def __init__(self, keys: Dict[str, Any]):
        self.keys = keys

    @classmethod
    async def fetch(cls, url: str) -> "JWKS":
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            return cls({item["kid"]: item for item in data.get("keys", [])})

    def get(self, kid: str) -> Dict[str, Any]:
        if kid not in self.keys:
            raise KeyError(f"Key {kid} not found in JWKS")
        return self.keys[kid]


@lru_cache(maxsize=1)
def _get_settings():
    return get_settings()


_jwks_cache: Dict[str, Tuple[JWKS, float]] = {}
_JWKS_TTL = 300


async def _get_jwks(url: str) -> JWKS:
    cached = _jwks_cache.get(url)
    now = time.time()
    if cached and now - cached[1] < _JWKS_TTL:
        return cached[0]
    jwks = await JWKS.fetch(url)
    _jwks_cache[url] = (jwks, now)
    return jwks


async def _decode_jwt(token: str) -> Dict[str, Any]:
    settings = _get_settings()
    header = jwt.get_unverified_header(token)
    jwks = await _get_jwks(settings.auth.jwks_url)
    key = jwks.get(header["kid"])
    return jwt.decode(
        token,
        key,
        algorithms=[key.get("alg", "RS256")],
        audience=settings.auth.audience,
        issuer=settings.auth.issuer,
    )


async def require_user(request: Request) -> Dict[str, Any]:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    token = auth_header.removeprefix("Bearer ").strip()
    try:
        payload = await _decode_jwt(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc

    tenant_id = payload.get("tenant_id")
    groups = payload.get("groups") or payload.get("roles") or []
    if not tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="tenant_id missing")
    if isinstance(groups, str):
        groups = groups.split(",")

    return {
        "sub": payload.get("sub"),
        "email": payload.get("email"),
        "tenant_id": tenant_id,
        "groups": groups,
        "claims": payload,
    }


async def optional_user(request: Request) -> Dict[str, Any] | None:
    try:
        return await require_user(request)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            return None
        raise


def get_user(user: Dict[str, Any] = Depends(require_user)) -> Dict[str, Any]:
    return user
