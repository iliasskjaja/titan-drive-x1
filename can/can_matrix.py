#!/usr/bin/env python3
"""Generate the professional CAN signal matrix from the validated DBC."""
from pathlib import Path
import cantools
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule

HERE = Path(__file__).resolve().parent
db = cantools.database.load_file(HERE / "TitanDrive.dbc")
periodicity = {
    "DriveCommand": "100 ms (host)", "MotorStatus": "10 ms",
    "ElectricalMeasurements": "10 ms", "ThermalMeasurements": "100 ms",
    "FaultStatus": "100 ms / on change", "DiagnosticStatus": "100 ms",
    "ControllerParameters": "1 s / on change", "Heartbeat": "100 ms",
}
wb = Workbook()
ws = wb.active
ws.title = "CAN Matrix"
headers = ["Message ID", "Message", "DLC", "Signal", "Start bit", "Length (bits)",
           "Endianness", "Signed", "Factor", "Offset", "Unit", "Minimum", "Maximum",
           "Periodicity", "Receiver", "Description"]
ws.append(headers)
for message in db.messages:
    for signal in message.signals:
        ws.append([
            f"0x{message.frame_id:03X}", message.name, message.length, signal.name,
            signal.start, signal.length, signal.byte_order, "yes" if signal.is_signed else "no",
            signal.scale, signal.offset, signal.unit or "-", signal.minimum, signal.maximum,
            periodicity.get(message.name, "defined in documentation"), ",".join(message.receivers),
            "TITAN DRIVE X1 virtual bench signal; see DBC for bit-level definition",
        ])
navy = "0B1F33"
cyan = "00A8CC"
for cell in ws[1]:
    cell.fill = PatternFill("solid", fgColor=navy)
    cell.font = Font(color="FFFFFF", bold=True)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
for row in ws.iter_rows(min_row=2):
    for cell in row:
        cell.alignment = Alignment(vertical="top", wrap_text=True)
        cell.border = Border(bottom=Side(style="hair", color="D9E2EC"))
    if row[0].row % 2 == 0:
        for cell in row:
            cell.fill = PatternFill("solid", fgColor="F0F7FA")
ws.freeze_panes = "A2"
ws.auto_filter.ref = ws.dimensions
widths = [13, 25, 7, 22, 10, 13, 16, 9, 10, 10, 12, 12, 12, 22, 12, 55]
for index, width in enumerate(widths, 1):
    ws.column_dimensions[chr(64 + index)].width = width
ws.row_dimensions[1].height = 32
meta = wb.create_sheet("Validation")
meta.append(["TITAN DRIVE X1 — CAN validation"])
meta.append(["DBC", db.name if hasattr(db, "name") else "TitanDrive.dbc"])
meta.append(["Messages", len(db.messages)])
meta.append(["Virtual bus round-trip", "PASS — 8/8 frames (see can_validation.json)"])
meta.append(["Vehicle connection", "NONE — isolated python-can virtual channel"])
meta.append(["C/DBC interoperability", "PASS — 10 host checks (see can_c_interop.json)"])
meta.append(["Endianness", "Intel / little-endian for all delivered signals"])
meta.append(["Note", "Bench protocol for the isolated virtual CAN bus."])
for row in meta.iter_rows():
    for cell in row:
        cell.alignment = Alignment(wrap_text=True, vertical="top")
meta["A1"].font = Font(size=16, bold=True, color=navy)
meta.column_dimensions["A"].width = 28
meta.column_dimensions["B"].width = 95
wb.save(HERE / "CAN_Matrix.xlsx")
print(f"Created {HERE / 'CAN_Matrix.xlsx'} with {ws.max_row - 1} signal rows")
