"""Register and bitfield decoding engine for BQ76952 status and protection flags."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from bms_backend.protocol.command_engine import CommandEngine
from bms_backend.protocol.subcommand_engine import SubcommandEngine
from bms_backend.utilities.spec_loader import BitfieldSpec, DeviceSpec, load_device_spec

# Mapping from direct register address -> bitfield spec key
_DIRECT_BITFIELD_MAP: dict[int, str] = {
    0x00: "0x00_ControlStatus",
    0x02: "0x02_0x03_SafetyA",
    0x03: "0x02_0x03_SafetyA",
    0x04: "0x04_0x05_SafetyB",
    0x05: "0x04_0x05_SafetyB",
    0x06: "0x06_SafetyAlertC",
    0x07: "0x07_SafetyStatusC",
    0x0A: "0x0A_0x0B_PFA",
    0x0B: "0x0A_0x0B_PFA",
    0x0C: "0x0C_0x0D_PFB",
    0x0D: "0x0C_0x0D_PFB",
    0x0E: "0x0E_PFAlertC",
    0x0F: "0x0F_PFStatusC",
    0x10: "0x10_0x11_PFD",
    0x11: "0x10_0x11_PFD",
    0x12: "0x12_BatteryStatus",
    0x62: "0x62_0x64_0x66_Alarm",
    0x64: "0x62_0x64_0x66_Alarm",
    0x66: "0x62_0x64_0x66_Alarm",
    0x7F: "0x7F_FETStatus",
}


@dataclass(frozen=True)
class DecodedRegister:
    name: str
    address: int
    raw: int
    hex_value: str
    flags: dict[str, Any]
    active_flags: list[str]


class RegisterEngine:
    """Reads direct or subcommand status registers and decodes BQ76952 bitfields."""

    def __init__(
        self,
        command_engine: CommandEngine,
        subcommand_engine: Optional[SubcommandEngine] = None,
        spec: Optional[DeviceSpec] = None,
    ) -> None:
        self._cmd = command_engine
        self._sub = subcommand_engine
        self._spec = spec or command_engine.spec or load_device_spec()

    def decode_value(self, bitfield_key: str, raw_value: int, *, name: str = "", address: int = 0) -> DecodedRegister:
        """Decode an integer register value against a named bitfield specification."""
        bf: BitfieldSpec = self._spec.bitfields[bitfield_key]
        width_hex = 4 if max([*bf.single_bits.keys(), *[m.msb for m in bf.multi_bits], 0]) >= 8 else 2
        return DecodedRegister(
            name=name or bitfield_key,
            address=address,
            raw=raw_value,
            hex_value=f"0x{raw_value:0{width_hex}X}",
            flags=bf.decode(raw_value),
            active_flags=bf.active_flags(raw_value),
        )

    def read_decoded_direct(self, name_or_addr: str | int) -> DecodedRegister:
        """Read a direct status register and decode all documented bitfields."""
        cmd_spec = self._spec.get_direct_command(name_or_addr)
        raw_val = int(self._cmd.read_raw_value(cmd_spec.address))
        bf_key = _DIRECT_BITFIELD_MAP.get(cmd_spec.address)
        if bf_key is None or bf_key not in self._spec.bitfields:
            return DecodedRegister(
                name=cmd_spec.name,
                address=cmd_spec.address,
                raw=raw_val,
                hex_value=f"0x{raw_val:0{cmd_spec.width_bytes * 2}X}",
                flags={},
                active_flags=[],
            )
        return self.decode_value(
            bf_key, raw_val, name=cmd_spec.name, address=cmd_spec.address
        )

    def read_manufacturing_status(self) -> DecodedRegister:
        """Read and decode 0x0057 MANUFACTURINGSTATUS."""
        if self._sub is None:
            raise RuntimeError("SubcommandEngine required to read MANUFACTURINGSTATUS")
        payload = self._sub.execute_read(0x0057)
        raw_val = int.from_bytes(payload[:2], "little")
        return self.decode_value(
            "0x0057_ManufacturingStatus",
            raw_val,
            name="Manufacturing Status",
            address=0x0057,
        )
