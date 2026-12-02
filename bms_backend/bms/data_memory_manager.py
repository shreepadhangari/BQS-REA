"""High-level Data Memory search, snapshot backup, atomic apply, and verification."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

from bms_backend.device.bq76952 import BQ76952
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME
from bms_backend.utilities.spec_loader import DataMemoryParamSpec

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)


@dataclass(frozen=True)
class DataMemoryReadResult:
    address_hex: str
    address: int
    param_class: str
    subclass: str
    name: str
    data_type: str
    value: int | float | bytes
    unit: str
    default: int | float
    min_value: int | float
    max_value: int | float
    writable: bool


@dataclass(frozen=True)
class DataMemoryWriteChange:
    address_hex: str
    name: str
    old_value: int | float | bytes
    new_value: int | float
    applied: bool


class DataMemoryManager:
    """High-level BQStudio-equivalent Data Memory inspector and atomic writer."""

    def __init__(self, device: BQ76952) -> None:
        self._device = device

    def list_parameters(
        self,
        *,
        param_class: Optional[str] = None,
        subclass: Optional[str] = None,
        query: Optional[str] = None,
    ) -> list[DataMemoryParamSpec]:
        """Filter the 272+ parameter specification catalog."""
        params = self._device.spec.data_memory_params
        if param_class:
            cls_l = param_class.strip().lower()
            params = tuple(p for p in params if p.param_class.lower() == cls_l)
        if subclass:
            sub_l = subclass.strip().lower()
            params = tuple(p for p in params if p.subclass.lower() == sub_l)
        if query:
            q_l = query.strip().lower()
            params = tuple(
                p
                for p in params
                if q_l in p.name.lower()
                or q_l in p.subclass.lower()
                or q_l in f"0x{p.address:04x}"
            )
        return list(params)

    def read_parameter(
        self,
        identifier: str | int,
        *,
        param_class: Optional[str] = None,
        subclass: Optional[str] = None,
    ) -> DataMemoryReadResult:
        """Read a single Data Memory parameter with full metadata."""
        spec_p, val = self._device.data_memory.read_param(
            identifier, param_class=param_class, subclass=subclass
        )
        return DataMemoryReadResult(
            address_hex=f"0x{spec_p.address:04X}",
            address=spec_p.address,
            param_class=spec_p.param_class,
            subclass=spec_p.subclass,
            name=spec_p.name,
            data_type=spec_p.data_type,
            value=val,
            unit=spec_p.unit,
            default=spec_p.default,
            min_value=spec_p.min_value,
            max_value=spec_p.max_value,
            writable=spec_p.writable,
        )

    def read_all(self) -> list[DataMemoryReadResult]:
        """Read every documented Data Memory parameter from device RAM."""
        return [self.read_parameter(p.address) for p in self._device.spec.data_memory_params]

    def write_parameters(
        self,
        updates: dict[str | int, int | float],
        *,
        dry_run: bool = False,
        verify: bool = True,
        force_bounds_override: bool = False,
    ) -> list[DataMemoryWriteChange]:
        """Atomically preview or apply parameter updates inside CONFIG_UPDATE."""
        resolved: list[tuple[DataMemoryParamSpec, int | float, Any]] = []
        for ident, new_val in updates.items():
            param, old_val = self._device.data_memory.read_param(ident)
            resolved.append((param, new_val, old_val))

        if dry_run:
            return [
                DataMemoryWriteChange(
                    address_hex=f"0x{p.address:04X}",
                    name=f"{p.param_class}:{p.subclass}:{p.name}",
                    old_value=old_val,
                    new_value=new_val,
                    applied=False,
                )
                for p, new_val, old_val in resolved
            ]

        self._device.require_write_mode("WRITE_DATA_MEMORY")
        changes: list[DataMemoryWriteChange] = []
        with self._device.config_update():
            for p, new_val, old_val in resolved:
                self._device.data_memory.write_param(
                    p.address,
                    new_val,
                    verify=verify,
                    force_bounds_override=force_bounds_override,
                )
                changes.append(
                    DataMemoryWriteChange(
                        address_hex=f"0x{p.address:04X}",
                        name=f"{p.param_class}:{p.subclass}:{p.name}",
                        old_value=old_val,
                        new_value=new_val,
                        applied=True,
                    )
                )
        self._device.invalidate_cached_units()
        audit_logger.info("Applied %d Data Memory updates cleanly", len(changes))
        return changes
