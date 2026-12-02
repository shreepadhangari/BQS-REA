"""Stateful hardware-faithful mock BQ76952 I2C transport for offline testing."""

from __future__ import annotations

import struct
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

from bms_backend.protocol.checksum import (
    MAC_BUFFER_MAX_BYTES,
    MAC_CHECKSUM_REG,
    MAC_CMD_LO_REG,
    MAC_LENGTH_REG,
    compute_mac_checksum,
)
from bms_backend.protocol.codecs import encode_physical_value
from bms_backend.protocol.crc import (
    CRC8_TABLE,
    build_crc_write_payload,
    crc8_compute,
    verify_and_strip_crc_read_payload,
)
from bms_backend.transport.base import BaseI2CTransport, TransportStats
from bms_backend.exceptions import (
    I2CNackError,
    I2CTimeoutError,
    TransportClosedError,
)
from bms_backend.utilities.spec_loader import DeviceSpec, load_device_spec


@dataclass
class MockFaultConfig:
    """Fault injection controls for testing recovery, safety gates, and checksum checks."""

    crc_corrupt_next_reads: int = 0
    nack_next_reads: int = 0
    timeout_next_reads: int = 0
    mac_busy_polls: int = 0
    mac_bad_checksum_once: bool = False
    force_otp_blocked: bool = False
    otp_fail_mask: int = 0x00  # e.g. 0x04 = HT, 0x02 = LV, 0x20 = LOCK
    short_read_once: bool = False


@dataclass
class MockDeviceState:
    """Mutable simulated BQ76952 silicon state."""

    cell_mv: list[int] = field(default_factory=lambda: [3650 + i * 2 for i in range(16)])
    pack_pin_10mv: int = 5862
    ld_pin_10mv: int = 5858
    cc2_current_ma: int = -1250
    cc1_current_ma: int = -1248
    cc3_current_ma: int = -1252
    int_temp_0p1k: int = 2982  # 25.05 C
    ts1_temp_0p1k: int = 2992  # 26.05 C
    ts2_temp_0p1k: int = 2988
    ts3_temp_0p1k: int = 2985
    cfetoff_temp_0p1k: int = 2980
    dfetoff_temp_0p1k: int = 2980
    alert_temp_0p1k: int = 2980
    hdq_temp_0p1k: int = 2980
    dchg_temp_0p1k: int = 2980
    ddsg_temp_0p1k: int = 2980
    vreg18_counts: int = 29500
    vss_counts: int = 12
    accum_charge_int: int = -120
    accum_charge_frac: int = 500000
    accum_time_s: int = 3600

    # Status registers
    control_status: int = 0x0001  # LD_ON=1
    safety_alert_a: int = 0x00
    safety_status_a: int = 0x00
    safety_alert_b: int = 0x00
    safety_status_b: int = 0x00
    safety_alert_c: int = 0x00
    safety_status_c: int = 0x00
    pf_alert_a: int = 0x00
    pf_status_a: int = 0x00
    pf_alert_b: int = 0x00
    pf_status_b: int = 0x00
    pf_alert_c: int = 0x00
    pf_status_c: int = 0x00
    pf_alert_d: int = 0x00
    pf_status_d: int = 0x00

    battery_status: int = 0x0184  # SEC=01 (FULLACCESS), OTPB=1, SLEEP_EN=1
    alarm_status: int = 0x0080  # FULLSCAN=1
    alarm_raw_status: int = 0x0080
    alarm_enable: int = 0xF800
    fet_status: int = 0x05  # CHG_FET=1, DSG_FET=1
    manufacturing_status: int = 0x0050  # FET_EN=1, PF_EN=1

    # Subcommand states
    cb_active_cells: int = 0x0000
    cb_set_lvl_mv: int = 0
    cb_cell_times_s: list[int] = field(default_factory=lambda: [0] * 16)
    fet_control_override: int = 0x00  # 0x0097
    reg12_control: int = 0x00
    deep_sleep: bool = False
    sleep_mode: bool = False
    shutdown: bool = False
    all_fets_forced_off: bool = False
    fuse_blown: bool = False
    cal_counter: int = 1
    manu_data: bytes = b"\x00" * 32
    unseal_key: int = 0x36720414
    fullaccess_key: int = 0xFFFFFFFF


