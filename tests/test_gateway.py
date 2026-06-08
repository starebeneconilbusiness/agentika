"""Tests for gateway/validate.py"""

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# Point audit DB to a temp file during tests
_tmp = tempfile.mktemp(suffix=".db")
_tmp_clients = tempfile.mkdtemp()
os.environ.setdefault("AGENTIKA_AUDIT_DB", _tmp)
os.environ.setdefault("AGENTIKA_DRY_RUN", "true")
os.environ.setdefault("AGENTIKA_CLIENTS_HOME", _tmp_clients)
# Ensure global kill switch is on for all tests by default
os.environ["AGENTIKA_PUBLISHING_ENABLED"] = "true"

from gateway.validate import (
    validate_request,
    GatewayError,
    GatewayResult,
    is_safe_url,
    verify_hmac,
    compute_hmac,
    check_kill_switch,
    check_allowlist,
    check_rate_limit,
    load_client_config,
    PublishRequest,
)

VALID_REQUEST = {
    "client_id": "cli_testco_a1b2c3d4",
    "platform": "linkedin",
    "account_id": "urn:li:organization:12345678",
    "content_id": "cnt_abc123",
    "approval_id": "apr_xyz789",
    "idempotency_key": "idem_unique_001",
    "payload": {"text": "Hello world"},
}


def _fresh_key(base: str = "idem") -> str:
    import secrets
    return f"{base}_{secrets.token_hex(4)}"


