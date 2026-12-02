"""Pydantic request and response schemas for the BQ76952 REST & WebSocket API."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class WriteModeRequest(BaseModel):
    enabled: bool
    reason: str = "api_request"


class FETEnableRequest(BaseModel):
    enabled: bool
    confirm: bool = False


class ConfirmActionRequest(BaseModel):
    confirm_hazardous: bool = False


class FETOverrideRequest(BaseModel):
    dsg_off: bool = False
    pdsg_off: bool = False
    chg_off: bool = False
    pchg_off: bool = False
    confirm: bool = False


class FETTestRequest(BaseModel):
    target: Literal["CHG", "DSG", "PCHG", "PDSG"]
    confirm_hazardous: bool = False


class BalancingRequest(BaseModel):
    cell_mask: int = Field(ge=0, le=0xFFFF)
    confirm: bool = False


class PowerModeRequest(BaseModel):
    mode: Literal["SLEEP_ENABLE", "SLEEP_DISABLE", "DEEPSLEEP", "EXIT_DEEPSLEEP", "SHUTDOWN", "RESET"]
    confirm_hazardous: bool = False


class LatchRecoverRequest(BaseModel):
    latch: Literal["OCDL", "SCDL", "PTO"]
    confirm: bool = False


class DataMemoryUpdateRequest(BaseModel):
    updates: dict[str, int | float]
    dry_run: bool = True
    verify: bool = True
    force_bounds_override: bool = False


class GGCSVImportRequest(BaseModel):
    csv_text: str
    dry_run: bool = True
    verify: bool = True
    create_backup: bool = True


class CalibrateCellsRequest(BaseModel):
    targets_mv: dict[int, float]
    apply: bool = False
    confirm: bool = False


class CalibrateDividerRequest(BaseModel):
    channel: Literal["PACK", "TOS", "LD"]
    target_userv: float
    apply: bool = False
    confirm: bool = False


class CalibrateBoardOffsetRequest(BaseModel):
    confirm_zero_current: bool = False
    apply: bool = False
    confirm: bool = False


class CalibrateCurrentGainRequest(BaseModel):
    target_ma: float
    apply: bool = False
    confirm: bool = False


class CalibrateTemperatureRequest(BaseModel):
    sensor: str
    target_c: float
    apply: bool = False
    confirm: bool = False


class OTPWriteRequest(BaseModel):
    confirm_hazardous: bool = False
    confirm_irreversible_otp: bool = False


class SecurityTransitionRequest(BaseModel):
    action: Literal["UNSEAL", "FULLACCESS", "SEAL"]
    key_step1: Optional[int] = None
    key_step2: Optional[int] = None
    confirm_hazardous: bool = False


class GenericSuccessResponse(BaseModel):
    ok: bool = True
    data: dict[str, Any] = Field(default_factory=dict)
