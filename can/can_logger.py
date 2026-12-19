#!/usr/bin/env python3
"""Small CSV logger for virtual or physical CAN frames."""
from __future__ import annotations
import csv
from pathlib import Path
import time


def append_frame(path: Path, frame) -> None:
    new_file = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(["timestamp_s", "id_hex", "dlc", "data_hex"])
        writer.writerow([f"{time.time():.6f}", f"0x{frame.arbitration_id:03X}",
                         frame.dlc, bytes(frame.data).hex()])
