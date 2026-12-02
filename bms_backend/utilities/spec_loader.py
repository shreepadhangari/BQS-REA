"""Machine-readable BQ76952 specification loader backed by Phase 1 spec map JSON."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

DEFAULT_SPEC_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "bq76952_spec_map.json"
)


@dataclass(frozen=True)
class DirectCommandSpec:
    address: int
    name: str
    log_caption: str
    width_bytes: int
    data_type: str
    signed: bool
    endianness: str
    scale: float
    offset: float
    unit: str
    access: str
    scale_spec: str = "1.0"
    write_quirk: Optional[str] = None
    provenance: str = ""


def _parse_direct_scale(raw_scale: Any) -> tuple[float, str]:
    if isinstance(raw_scale, (int, float)):
        return float(raw_scale), str(raw_scale)
    return 1.0, str(raw_scale)


@dataclass(frozen=True)
class SubcommandSpec:
    code: int
    name: str
    mode: str
    payload_len: int
    endianness: str
    sealed_access: bool
    delay_ms: int
    hazardous: bool
    description: str = ""
    fields: str = ""
    provenance: str = ""


@dataclass(frozen=True)
class DataMemoryParamSpec:
    address: int
    param_class: str
    subclass: str
    name: str
    data_type: str
    width_bytes: int
    signed: bool
    endianness: str
    scale: float
    offset: float
    unit: str
    default: float | int
    min_value: float | int
    max_value: float | int
    writable: bool
    requires_cfgupdate: bool
    notes: str = ""
    provenance: str = ""

    @property
    def full_key(self) -> tuple[str, str, str]:
        return (self.param_class, self.subclass, self.name)


@dataclass(frozen=True)
class MultiBitFieldSpec:
    lsb: int
    msb: int
    name: str
    values: dict[int, str]


@dataclass(frozen=True)
class BitfieldSpec:
    key: str
    single_bits: dict[int, str] = field(default_factory=dict)
    multi_bits: tuple[MultiBitFieldSpec, ...] = ()

    def decode(self, value: int) -> dict[str, Any]:
        """Decode an integer register value into named boolean flags and multi-bit enums."""
        decoded: dict[str, Any] = {}
        for bit_idx in sorted(self.single_bits):
            decoded[self.single_bits[bit_idx]] = bool((value >> bit_idx) & 0x01)
        for mb in self.multi_bits:
            width = mb.msb - mb.lsb + 1
            mask = (1 << width) - 1
            raw_field = (value >> mb.lsb) & mask
            decoded[mb.name] = mb.values.get(raw_field, f"UNKNOWN_{raw_field}")
            decoded[f"{mb.name}_raw"] = raw_field
        return decoded

    def active_flags(self, value: int) -> list[str]:
        """Return list of active 1-bit flag names."""
        return [
            name
            for bit_idx, name in sorted(self.single_bits.items())
            if (value >> bit_idx) & 0x01
        ]


class DeviceSpec:
    """Indexed container for BQ76952 commands, subcommands, Data Memory, and bitfields."""

    def __init__(self, raw: dict[str, Any]) -> None:
        self.raw = raw
        self.metadata: dict[str, Any] = raw["metadata"]
        self.i2c_protocol: dict[str, Any] = raw["i2c_protocol"]
        self.mac_protocol: dict[str, Any] = raw["mac_protocol"]
        self.calibration_routines: dict[str, Any] = raw["calibration_routines"]
        self.gg_csv_format: dict[str, Any] = raw["gg_csv_format"]
        self.polling_recommendations: dict[str, Any] = raw["polling_recommendations"]
        self.safety_and_write_gating: dict[str, Any] = raw["safety_and_write_gating"]

        self.direct_commands: tuple[DirectCommandSpec, ...] = tuple(
            DirectCommandSpec(
                address=int(item["address"], 16),
                name=item["name"],
                log_caption=item.get("log_caption", item["name"]),
                width_bytes=int(item["width_bytes"]),
                data_type=item["type"],
                signed=bool(item["signed"]),
                endianness=item.get("endianness", "little"),
                scale=_parse_direct_scale(item.get("scale", 1.0))[0],
                offset=float(item.get("offset", 0.0)),
                unit=item.get("unit", ""),
                access=item.get("access", "R"),
                scale_spec=_parse_direct_scale(item.get("scale", 1.0))[1],
                write_quirk=item.get("write_quirk"),
                provenance=item.get("provenance", ""),
            )
            for item in raw["direct_commands"]
        )
        self.direct_by_addr: dict[int, DirectCommandSpec] = {
            c.address: c for c in self.direct_commands
        }
        self.direct_by_name: dict[str, DirectCommandSpec] = {}
        for c in self.direct_commands:
            self.direct_by_name[c.name.lower()] = c
            self.direct_by_name[c.log_caption.lower()] = c

        self.subcommands: tuple[SubcommandSpec, ...] = tuple(
            SubcommandSpec(
                code=int(item["code"], 16),
                name=item["name"],
                mode=item["mode"],
                payload_len=int(item["payload_len"]),
                endianness=item.get("endianness", "little"),
                sealed_access=bool(item["sealed_access"]),
                delay_ms=int(item["delay_ms"]),
                hazardous=bool(item["hazardous"]),
                description=item.get("description", ""),
                fields=item.get("fields", ""),
                provenance=item.get("provenance", ""),
            )
            for item in raw["subcommands"]
        )
        self.subcmd_by_code: dict[int, SubcommandSpec] = {
            s.code: s for s in self.subcommands
        }
        self.subcmd_by_name: dict[str, SubcommandSpec] = {
            s.name.upper(): s for s in self.subcommands
        }

        self.data_memory_params: tuple[DataMemoryParamSpec, ...] = tuple(
            DataMemoryParamSpec(
                address=int(item["address_int"]),
                param_class=item["class"],
                subclass=item["subclass"],
                name=item["name"],
                data_type=item["type"],
                width_bytes=int(item["width_bytes"]),
                signed=bool(item["signed"]),
                endianness=item.get("endianness", "little"),
                scale=float(item.get("scale", 1.0)),
                offset=float(item.get("offset", 0.0)),
                unit=item.get("unit", ""),
                default=item["default"],
                min_value=item["min"],
                max_value=item["max"],
                writable=bool(item["writable"]),
                requires_cfgupdate=bool(item["requires_cfgupdate"]),
                notes=item.get("notes", ""),
                provenance=item.get("provenance", ""),
            )
            for item in raw["data_memory_parameters"]
        )
        self.dm_by_addr: dict[int, DataMemoryParamSpec] = {
            p.address: p for p in self.data_memory_params
        }
        self.dm_by_key: dict[tuple[str, str, str], DataMemoryParamSpec] = {
            (p.param_class.lower(), p.subclass.lower(), p.name.lower()): p
            for p in self.data_memory_params
        }
        self.dm_by_name: dict[str, list[DataMemoryParamSpec]] = {}
        for p in self.data_memory_params:
            self.dm_by_name.setdefault(p.name.lower(), []).append(p)

        self.bitfields: dict[str, BitfieldSpec] = {}
        for key, bf_def in raw["bitfields"].items():
            single_bits: dict[int, str] = {}
            multi_bits: list[MultiBitFieldSpec] = []
            for bit_key, target in bf_def.items():
                if ":" in bit_key:
                    msb_s, lsb_s = bit_key.split(":", 1)
                    multi_bits.append(
                        MultiBitFieldSpec(
                            lsb=int(lsb_s),
                            msb=int(msb_s),
                            name=target["name"],
                            values={int(k): str(v) for k, v in target["values"].items()},
                        )
                    )
                else:
                    single_bits[int(bit_key)] = str(target)
            self.bitfields[key] = BitfieldSpec(
                key=key,
                single_bits=single_bits,
                multi_bits=tuple(multi_bits),
            )

    def get_direct_command(self, name_or_addr: str | int) -> DirectCommandSpec:
        if isinstance(name_or_addr, int):
            if name_or_addr not in self.direct_by_addr:
                raise KeyError(f"Unknown direct command register: 0x{name_or_addr:02X}")
            return self.direct_by_addr[name_or_addr]
        key = name_or_addr.strip().lower()
        if key.startswith("0x"):
            return self.get_direct_command(int(key, 16))
        if key not in self.direct_by_name:
            raise KeyError(f"Unknown direct command name: {name_or_addr}")
        return self.direct_by_name[key]

    def get_subcommand(self, name_or_code: str | int) -> SubcommandSpec:
        if isinstance(name_or_code, int):
            if name_or_code not in self.subcmd_by_code:
                raise KeyError(f"Unknown subcommand code: 0x{name_or_code:04X}")
            return self.subcmd_by_code[name_or_code]
        key = name_or_code.strip()
        if key.lower().startswith("0x"):
            return self.get_subcommand(int(key, 16))
        upper = key.upper()
        if upper not in self.subcmd_by_name:
            raise KeyError(f"Unknown subcommand name: {name_or_code}")
        return self.subcmd_by_name[upper]

    def get_dm_param(
        self,
        identifier: str | int,
        *,
        param_class: Optional[str] = None,
        subclass: Optional[str] = None,
    ) -> DataMemoryParamSpec:
        if isinstance(identifier, int):
            if identifier not in self.dm_by_addr:
                raise KeyError(f"Unknown Data Memory address: 0x{identifier:04X}")
            return self.dm_by_addr[identifier]
        ident = identifier.strip()
        if ident.lower().startswith("0x"):
            return self.get_dm_param(int(ident, 16))
        if param_class is None and subclass is None and ident.count(":") == 2:
            c_part, s_part, n_part = (x.strip() for x in ident.split(":", 2))
            param_class, subclass, ident = c_part, s_part, n_part
        if param_class is not None and subclass is not None:
            key = (param_class.strip().lower(), subclass.strip().lower(), ident.lower())
            if key in self.dm_by_key:
                return self.dm_by_key[key]
        matches = self.dm_by_name.get(ident.lower(), [])
        if subclass is not None:
            matches = [m for m in matches if m.subclass.lower() == subclass.strip().lower()]
        if param_class is not None:
            matches = [m for m in matches if m.param_class.lower() == param_class.strip().lower()]
        if not matches:
            raise KeyError(f"Unknown Data Memory parameter: {identifier}")
        if len(matches) > 1:
            choices = ", ".join(
                f"{m.param_class}/{m.subclass}/0x{m.address:04X}" for m in matches
            )
            raise KeyError(
                f"Ambiguous Data Memory parameter '{identifier}'; matches: {choices}"
            )
        return matches[0]


@lru_cache(maxsize=4)
def load_device_spec(path: Optional[str | Path] = None) -> DeviceSpec:
    """Load and index the BQ76952 device specification JSON."""
    env_path = os.environ.get("BMS_SPEC_PATH")
    target = Path(path) if path is not None else Path(env_path) if env_path else DEFAULT_SPEC_PATH
    with target.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return DeviceSpec(raw)