class MockI2CTransport(BaseI2CTransport):
    """In-memory BQ76952 chip simulator implementing direct I2C, CRC-8, MAC, and DM."""

    def __init__(
        self,
        address: int = 0x08,
        *,
        crc_enabled: bool = False,
        spec: Optional[DeviceSpec] = None,
        state: Optional[MockDeviceState] = None,
        faults: Optional[MockFaultConfig] = None,
    ) -> None:
        self._address = address
        self._crc_enabled = crc_enabled
        self._spec = spec or load_device_spec()
        self.state = state or MockDeviceState()
        self.faults = faults or MockFaultConfig()

        self._lock = threading.RLock()
        self._is_open = False
        self._stats = TransportStats()

        # Quirk tracking: writing 0x00 echoes 0xFFA5 on next 0x00 read
        self._control_status_quirk_armed = False

        # MAC staging buffers 0x3E..0x61
        self._mac_buf = bytearray(36)
        self._mac_busy_remaining = 0
        self._mac_pending_write_len = 0

        # Data Memory byte map initialized from specification defaults
        self.data_memory: dict[int, int] = {}
        self._init_data_memory_defaults()

    def _init_data_memory_defaults(self) -> None:
        for param in self._spec.data_memory_params:
            raw_bytes = encode_physical_value(
                param.default,
                param.data_type,
                param.width_bytes,
                endianness=param.endianness,
                scale=param.scale,
                offset=param.offset,
            )
            for idx, b in enumerate(raw_bytes):
                self.data_memory[param.address + idx] = b

    @property
    def address(self) -> int:
        return self._address

    @property
    def crc_enabled(self) -> bool:
        with self._lock:
            return self._crc_enabled

    @property
    def is_open(self) -> bool:
        with self._lock:
            return self._is_open

    def set_crc_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._crc_enabled = bool(enabled)

    def open(self) -> None:
        with self._lock:
            self._is_open = True

    def close(self) -> None:
        with self._lock:
            self._is_open = False

    def get_stats(self) -> TransportStats:
        with self._lock:
            return TransportStats(
                reads=self._stats.reads,
                writes=self._stats.writes,
                retries=self._stats.retries,
                crc_errors=self._stats.crc_errors,
                nacks=self._stats.nacks,
                timeouts=self._stats.timeouts,
                last_error=self._stats.last_error,
            )

    def read_register(self, reg: int, length: int, *, idempotent: bool = True) -> bytes:
        _ = idempotent
        if not (0x00 <= reg <= 0xFF) or length < 1:
            raise ValueError(f"Invalid read args reg=0x{reg:02X} length={length}")

        with self._lock:
            if not self._is_open:
                raise TransportClosedError("MockI2CTransport is closed", address=self._address)

            if self.faults.nack_next_reads > 0:
                self.faults.nack_next_reads -= 1
                self._stats.nacks += 1
                raise I2CNackError(f"Simulated I2C NACK at 0x{reg:02X}", address=self._address, register=reg)

            if self.faults.timeout_next_reads > 0:
                self.faults.timeout_next_reads -= 1
                self._stats.timeouts += 1
                raise I2CTimeoutError(f"Simulated I2C timeout at 0x{reg:02X}", address=self._address, register=reg)

            if self.state.shutdown:
                self._stats.nacks += 1
                raise I2CNackError("Device is in SHUTDOWN state", address=self._address, register=reg)

            payload = self._read_raw_chip_bytes(reg, length)
            self._stats.reads += 1

            if self.faults.short_read_once and length > 1:
                self.faults.short_read_once = False
                payload = payload[:-1]

            if self._crc_enabled:
                wire = self._encode_mock_crc_read(reg, payload)
                if self.faults.crc_corrupt_next_reads > 0:
                    self.faults.crc_corrupt_next_reads -= 1
                    wire_mut = bytearray(wire)
                    wire_mut[1] ^= 0xFF
                    wire = bytes(wire_mut)
                try:
                    return verify_and_strip_crc_read_payload(self._address, reg, wire, length)
                except Exception:
                    self._stats.crc_errors += 1
                    raise

            return payload

    def write_register(self, reg: int, data: bytes, *, idempotent: bool = False) -> None:
        _ = idempotent
        if not (0x00 <= reg <= 0xFF):
            raise ValueError(f"Invalid write register 0x{reg:02X}")

        with self._lock:
            if not self._is_open:
                raise TransportClosedError("MockI2CTransport is closed", address=self._address)

            if self._crc_enabled:
                # Exercise full wire CRC encoding & verification roundtrip
                wire = build_crc_write_payload(self._address, reg, data)
                self._verify_wire_write_crc(reg, wire)

            self._stats.writes += 1
            self._handle_write(reg, bytes(data))

    def _encode_mock_crc_read(self, reg: int, data: bytes) -> bytes:
        addr_w = (self._address << 1) & 0xFE
        addr_r = addr_w | 0x01
        out = bytearray()
        if data:
            out.append(data[0])
            out.append(crc8_compute([addr_w, reg & 0xFF, addr_r, data[0]]))
            for b in data[1:]:
                out.append(b)
                out.append(CRC8_TABLE[b])
        return bytes(out)

    def _verify_wire_write_crc(self, reg: int, wire: bytes) -> None:
        if len(wire) <= 1:
            return
        data_bytes = wire[1:]
        assert len(data_bytes) % 2 == 0
        addr_w = (self._address << 1) & 0xFE
        d0, c0 = data_bytes[0], data_bytes[1]
        assert crc8_compute([addr_w, reg & 0xFF, d0]) == c0
        for i in range(2, len(data_bytes), 2):
            assert CRC8_TABLE[data_bytes[i]] == data_bytes[i + 1]

    def _read_raw_chip_bytes(self, reg: int, length: int) -> bytes:
        out = bytearray()
        idx = 0
        while idx < length:
            cur_reg = reg + idx
            if 0x3E <= cur_reg <= 0x61:
                if cur_reg == 0x3E and self._mac_busy_remaining > 0:
                    self._mac_busy_remaining -= 1
                    val_pair = b"\xFF\xFF"
                    take = min(2, length - idx)
                    out.extend(val_pair[:take])
                    idx += take
                    continue
                out.append(self._mac_buf[cur_reg - 0x3E])
                idx += 1
            else:
                word_reg, reg_bytes = self._lookup_direct_register(cur_reg)
                offset_in_reg = cur_reg - word_reg
                take = min(len(reg_bytes) - offset_in_reg, length - idx)
                out.extend(reg_bytes[offset_in_reg : offset_in_reg + take])
                idx += take
        return bytes(out)

    def _lookup_direct_register(self, reg: int) -> tuple[int, bytes]:
        s = self.state
        # 2-byte aligned registers
        if reg in (0x00, 0x01):
            if self._control_status_quirk_armed:
                self._control_status_quirk_armed = False
                return 0x00, struct.pack("<H", 0xFFA5)
            return 0x00, struct.pack("<H", s.control_status)
        if reg in (0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x11):
            single_map = {
                0x02: s.safety_alert_a,
                0x03: s.safety_status_a,
                0x04: s.safety_alert_b,
                0x05: s.safety_status_b,
                0x06: s.safety_alert_c,
                0x07: s.safety_status_c,
                0x0A: s.pf_alert_a,
                0x0B: s.pf_status_a,
                0x0C: s.pf_alert_b,
                0x0D: s.pf_status_b,
                0x0E: s.pf_alert_c,
                0x0F: s.pf_status_c,
                0x10: s.pf_alert_d,
                0x11: s.pf_status_d,
            }
            return reg, bytes([single_map[reg] & 0xFF])
        if reg in (0x12, 0x13):
            return 0x12, struct.pack("<H", s.battery_status)
        if 0x14 <= reg <= 0x33:
            cell_idx = (reg - 0x14) // 2
            base = 0x14 + cell_idx * 2
            return base, struct.pack("<h", s.cell_mv[cell_idx])
        if reg in (0x34, 0x35):
            stack_10mv = int(round(sum(s.cell_mv) / 10.0))
            return 0x34, struct.pack("<h", stack_10mv)
        if reg in (0x36, 0x37):
            return 0x36, struct.pack("<h", s.pack_pin_10mv)
        if reg in (0x38, 0x39):
            return 0x38, struct.pack("<h", s.ld_pin_10mv)
        if reg in (0x3A, 0x3B):
            return 0x3A, struct.pack("<h", s.cc2_current_ma)
        if reg in (0x62, 0x63):
            return 0x62, struct.pack("<H", s.alarm_status)
        if reg in (0x64, 0x65):
            return 0x64, struct.pack("<H", s.alarm_raw_status)
        if reg in (0x66, 0x67):
            return 0x66, struct.pack("<H", s.alarm_enable)

        temp_regs = {
            0x68: s.int_temp_0p1k,
            0x6A: s.cfetoff_temp_0p1k,
            0x6C: s.dfetoff_temp_0p1k,
            0x6E: s.alert_temp_0p1k,
            0x70: s.ts1_temp_0p1k,
            0x72: s.ts2_temp_0p1k,
            0x74: s.ts3_temp_0p1k,
            0x76: s.hdq_temp_0p1k,
            0x78: s.dchg_temp_0p1k,
            0x7A: s.ddsg_temp_0p1k,
        }
        base_even = reg & 0xFE
        if base_even in temp_regs:
            return base_even, struct.pack("<h", temp_regs[base_even])
        if reg == 0x7F:
            return 0x7F, bytes([s.fet_status & 0xFF])
        return reg, b"\x00"

    def _handle_write(self, reg: int, data: bytes) -> None:
        s = self.state
        if reg == 0x00:
            self._control_status_quirk_armed = True
            return
        if reg == 0x62 and len(data) == 2:
            clear_mask = struct.unpack("<H", data)[0]
            s.alarm_status &= ~clear_mask
            return
        if reg == 0x66 and len(data) == 2:
            s.alarm_enable = struct.unpack("<H", data)[0]
            return

        if 0x3E <= reg <= 0x61:
            start = reg - 0x3E
            if start + len(data) > 36:
                raise ValueError("MAC buffer write overflow past 0x61")
            for idx, b in enumerate(data):
                self._mac_buf[start + idx] = b

            if reg == MAC_CMD_LO_REG and len(data) == 2:
                cmd = data[0] | (data[1] << 8)
                self._execute_mac_subcommand_or_dm_read(cmd)
            elif reg == MAC_CMD_LO_REG and len(data) > 2:
                self._mac_pending_write_len = len(data) - 2
            elif reg == MAC_CHECKSUM_REG and len(data) == 2:
                rx_chk = data[0]
                rx_len = data[1]
                payload_len = rx_len - 4
                cmd_lo, cmd_hi = self._mac_buf[0], self._mac_buf[1]
                cmd = cmd_lo | (cmd_hi << 8)
                payload = bytes(self._mac_buf[2 : 2 + max(0, payload_len)])
                expected_chk = compute_mac_checksum(cmd_lo, cmd_hi, payload)
                if rx_chk == expected_chk and 4 <= rx_len <= 36:
                    self._execute_mac_write(cmd, payload)
            return

    def _is_cfgupdate(self) -> bool:
        return bool(self.state.battery_status & 0x0001)

    def _set_cfgupdate(self, enabled: bool) -> None:
        if enabled:
            self.state.battery_status |= 0x0001
        else:
            self.state.battery_status &= ~0x0001

    def _set_mac_response(self, cmd: int, payload: bytes) -> None:
        assert len(payload) <= MAC_BUFFER_MAX_BYTES
        cmd_lo = cmd & 0xFF
        cmd_hi = (cmd >> 8) & 0xFF
        self._mac_buf[0] = cmd_lo
        self._mac_buf[1] = cmd_hi
        for idx in range(MAC_BUFFER_MAX_BYTES):
            self._mac_buf[2 + idx] = payload[idx] if idx < len(payload) else 0x00

        chk = compute_mac_checksum(cmd_lo, cmd_hi, payload)
        if self.faults.mac_bad_checksum_once:
            self.faults.mac_bad_checksum_once = False
            chk ^= 0xFF
        self._mac_buf[34] = chk
        self._mac_buf[35] = 4 + len(payload)
        self._mac_busy_remaining = self.faults.mac_busy_polls

    def _execute_mac_subcommand_or_dm_read(self, cmd: int) -> None:
        s = self.state

        if 0x9000 <= cmd <= 0x9FFF:
            # Data Memory read always fills 32 bytes from cmd..cmd+31
            block = bytes(self.data_memory.get(cmd + i, 0x00) for i in range(32))
            self._set_mac_response(cmd, block)
            return

        if cmd == 0x0001:  # DEVICE_NUMBER
            self._set_mac_response(cmd, struct.pack("<H", 0x7695))
        elif cmd == 0x0002:  # FW_VERSION (6B big-endian)
            self._set_mac_response(cmd, bytes([0x76, 0x95, 0x00, 0x36, 0x00, 0x39]))
        elif cmd == 0x0003:  # HW_VERSION
            self._set_mac_response(cmd, struct.pack("<H", 0x00A4))
        elif cmd in (0x0004, 0x0005, 0x0009):  # IROM_SIG, STATIC_CFG_SIG, DROM_SIG
            self._set_mac_response(cmd, struct.pack("<H", 0xA55A))
        elif cmd == 0x000E:  # EXIT_DEEPSLEEP
            s.deep_sleep = False
            s.control_status &= ~0x0004
            self._set_mac_response(cmd, b"")
        elif cmd == 0x000F:  # DEEPSLEEP
            s.deep_sleep = True
            s.control_status |= 0x0004
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0010:  # SHUTDOWN
            s.shutdown = True
            s.fet_status &= ~0x0F
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0011:  # SLEEP
            s.sleep_mode = True
            s.battery_status |= 0x8000
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0012:  # RESET
            self._init_data_memory_defaults()
            self._set_cfgupdate(False)
            s.all_fets_forced_off = False
            s.sleep_mode = False
            s.deep_sleep = False
            s.shutdown = False
            self._set_mac_response(cmd, b"")
        elif cmd == 0x001D:  # FUSE_TOGGLE
            s.fuse_blown = not s.fuse_blown
            if s.fuse_blown:
                s.battery_status |= 0x0400
            else:
                s.battery_status &= ~0x0400
            self._set_mac_response(cmd, b"")
        elif cmd == 0x001C:  # PDSGTEST
            s.manufacturing_status ^= 0x0020
            self._set_mac_response(cmd, b"")
        elif cmd == 0x001E:  # PCHGTEST
            s.manufacturing_status ^= 0x0001
            self._set_mac_response(cmd, b"")
        elif cmd == 0x001F:  # CHGTEST
            s.manufacturing_status ^= 0x0002
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0020:  # DSGTEST
            s.manufacturing_status ^= 0x0004
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0022:  # FET_ENABLE
            s.manufacturing_status ^= 0x0010
            self._refresh_fet_status()
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0024:  # PF_ENABLE
            s.manufacturing_status ^= 0x0040
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0029:  # PF_RESET
            s.pf_alert_a = s.pf_status_a = 0
            s.pf_alert_b = s.pf_status_b = 0
            s.pf_alert_c = s.pf_status_c = 0
            s.pf_alert_d = s.pf_status_d = 0
            s.battery_status &= ~0x1000
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0030:  # SEAL
            # SEC1:SEC0 -> 11 (SEALED)
            s.battery_status = (s.battery_status & ~0x0300) | (0x03 << 8)
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0035:  # SECURITY_KEYS read
            self._set_mac_response(cmd, struct.pack("<II", s.unseal_key, s.fullaccess_key))
        elif cmd == 0x0053:  # SAVED_PF_STATUS
            self._set_mac_response(
                cmd,
                bytes([s.pf_status_a, s.pf_status_b, s.pf_status_c, s.pf_status_d, 0x00]),
            )
        elif cmd == 0x0057:  # MANUFACTURINGSTATUS
            self._set_mac_response(cmd, struct.pack("<H", s.manufacturing_status))
        elif cmd == 0x0070:  # MANU_DATA
            self._set_mac_response(cmd, s.manu_data)
        elif cmd in (0x0071, 0x0072, 0x0073, 0x0074):  # DASTATUS1..4
            block_idx = cmd - 0x0071
            start_cell = block_idx * 4
            buf = bytearray()
            for idx in range(4):
                # Real BQ76952 DASTATUS1..4 reports ~185 uV/count (nominal gain ~12143) << 8
                adc_16 = int(round((s.cell_mv[start_cell + idx] * 65536.0) / 12143.0))
                cell_v_counts = adc_16 * 256
                cc2_16 = int(round(s.cc2_current_ma / 7.4768))
                cell_i_counts = cc2_16 * 256
                buf.extend(struct.pack("<ii", cell_v_counts, cell_i_counts))
            self._set_mac_response(cmd, bytes(buf))
        elif cmd == 0x0075:  # DASTATUS5
            cell_sum = int(round(sum(s.cell_mv) / 10.0))
            cell_max = max(s.cell_mv)
            cell_min = min(s.cell_mv)
            cc2_counts = s.cc2_current_ma * 256
            cc3_counts = s.cc3_current_ma * 256
            payload = struct.pack(
                "<hhhhHhhhhhhhii",
                s.vreg18_counts,
                s.vss_counts,
                cell_max,
                cell_min,
                cell_sum,
                s.int_temp_0p1k,
                s.int_temp_0p1k + 5,
                s.ts1_temp_0p1k,
                s.ts3_temp_0p1k,
                (s.ts1_temp_0p1k + s.ts2_temp_0p1k + s.ts3_temp_0p1k) // 3,
                s.cc3_current_ma,
                s.cc1_current_ma,
                cc2_counts,
                cc3_counts,
            )
            self._set_mac_response(cmd, payload)
        elif cmd == 0x0076:  # DASTATUS6
            payload = struct.pack(
                "<iIIiiiii",
                s.accum_charge_int,
                s.accum_charge_frac,
                s.accum_time_s,
                1000,
                1005,
                1010,
                25000,
                24950,
            )
            self._set_mac_response(cmd, payload)
        elif cmd == 0x0077:  # DASTATUS7
            payload = struct.pack("<iiii", 24900, 1020, 1030, 1040)
            self._set_mac_response(cmd, payload)
        elif cmd == 0x0080:  # CUV_SNAPSHOT
            self._set_mac_response(cmd, struct.pack("<16h", *s.cell_mv))
        elif cmd == 0x0081:  # COV_SNAPSHOT
            self._set_mac_response(cmd, struct.pack("<16h", *s.cell_mv))
        elif cmd == 0x0082:  # RESET_PASSQ
            s.accum_charge_int = 0
            s.accum_charge_frac = 0
            s.accum_time_s = 0
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0083:  # CB_ACTIVE_CELLS read
            self._set_mac_response(cmd, struct.pack("<H", s.cb_active_cells))
        elif cmd == 0x0084:  # CB_SET_LVL read
            self._set_mac_response(cmd, struct.pack("<H", s.cb_set_lvl_mv))
        elif cmd == 0x0085:  # CBSTATUS1
            active_count = bin(s.cb_active_cells).count("1")
            self._set_mac_response(cmd, struct.pack("<H", active_count))
        elif cmd == 0x0086:  # CBSTATUS2 (cells 1..8 time U4)
            self._set_mac_response(cmd, struct.pack("<8I", *s.cb_cell_times_s[:8]))
        elif cmd == 0x0087:  # CBSTATUS3 (cells 9..16 time U4)
            self._set_mac_response(cmd, struct.pack("<8I", *s.cb_cell_times_s[8:16]))
        elif cmd == 0x0090:  # SET_CFGUPDATE
            self._set_cfgupdate(True)
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0092:  # EXIT_CFGUPDATE
            self._set_cfgupdate(False)
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0093:  # DSG_PDSG_OFF
            s.fet_status &= ~0x0C
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0094:  # CHG_PCHG_OFF
            s.fet_status &= ~0x03
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0095:  # ALL_FETS_OFF
            s.all_fets_forced_off = True
            s.fet_status &= ~0x0F
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0096:  # ALL_FETS_ON
            s.all_fets_forced_off = False
            self._refresh_fet_status()
            self._set_mac_response(cmd, b"")
        elif cmd == 0x0097:  # FET_CONTROL read
            self._set_mac_response(cmd, bytes([s.fet_control_override & 0xFF]))
        elif cmd == 0x0098:  # REG12_CONTROL read
            self._set_mac_response(cmd, bytes([s.reg12_control & 0xFF]))
        elif cmd == 0x0099:  # SLEEP_ENABLE
            s.battery_status |= 0x0004
            self._set_mac_response(cmd, b"")
        elif cmd == 0x009A:  # SLEEP_DISABLE
            s.battery_status &= ~0x0004
            s.sleep_mode = False
            s.battery_status &= ~0x8000
            self._set_mac_response(cmd, b"")
        elif cmd == 0x009B:  # OCDL_RECOVER
            s.safety_status_c &= ~0x20
            self._set_mac_response(cmd, b"")
        elif cmd == 0x009C:  # SCDL_RECOVER
            s.safety_status_c &= ~0x40
            self._set_mac_response(cmd, b"")
        elif cmd == 0x00A0:  # OTP_WR_CHECK
            if self.faults.force_otp_blocked:
                result = bytes([0x04 | self.faults.otp_fail_mask, 0x00, 0x00])
            elif not self._is_cfgupdate():
                result = bytes([0x20, 0x00, 0x00])  # LOCK/not ready
            else:
                result = bytes([0x80, 0x00, 0x00])  # OK bit 7
            self._set_mac_response(cmd, result)
        elif cmd == 0x00A1:  # OTP_WRITE
            if not self._is_cfgupdate() or self.faults.force_otp_blocked:
                result = bytes([0x20 | self.faults.otp_fail_mask, 0x00, 0x00])
            else:
                result = bytes([0x80, 0x00, 0x00])
            self._set_mac_response(cmd, result)
        elif cmd == 0xF081:  # READ_CAL1
            s.cal_counter = (s.cal_counter + 1) & 0xFFFF
            stack_10mv = int(round(sum(s.cell_mv) / 10.0))
            cc2_counts = int(round(s.cc2_current_ma / 7.4768)) * 256
            pack_adc = int(round((s.pack_pin_10mv * 65536.0) / 34133.0))
            stack_adc = int(round((stack_10mv * 65536.0) / 34133.0))
            ld_adc = int(round((s.ld_pin_10mv * 65536.0) / 34133.0))
            payload = struct.pack(
                "<Hihhh",
                s.cal_counter,
                cc2_counts,
                pack_adc,
                stack_adc,
                ld_adc,
            )
            self._set_mac_response(cmd, payload)
        else:
            # Generic valid ack for remaining pin/diagnostic commands
            self._set_mac_response(cmd, b"")

    def _execute_mac_write(self, cmd: int, payload: bytes) -> None:
        s = self.state
        if 0x9000 <= cmd <= 0x9FFF:
            # Data Memory writes require CONFIG_UPDATE when specified
            if not self._is_cfgupdate():
                return
            for idx, b in enumerate(payload):
                self.data_memory[cmd + idx] = b
            self._set_mac_response(cmd, payload)
            return

        if cmd == 0x0083 and len(payload) == 2:  # CB_ACTIVE_CELLS write
            s.cb_active_cells = struct.unpack("<H", payload)[0]
            self._set_mac_response(cmd, payload)
        elif cmd == 0x0084 and len(payload) == 2:  # CB_SET_LVL write
            s.cb_set_lvl_mv = struct.unpack("<H", payload)[0]
            self._set_mac_response(cmd, payload)
        elif cmd == 0x0097 and len(payload) == 1:  # FET_CONTROL write
            s.fet_control_override = payload[0]
            self._refresh_fet_status()
            self._set_mac_response(cmd, payload)
        elif cmd == 0x0098 and len(payload) == 1:  # REG12_CONTROL write
            s.reg12_control = payload[0]
            self._set_mac_response(cmd, payload)
        elif cmd == 0x0070:  # MANU_DATA write
            s.manu_data = payload[:32].ljust(32, b"\x00")
            self._set_mac_response(cmd, s.manu_data)
        elif cmd == 0x0035 and len(payload) == 8:  # SECURITY_KEYS write
            s.unseal_key, s.fullaccess_key = struct.unpack("<II", payload)
            self._set_mac_response(cmd, payload)

    def _refresh_fet_status(self) -> None:
        s = self.state
        if s.all_fets_forced_off:
            s.fet_status = (s.fet_status & 0xF0)
            return
        fet_en = bool(s.manufacturing_status & 0x0010)
        if not fet_en:
            s.fet_status &= ~0x0F
            return
        # FET_CONTROL bit 2 = CHG_OFF, bit 3 = PCHG_OFF, bit 0 = DSG_OFF, bit 1 = PDSG_OFF
        chg = not bool(s.fet_control_override & 0x04)
        dsg = not bool(s.fet_control_override & 0x01)
        new_bits = (0x01 if chg else 0) | (0x04 if dsg else 0)
        s.fet_status = (s.fet_status & 0xF0) | new_bits
