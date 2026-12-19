#!/usr/bin/env python3
"""Cross-check the compiled C CAN codec against the DBC using cantools.

This is a host-side software interoperability test, not a physical CAN test.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
from pathlib import Path
import sys

import cantools

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LIB = ROOT / "firmware" / "build" / "libtitan_control.so"


class CanFrame(ctypes.Structure):
    _fields_ = [("id", ctypes.c_uint16), ("length", ctypes.c_uint8), ("data", ctypes.c_uint8 * 8)]


def load_library():
    if not LIB.exists():
        raise RuntimeError(f"Compile the C shared library first: {LIB}")
    lib = ctypes.CDLL(str(LIB))
    lib.can_encode_drive_command.argtypes = [ctypes.POINTER(CanFrame), ctypes.c_int16, ctypes.c_uint8]
    lib.can_encode_drive_command.restype = ctypes.c_int
    lib.can_encode_drive_command_with_limit.argtypes = [ctypes.POINTER(CanFrame), ctypes.c_int16, ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint16]
    lib.can_encode_drive_command_with_limit.restype = ctypes.c_int
    lib.can_decode_drive_command.argtypes = [ctypes.POINTER(CanFrame), ctypes.POINTER(ctypes.c_int16), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint16)]
    lib.can_decode_drive_command.restype = ctypes.c_int
    lib.can_encode_motor_status.argtypes = [ctypes.POINTER(CanFrame), ctypes.c_int16, ctypes.c_int16, ctypes.c_int16, ctypes.c_uint8, ctypes.c_uint8]
    lib.can_encode_motor_status.restype = ctypes.c_int
    lib.can_decode_motor_status.argtypes = [ctypes.POINTER(CanFrame), ctypes.POINTER(ctypes.c_int16), ctypes.POINTER(ctypes.c_int16)]
    lib.can_decode_motor_status.restype = ctypes.c_int
    return lib


def payload(frame):
    return bytes(frame.data)


def main() -> int:
    db = cantools.database.load_file(HERE / "TitanDrive.dbc")
    lib = load_library()
    checks = []

    def check(name, condition, detail):
        checks.append({"check": name, "status": "PASS" if condition else "FAIL", "detail": detail})
        if not condition:
            raise AssertionError(f"{name}: {detail}")

    # C -> DBC: positive and negative commands, including reserved-bit clearing.
    for rpm, direction in [(3000, 0), (-1500, 1)]:
        frame = CanFrame()
        frame.length = 8
        ok = lib.can_encode_drive_command(ctypes.byref(frame), rpm, 1)
        check(f"C_encode_{rpm}", ok == 1, f"C return={ok}")
        decoded = db.decode_message(0x100, payload(frame))
        expected = {"Enable": 1, "Direction": direction, "CommandRpm": rpm, "CurrentLimit": 5.0}
        check(f"DBC_decode_C_command_{rpm}", decoded == expected, f"DBC={decoded}; expected={expected}; payload={payload(frame).hex()}")

    # DBC -> C with a non-default current limit.
    values = {"Enable": 1, "Direction": 1, "CommandRpm": -1500, "CurrentLimit": 4.25}
    data = db.encode_message(0x100, values)
    frame = CanFrame(id=0x100, length=len(data), data=(ctypes.c_uint8 * 8)(*data))
    rpm, enable, direction, limit = (ctypes.c_int16(), ctypes.c_uint8(), ctypes.c_uint8(), ctypes.c_uint16())
    ok = lib.can_decode_drive_command(ctypes.byref(frame), ctypes.byref(rpm), ctypes.byref(enable), ctypes.byref(direction), ctypes.byref(limit))
    actual = {"Enable": enable.value, "Direction": direction.value, "CommandRpm": rpm.value, "CurrentLimit": limit.value / 100.0}
    check("C_decode_DBC_command", ok == 1 and actual == values, f"C={actual}; expected={values}; payload={data.hex()}")

    # C -> DBC motor status with negative speed and current.
    frame = CanFrame()
    frame.length = 8
    ok = lib.can_encode_motor_status(ctypes.byref(frame), -2995, -302, 151, 4, 0)
    check("C_encode_motor_status", ok == 1, f"C return={ok}")
    decoded = db.decode_message(0x101, payload(frame))
    expected = {"SpeedRpm": -2995, "Current": -3.02, "Torque": 0.151, "State": 4, "FaultActive": 0}
    check("DBC_decode_C_motor_status", decoded == expected, f"DBC={decoded}; expected={expected}; payload={payload(frame).hex()}")

    # DBC -> C motor status, including positive values.
    values = {"SpeedRpm": 2995, "Current": 3.02, "Torque": 0.151, "State": 4, "FaultActive": 0}
    data = db.encode_message(0x101, values)
    frame = CanFrame(id=0x101, length=len(data), data=(ctypes.c_uint8 * 8)(*data))
    speed, current = ctypes.c_int16(), ctypes.c_int16()
    ok = lib.can_decode_motor_status(ctypes.byref(frame), ctypes.byref(speed), ctypes.byref(current))
    actual = {"SpeedRpm": speed.value, "Current": current.value / 100.0}
    check("C_decode_DBC_motor_status", ok == 1 and actual == {"SpeedRpm": 2995, "Current": 3.02}, f"C={actual}; expected speed=2995 current=3.02")

    # Reject an out-of-range current limit rather than silently clipping it.
    frame = CanFrame()
    frame.length = 8
    ok = lib.can_encode_drive_command_with_limit(ctypes.byref(frame), 1000, 1, 0, 501)
    check("C_reject_limit_over_5A", ok == 0, f"C return={ok}")

    source_a = ROOT / "firmware" / "Communication" / "can_protocol.c"
    source_b = HERE / "can_protocol.c"
    header_a = ROOT / "firmware" / "Communication" / "can_protocol.h"
    header_b = HERE / "can_protocol.h"
    check("C_codec_copies_identical", source_a.read_bytes() == source_b.read_bytes() and header_a.read_bytes() == header_b.read_bytes(), "C and can copies match")

    report = {
        "status": "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL",
        "scope": "Host-compiled C codec checked against cantools and the DBC definition",
        "dbc": "TitanDrive.dbc",
        "c_library": str(LIB),
        "c_library_sha256": hashlib.sha256(LIB.read_bytes()).hexdigest(),
        "checks": checks,
        "check_count": len(checks),
        "bus": "isolated virtual bus",
    }
    (HERE / "can_c_interop.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (HERE / "can_c_interop.log").write_text("\n".join(f"{c['status']} {c['check']}: {c['detail']}" for c in checks) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
