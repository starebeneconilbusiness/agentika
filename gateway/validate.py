"""
agentika publish gateway — validates every external action before execution.

Enforces: HMAC authentication, required fields, idempotency, SSRF protection,
dry-run mode, and structured audit logging.

Usage (standalone):
    python gateway/validate.py --request '{"client_id":"...","platform":"linkedin",...}'

Usage (as library):
    from gateway.validate import validate_request, GatewayError
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import re
import socket
import sqlite3
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


# ─── Config ──────────────────────────────────────────────────────────────────

GATEWAY_SECRET = os.environ.get("AGENTIKA_GATEWAY_SECRET", "")
DRY_RUN = os.environ.get("AGENTIKA_DRY_RUN", "true").lower() in ("1", "true", "yes")
AUDIT_DB = Path(os.environ.get("AGENTIKA_AUDIT_DB", "~/.hermes/audit/gateway.db")).expanduser()

ALLOWED_PLATFORMS = {"linkedin", "instagram", "tiktok", "facebook", "youtube", "brevo"}

# Blocked URL patterns for SSRF prevention
_PRIVATE_IP_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
]
_BLOCKED_HOSTNAMES = re.compile(
    r"(localhost|metadata\.google\.internal|169\.254\.169\.254|"
    r"100\.100\.100\.200|\.local$)",
    re.IGNORECASE,
)
ALLOWED_MIME_TYPES = {
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "video/mp4", "video/quicktime",
    "audio/mpeg", "audio/wav",
}
MAX_MEDIA_SIZE_BYTES = 512 * 1024 * 1024  # 512 MB


# ─── Data structures ─────────────────────────────────────────────────────────

@dataclass
class PublishRequest:
    client_id: str
    platform: str
    account_id: str
    content_id: str
    approval_id: str
    idempotency_key: str
    payload: dict[str, Any]
    media_urls: list[str] = field(default_factory=list)
    hmac_signature: str = ""


@dataclass
class GatewayResult:
    approved: bool
    dry_run: bool
    idempotency_key: str
    client_id: str
    platform: str
    content_id: str
    timestamp: float
    errors: list[str] = field(default_factory=list)
    would_send: dict[str, Any] | None = None


class GatewayError(Exception):
    def __init__(self, message: str, errors: list[str] | None = None):
        super().__init__(message)
        self.errors = errors or [message]


# ─── HMAC authentication ──────────────────────────────────────────────────────

def compute_hmac(payload: str, secret: str) -> str:
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def verify_hmac(request_body: str, signature: str, secret: str) -> bool:
    if not secret:
        return True  # HMAC disabled — warn but allow (dev mode)
    expected = compute_hmac(request_body, secret)
    return hmac.compare_digest(expected, signature)


# ─── SSRF protection ─────────────────────────────────────────────────────────

def is_safe_url(url: str) -> tuple[bool, str]:
    """Returns (is_safe, reason). Blocks private IPs, localhost, metadata endpoints."""
    import urllib.parse
    try:
        parsed = urllib.parse.urlparse(url)
    except Exception:
        return False, "Malformed URL"

    if parsed.scheme not in ("http", "https"):
        return False, f"Scheme not allowed: {parsed.scheme}"

    hostname = parsed.hostname or ""

    if _BLOCKED_HOSTNAMES.search(hostname):
        return False, f"Blocked hostname: {hostname}"

    try:
        addr = socket.gethostbyname(hostname)
        ip = ipaddress.ip_address(addr)
        for net in _PRIVATE_IP_RANGES:
            if ip in net:
                return False, f"Private IP blocked: {addr}"
    except socket.gaierror:
        return False, f"Cannot resolve hostname: {hostname}"
    except ValueError:
        pass

    return True, ""


def validate_media_urls(urls: list[str]) -> list[str]:
    errors = []
    for url in urls:
        safe, reason = is_safe_url(url)
        if not safe:
            errors.append(f"Unsafe media URL {url!r}: {reason}")
    return errors


# ─── Idempotency ─────────────────────────────────────────────────────────────

def _get_db() -> sqlite3.Connection:
    AUDIT_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(AUDIT_DB))
    conn.execute(
        """CREATE TABLE IF NOT EXISTS idempotency_keys (
            key TEXT PRIMARY KEY,
            client_id TEXT,
            platform TEXT,
            content_id TEXT,
            created_at REAL,
            result TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT,
            platform TEXT,
            content_id TEXT,
            idempotency_key TEXT,
            approval_id TEXT,
            dry_run INTEGER,
            approved INTEGER,
            errors TEXT,
            payload TEXT,
            created_at REAL
        )"""
    )
    conn.commit()
    return conn


def check_idempotency(key: str) -> dict | None:
    """Returns previous result if key already used, None if key is new."""
    try:
        conn = _get_db()
        row = conn.execute(
            "SELECT result FROM idempotency_keys WHERE key = ?", (key,)
        ).fetchone()
        conn.close()
        if row:
            return json.loads(row[0])
    except Exception:
        pass
    return None


def record_idempotency(key: str, client_id: str, platform: str, content_id: str, result: dict) -> None:
    try:
        conn = _get_db()
        conn.execute(
            "INSERT OR IGNORE INTO idempotency_keys (key, client_id, platform, content_id, created_at, result) VALUES (?,?,?,?,?,?)",
            (key, client_id, platform, content_id, time.time(), json.dumps(result)),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def write_audit(req: PublishRequest, result: GatewayResult) -> None:
    try:
        conn = _get_db()
        conn.execute(
            "INSERT INTO audit_log (client_id,platform,content_id,idempotency_key,approval_id,dry_run,approved,errors,payload,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                req.client_id, req.platform, req.content_id,
                req.idempotency_key, req.approval_id,
                int(result.dry_run), int(result.approved),
                json.dumps(result.errors), json.dumps(req.payload),
                result.timestamp,
            ),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


# ─── Main validation ──────────────────────────────────────────────────────────

def validate_request(
    data: dict[str, Any],
    raw_body: str = "",
    dry_run: bool | None = None,
) -> GatewayResult:
    """
    Validate a publish request. Returns a GatewayResult.
    Raises GatewayError if the request is structurally invalid.
    """
    errors: list[str] = []
    effective_dry_run = DRY_RUN if dry_run is None else dry_run

    # Required fields
    required = ["client_id", "platform", "account_id", "content_id", "approval_id", "idempotency_key"]
    for f in required:
        if not data.get(f):
            errors.append(f"Missing required field: {f}")

    if errors:
        raise GatewayError("Invalid request", errors)

    req = PublishRequest(
        client_id=data["client_id"],
        platform=data["platform"].lower(),
        account_id=data["account_id"],
        content_id=data["content_id"],
        approval_id=data["approval_id"],
        idempotency_key=data["idempotency_key"],
        payload=data.get("payload", {}),
        media_urls=data.get("media_urls", []),
        hmac_signature=data.get("hmac_signature", ""),
    )

    # HMAC
    if GATEWAY_SECRET and not verify_hmac(raw_body or json.dumps(data), req.hmac_signature, GATEWAY_SECRET):
        errors.append("HMAC signature invalid")

    # Platform
    if req.platform not in ALLOWED_PLATFORMS:
        errors.append(f"Unknown platform: {req.platform!r}. Allowed: {ALLOWED_PLATFORMS}")

    # client_id format
    if not re.match(r"^cli_[a-z0-9]+_[a-f0-9]{8}$", req.client_id):
        errors.append(f"Invalid client_id format: {req.client_id!r}. Expected: cli_slug_hex8")

    # SSRF
    media_errors = validate_media_urls(req.media_urls)
    errors.extend(media_errors)

    # Idempotency check
    previous = check_idempotency(req.idempotency_key)
    if previous:
        # Return the previous result without re-executing
        return GatewayResult(
            approved=previous.get("approved", False),
            dry_run=previous.get("dry_run", effective_dry_run),
            idempotency_key=req.idempotency_key,
            client_id=req.client_id,
            platform=req.platform,
            content_id=req.content_id,
            timestamp=time.time(),
            errors=["Idempotency: returning cached result for this key"],
            would_send=previous.get("would_send"),
        )

    result = GatewayResult(
        approved=len(errors) == 0,
        dry_run=effective_dry_run,
        idempotency_key=req.idempotency_key,
        client_id=req.client_id,
        platform=req.platform,
        content_id=req.content_id,
        timestamp=time.time(),
        errors=errors,
        would_send=req.payload if effective_dry_run and len(errors) == 0 else None,
    )

    if result.approved:
        record_idempotency(req.idempotency_key, req.client_id, req.platform, req.content_id, asdict(result))

    write_audit(req, result)
    return result


# ─── CLI ─────────────────────────────────────────────────────────────────────

def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="agentika publish gateway validator")
    parser.add_argument("--request", required=True, help="JSON publish request")
    parser.add_argument("--dry-run", action="store_true", default=None)
    parser.add_argument("--live", action="store_true", help="Force live mode (overrides AGENTIKA_DRY_RUN)")
    args = parser.parse_args()

    dry_run = None
    if args.live:
        dry_run = False
    elif args.dry_run:
        dry_run = True

    try:
        data = json.loads(args.request)
        result = validate_request(data, raw_body=args.request, dry_run=dry_run)
        print(json.dumps(asdict(result), indent=2))
        raise SystemExit(0 if result.approved else 1)
    except GatewayError as e:
        print(json.dumps({"approved": False, "errors": e.errors}))
        raise SystemExit(1)
    except json.JSONDecodeError as e:
        print(json.dumps({"approved": False, "errors": [f"Invalid JSON: {e}"]}))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
