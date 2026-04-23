from __future__ import annotations

import base64
import json
from typing import Optional

from fastapi import HTTPException, Request


def _decode_tenant_from_jwt(token: str) -> Optional[str]:
    try:
        parts = token.split(".")
        if len(parts) < 2:
            return None
        payload_part = parts[1]
        padding = "=" * (-len(payload_part) % 4)
        decoded = base64.urlsafe_b64decode(payload_part + padding)
        payload = json.loads(decoded.decode("utf-8"))
    except Exception:
        return None

    subdomain = payload.get("subdomain")
    if isinstance(subdomain, str) and subdomain.strip():
        return subdomain.strip()

    tenant_id = payload.get("tenant_id")
    if isinstance(tenant_id, str) and tenant_id.strip():
        return tenant_id.strip()
    return None


def _tenant_from_host(host: str) -> Optional[str]:
    normalized = (host or "").strip().lower()
    if not normalized:
        return None

    if ":" in normalized:
        normalized = normalized.split(":", 1)[0]

    if normalized in {"localhost", "127.0.0.1", "0.0.0.0"}:
        return "localhost"

    parts = normalized.split(".")
    if len(parts) <= 2:
        return "localhost"

    subdomain = parts[0]
    if not subdomain or subdomain in {"www", "process-gpt"}:
        return "localhost"
    return subdomain


def resolve_tenant_id(request: Request) -> str:
    from_header = request.headers.get("X-Tenant-Id")
    if from_header and from_header.strip():
        return from_header.strip()

    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        from_token = _decode_tenant_from_jwt(auth_header[7:].strip())
        if from_token:
            return from_token

    forwarded_host = request.headers.get("X-Forwarded-Host")
    from_host = _tenant_from_host(forwarded_host or request.headers.get("host", ""))
    if from_host:
        return from_host

    raise HTTPException(status_code=400, detail="tenant_id를 식별할 수 없습니다.")
