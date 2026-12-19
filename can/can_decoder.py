#!/usr/bin/env python3
"""Decode isolated TITAN CAN frames using the delivered DBC."""
from __future__ import annotations
import argparse
from pathlib import Path
import cantools

DBC_PATH = Path(__file__).with_name("TitanDrive.dbc")


def decode_frame(frame_id: int, data: bytes, db=None):
    database = db or cantools.database.load_file(DBC_PATH)
    message = database.get_message_by_frame_id(frame_id)
    return message.name, database.decode_message(message.frame_id, data)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("frame_id", type=lambda x: int(x, 0))
    parser.add_argument("data_hex")
    args = parser.parse_args()
    name, signals = decode_frame(args.frame_id, bytes.fromhex(args.data_hex))
    print(name, signals)


if __name__ == "__main__":
    main()