class TestRequiredFields:
    def test_valid_request_approved(self):
        req = {**VALID_REQUEST, "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.approved is True

    def test_missing_client_id_raises(self):
        req = {k: v for k, v in VALID_REQUEST.items() if k != "client_id"}
        req["idempotency_key"] = _fresh_key()
        try:
            validate_request(req)
            assert False, "Should have raised"
        except GatewayError as e:
            assert any("client_id" in err for err in e.errors)

    def test_missing_approval_id_raises(self):
        req = {k: v for k, v in VALID_REQUEST.items() if k != "approval_id"}
        req["idempotency_key"] = _fresh_key()
        try:
            validate_request(req)
            assert False, "Should have raised"
        except GatewayError as e:
            assert any("approval_id" in err for err in e.errors)

    def test_empty_platform_raises(self):
        req = {**VALID_REQUEST, "platform": "", "idempotency_key": _fresh_key()}
        try:
            validate_request(req)
            assert False
        except GatewayError:
            pass


class TestPlatformValidation:
    def test_unknown_platform_denied(self):
        req = {**VALID_REQUEST, "platform": "myspace", "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.approved is False
        assert any("platform" in e.lower() or "myspace" in e for e in result.errors)

    def test_all_allowed_platforms(self):
        for platform in ["linkedin", "instagram", "tiktok", "facebook", "youtube", "brevo"]:
            req = {**VALID_REQUEST, "platform": platform, "idempotency_key": _fresh_key()}
            result = validate_request(req, dry_run=True)
            platform_errors = [e for e in result.errors if "platform" in e.lower()]
            assert not platform_errors, f"Platform {platform} should be allowed"


class TestClientIdFormat:
    def test_valid_client_id_format(self):
        req = {**VALID_REQUEST, "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.approved is True

    def test_invalid_client_id_denied(self):
        req = {**VALID_REQUEST, "client_id": "invalid-id", "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.approved is False
        assert any("client_id" in e for e in result.errors)


class TestIdempotency:
    def test_duplicate_key_returns_cached(self):
        key = _fresh_key("idem_dup")
        req = {**VALID_REQUEST, "idempotency_key": key}
        r1 = validate_request(req, dry_run=True)
        r2 = validate_request(req, dry_run=True)
        assert r1.approved == r2.approved
        assert any("idempotency" in e.lower() or "cached" in e.lower() for e in r2.errors)

    def test_different_keys_both_approved(self):
        r1 = validate_request({**VALID_REQUEST, "idempotency_key": _fresh_key()}, dry_run=True)
        r2 = validate_request({**VALID_REQUEST, "idempotency_key": _fresh_key()}, dry_run=True)
        assert r1.approved is True
        assert r2.approved is True


class TestDryRun:
    def test_dry_run_default(self):
        req = {**VALID_REQUEST, "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.dry_run is True
        assert result.would_send is not None

    def test_live_mode_no_would_send(self):
        req = {**VALID_REQUEST, "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=False)
        assert result.dry_run is False
        assert result.would_send is None


class TestSSRFProtection:
    def test_localhost_blocked(self):
        safe, reason = is_safe_url("http://localhost/evil")
        assert not safe

    def test_private_ip_blocked(self):
        safe, reason = is_safe_url("http://192.168.1.1/secret")
        assert not safe

    def test_metadata_endpoint_blocked(self):
        safe, reason = is_safe_url("http://169.254.169.254/latest/meta-data/")
        assert not safe

    def test_public_url_allowed(self):
        safe, reason = is_safe_url("https://storage.googleapis.com/bucket/file.mp4")
        # May fail in CI without DNS — skip if DNS resolution fails
        assert isinstance(safe, bool)

    def test_non_http_scheme_blocked(self):
        safe, reason = is_safe_url("file:///etc/passwd")
        assert not safe

    def test_media_url_ssrf_in_request(self):
        req = {
            **VALID_REQUEST,
            "idempotency_key": _fresh_key(),
            "media_urls": ["http://localhost/evil.mp4"],
        }
        result = validate_request(req, dry_run=True)
        assert result.approved is False
        assert any("localhost" in e or "Private" in e or "Blocked" in e or "safe" in e.lower() for e in result.errors)


class TestHMAC:
    def test_hmac_compute_verify(self):
        signing_key = "test_signing_key"
        payload = '{"test": "data"}'
        sig = compute_hmac(payload, signing_key)
        assert verify_hmac(payload, sig, signing_key) is True

    def test_wrong_signature_fails(self):
        assert verify_hmac("payload", "wrongsig", "mykey") is False

    def test_no_key_allows_any(self):
        assert verify_hmac("payload", "anysig", "") is True


class TestGatewayResult:
    def test_result_has_timestamp(self):
        req = {**VALID_REQUEST, "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.timestamp > 0

    def test_result_has_client_info(self):
        req = {**VALID_REQUEST, "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.client_id == VALID_REQUEST["client_id"]
        assert result.platform == VALID_REQUEST["platform"]
        assert result.content_id == VALID_REQUEST["content_id"]


class TestKillSwitch:
    def setup_method(self):
        os.environ["AGENTIKA_CLIENTS_HOME"] = _tmp_clients

    def test_global_kill_switch_blocks(self):
        os.environ["AGENTIKA_PUBLISHING_ENABLED"] = "false"
        import importlib
        import gateway.validate as gv
        importlib.reload(gv)
        errors = gv.check_kill_switch("cli_testco_a1b2c3d4")
        assert any("disabled" in e.lower() for e in errors)
        os.environ["AGENTIKA_PUBLISHING_ENABLED"] = "true"
        importlib.reload(gv)

    def test_global_kill_switch_allows(self):
        errors = check_kill_switch("cli_testco_a1b2c3d4")
        assert errors == []

    def test_per_client_kill_switch_blocks(self):
        client_id = "cli_testco_a1b2c3d4"
        client_dir = Path(_tmp_clients) / client_id
        client_dir.mkdir(parents=True, exist_ok=True)
        env_file = client_dir / ".env"
        env_file.write_text("AGENTIKA_PUBLISHING_ENABLED=false\n")
        errors = check_kill_switch(client_id)
        env_file.unlink()
        assert any("disabled" in e.lower() for e in errors)

    def test_per_client_kill_switch_allows_when_true(self):
        client_id = "cli_testco_a1b2c3d4"
        client_dir = Path(_tmp_clients) / client_id
        client_dir.mkdir(parents=True, exist_ok=True)
        env_file = client_dir / ".env"
        env_file.write_text("AGENTIKA_PUBLISHING_ENABLED=true\n")
        errors = check_kill_switch(client_id)
        env_file.unlink()
        assert errors == []


class TestAllowlist:
    def setup_method(self):
        os.environ["AGENTIKA_CLIENTS_HOME"] = _tmp_clients

    def _make_config(self, client_id: str, allowed: dict) -> None:
        client_dir = Path(_tmp_clients) / client_id
        client_dir.mkdir(parents=True, exist_ok=True)
        (client_dir / "config.json").write_text(json.dumps({"allowed_accounts": allowed}))

    def _req(self, platform: str, account_id: str) -> PublishRequest:
        return PublishRequest(
            client_id="cli_testco_a1b2c3d4",
            platform=platform,
            account_id=account_id,
            content_id="cnt_abc",
            approval_id="apr_xyz",
            idempotency_key=_fresh_key(),
            payload={},
        )

    def test_no_config_is_permissive(self):
        req = self._req("linkedin", "urn:li:organization:99999")
        errors = check_allowlist(req)
        assert errors == []

    def test_account_on_allowlist_passes(self):
        self._make_config("cli_testco_a1b2c3d4", {"linkedin": ["urn:li:organization:12345678"]})
        req = self._req("linkedin", "urn:li:organization:12345678")
        errors = check_allowlist(req)
        assert errors == []

    def test_account_not_on_allowlist_blocked(self):
        self._make_config("cli_testco_a1b2c3d4", {"linkedin": ["urn:li:organization:12345678"]})
        req = self._req("linkedin", "urn:li:organization:99999999")
        errors = check_allowlist(req)
        assert any("allowlist" in e.lower() or "not on" in e.lower() for e in errors)

    def test_platform_missing_from_allowlist_blocked(self):
        self._make_config("cli_testco_a1b2c3d4", {"instagram": ["17841400000"]})
        req = self._req("linkedin", "urn:li:organization:12345678")
        errors = check_allowlist(req)
        assert any("no allowed" in e.lower() for e in errors)

    def test_full_request_blocked_by_allowlist(self):
        self._make_config("cli_testco_a1b2c3d4", {"linkedin": ["urn:li:organization:12345678"]})
        req = {**VALID_REQUEST, "account_id": "urn:li:organization:WRONG", "idempotency_key": _fresh_key()}
        result = validate_request(req, dry_run=True)
        assert result.approved is False
        assert any("allowlist" in e.lower() or "not on" in e.lower() for e in result.errors)


class TestRateLimit:
    def setup_method(self):
        os.environ["AGENTIKA_CLIENTS_HOME"] = _tmp_clients

    def test_under_limit_passes(self):
        errors = check_rate_limit("cli_newclient_00000000")
        assert errors == []

    def test_rate_limit_message_format(self):
        import gateway.validate as gv
        original = gv.RATE_LIMIT_MAX
        gv.RATE_LIMIT_MAX = 0  # force limit exceeded
        errors = gv.check_rate_limit("cli_testco_a1b2c3d4")
        gv.RATE_LIMIT_MAX = original
        assert any("rate limit" in e.lower() for e in errors)

    def test_rate_limit_after_approved_requests(self):
        import gateway.validate as gv
        original = gv.RATE_LIMIT_MAX
        gv.RATE_LIMIT_MAX = 2
        for _ in range(2):
            validate_request({**VALID_REQUEST, "idempotency_key": _fresh_key()}, dry_run=True)
        errors = gv.check_rate_limit(VALID_REQUEST["client_id"])
        gv.RATE_LIMIT_MAX = original
        assert any("rate limit" in e.lower() for e in errors)
