#!/usr/bin/env python3
"""Validate every DBC message on an isolated python-can virtual bus."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import can
import cantools

HERE = Path(__file__).resolve().parent
DBC_PATH = HERE / "TitanDrive.dbc"


def sample_messages() -> dict[str, dict]:
    return {
        "DriveCommand": {"Enable": 1, "Direction": 0, "CommandRpm": -1500, "CurrentLimit": 5.0},
        "MotorStatus": {"SpeedRpm": 2995, "Current": 3.02, "Torque": 0.151, "State": 4, "FaultActive": 0},
        "ElectricalMeasurements": {"Vbus": 24.0, "Vmotor": 17.5, "Current": 3.02, "DutyCycle": 73.0},
        "ThermalMeasurements": {"Temperature": 42.5, "EstimatedLoss": 16.25, "ThermalStatus": 1},
        "FaultStatus": {"FaultCode": 0, "FaultLatched": 0, "ResetRequest": 0, "EventCount": 0},
        "DiagnosticStatus": {"DiagnosticStatus": 1, "HeartbeatCounter": 7, "EncoderStatus": 2, "SensorStatus": 2},
        "ControllerParameters": {"KpCurrent": 1.2, "KiCurrent": 720.0, "KpSpeed": 0.6, "KiSpeed": 0.6},
        "Heartbeat": {"Counter": 7, "UptimeSeconds": 1234, "Status": 1},
    }


def main() -> None:
    db = cantools.database.load_file(DBC_PATH)
    tx = can.Bus(channel="titan_virtual_isolated", interface="virtual", receive_own_messages=False)
    rx = can.Bus(channel="titan_virtual_isolated", interface="virtual", receive_own_messages=False)
    results = []
    try:
        for name, values in sample_messages().items():
            message_def = db.get_message_by_name(name)
            payload = db.encode_message(message_def.frame_id, values)
            frame = can.Message(arbitration_id=message_def.frame_id, data=payload,
                                is_extended_id=False, is_fd=False)
            tx.send(frame)
            received = rx.recv(timeout=1.0)
            if received is None:
                raise RuntimeError(f"Virtual bus timeout for {name}")
            decoded = db.decode_message(received.arbitration_id, received.data)
            for key, expected in values.items():
                actual = decoded[key]
                if abs(float(actual) - float(expected)) > max(1e-6, abs(float(expected)) * 1e-4):
                    raise AssertionError(f"{name}.{key}: expected {expected}, decoded {actual}")
            results.append({"message": name, "id_hex": f"0x{ message_def.frame_id:03X}",
                            "dlc": len(payload), "roundtrip": "PASS",
                            "data_hex": bytes(payload).hex()})
    finally:
        tx.shutdown()
        rx.shutdown()
    report = {
        "dbc": DBC_PATH.name,
        "dbc_loaded": True,
        "message_count": len(db.messages),
        "virtual_bus": "python-can virtual, isolated channel titan_virtual_isolated",
        "bus": "isolated virtual bus",
        "frames_roundtrip": len(results),
        "status": "PASS" if len(results) == len(db.messages) else "FAIL",
        "results": results,
    }
    (HERE / "can_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    with (HERE / "virtual_bus.log").open("w", encoding="utf-8") as handle:
        for row in results:
            handle.write(f"{row['id_hex']} {row['message']} DLC={row['dlc']} {row['data_hex']} {row['roundtrip']}\n")
    print(json.dumps(report, indent=2))
    if report["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
