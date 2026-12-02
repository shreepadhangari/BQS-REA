"""Integration tests for FastAPI REST routes, auth tokens, safety gating, and lifespans."""

from __future__ import annotations

import asyncio

from bms_backend.api import create_app
from bms_backend.transport import MockI2CTransport
from bms_backend.utilities.config_loader import AppConfig
from tests.conftest import asgi_lifespan, asgi_request


def test_rest_api_telemetry_auth_control_and_config_flow():
    async def _run():
        cfg = AppConfig()
        cfg.i2c.use_mock = True
        cfg.api.api_token = "test-secret-token"
        cfg.safety.start_read_only = True

        mock_t = MockI2CTransport()
        app = create_app(
            config=cfg,
            transport=mock_t,
            start_poller=False,
            calibration_interval_s=0.0,
        )

        async with asgi_lifespan(app):
            r_health = await asgi_request(app, "GET", "/api/v1/health")
            assert r_health.status_code == 200
            assert r_health.json()["write_mode_enabled"] is False

            r_info = await asgi_request(app, "GET", "/api/v1/device/info")
            assert r_info.status_code == 200
            assert r_info.json()["device_number_hex"] == "0x7695"

            r_tel = await asgi_request(app, "GET", "/api/v1/telemetry?live=true")
            assert r_tel.status_code == 200
            tel = r_tel.json()
            assert len(tel["voltages"]["cells_mv"]) == 16
            assert tel["power"]["source"] == "APPLICATION_DERIVED"

            # Unauthenticated mutating route -> 401
            r_no_auth = await asgi_request(
                app, "POST", "/api/v1/control/write-mode", json_body={"enabled": True}
            )
            assert r_no_auth.status_code == 401

            headers = {"X-BMS-Token": "test-secret-token"}

            # Authenticated FET off while still in READ_ONLY_MODE -> 403 SafetyLockError
            r_locked = await asgi_request(
                app, "POST", "/api/v1/control/fets/all-off", headers=headers
            )
            assert r_locked.status_code == 403

            # Unlock write mode cleanly
            r_unlock = await asgi_request(
                app,
                "POST",
                "/api/v1/control/write-mode",
                json_body={"enabled": True, "reason": "pytest"},
                headers=headers,
            )
            assert r_unlock.status_code == 200
            assert r_unlock.json()["write_mode_enabled"] is True

            # Parameter search + write + verify
            r_list = await asgi_request(app, "GET", "/api/v1/config/parameters?q=COV")
            assert r_list.status_code == 200
            assert r_list.json()["count"] >= 1

            r_upd = await asgi_request(
                app,
                "POST",
                "/api/v1/config/parameters",
                json_body={"updates": {"Protections:COV:Threshold": 81}, "dry_run": False},
                headers=headers,
            )
            assert r_upd.status_code == 200
            assert r_upd.json()["changes"][0]["new_value"] == 81

            # OTP without double confirm -> 403
            r_otp = await asgi_request(
                app,
                "POST",
                "/api/v1/diagnostics/otp-write",
                json_body={"confirm_hazardous": True, "confirm_irreversible_otp": False},
                headers=headers,
            )
            assert r_otp.status_code == 403

            # Calibration preview over REST
            r_cal = await asgi_request(
                app,
                "POST",
                "/api/v1/calibration/cells",
                json_body={"targets_mv": {"1": 3660.0}, "apply": False},
                headers=headers,
            )
            assert r_cal.status_code == 200
            assert r_cal.json()["results"][0]["applied"] is False

    asyncio.run(_run())
