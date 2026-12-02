"""BQ76952 communication protocol engines: CRC-8, MAC, codecs, commands, DM."""

from bms_backend.protocol.checksum import (
    compute_mac_checksum,
    compute_mac_length,
    parse_and_verify_mac_frame,
)
from bms_backend.protocol.codecs import (
    decode_physical_value,
    decode_raw_value,
    encode_physical_value,
    encode_raw_value,
    validate_dm_bounds,
)
from bms_backend.protocol.command_engine import CommandEngine
from bms_backend.protocol.crc import (
    CRC8_TABLE,
    build_crc_write_payload,
    crc8_compute,
    verify_and_strip_crc_read_payload,
)
from bms_backend.protocol.data_memory_engine import DataMemoryEngine
from bms_backend.protocol.register_engine import DecodedRegister, RegisterEngine
from bms_backend.protocol.subcommand_engine import SubcommandEngine

__all__ = [
    "CRC8_TABLE",
    "CommandEngine",
    "DataMemoryEngine",
    "DecodedRegister",
    "RegisterEngine",
    "SubcommandEngine",
    "build_crc_write_payload",
    "compute_mac_checksum",
    "compute_mac_length",
    "crc8_compute",
    "decode_physical_value",
    "decode_raw_value",
    "encode_physical_value",
    "encode_raw_value",
    "parse_and_verify_mac_frame",
    "validate_dm_bounds",
    "verify_and_strip_crc_read_payload",
]
