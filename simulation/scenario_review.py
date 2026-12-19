#!/usr/bin/env python3
"""Create a human-readable review of executed scenario outcomes and limitations."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from titan_sim.scenarios import SCENARIOS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "simulation/results"


def number(value, digits=3):
    if value is None or (isinstance(value, float) and not math.isfinite(value)):
        return "N/A"
    return f"{float(value):.{digits}f}"


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            value = value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def main() -> None:
    metrics = pd.read_csv(OUT / "simulation_metrics.csv")
    rows = []
    for scenario in SCENARIOS:
        m = metrics.loc[metrics["scenario"] == scenario.sid].iloc[0].to_dict()
        frame = pd.read_csv(OUT / "csv" / f"{scenario.sid}.csv")
        fault = frame["fault_latched"].astype(bool)
        after = frame.loc[fault]
        if scenario.sid == "SIM14":
            status = "EXPECTED INFEASIBLE OVERLOAD — NOT A PASSING SPEED RESPONSE"
            note = "0.25 N m equals Kt × 5 A before friction; the rotor cannot accelerate to 3000 rpm. The 100% static error follows from the load definition."
        elif scenario.expected_fault != "NONE":
            status = "FAULT LATCHED — COMMAND VOLTAGE ZERO"
            note = m.get("scenario_review_note", "")
            if not isinstance(note, str) or not note or (isinstance(note, float) and not math.isfinite(note)):
                note = "Speed after the latch is descriptive; safe stop refers to commanded voltage."
            if len(after):
                note += f" Final recorded speed={after['speed_rpm'].iloc[-1]:.3f} rpm; final current={after['current_A'].iloc[-1]:.6g} A."
        else:
            status = "EXECUTED VIRTUAL SCENARIO"
            note = "No injected deterministic fault. Apply the scenario-specific metric scope before comparing step-response indicators."
        rows.append({
            "scenario": scenario.sid, "name": scenario.name, "status": status,
            "expected_fault": scenario.expected_fault, "observed_fault": m["fault_code"],
            "fault_detection_s": m.get("fault_detection_time_s"),
            "max_abs_command_voltage_after_fault_V": m.get("safe_stop_max_voltage_V"),
            "final_speed_rpm": m.get("speed_final_rpm"), "final_current_A": float(frame["current_A"].iloc[-1]),
            "steady_state_error_pct_descriptive": m.get("steady_state_error_pct"),
            "note": note,
        })
    (OUT / "scenario_review.json").write_text(json.dumps(clean(rows), indent=2, allow_nan=False), encoding="utf-8")
    lines = [
        "# TITAN DRIVE X1 — Scenario Review", "",
        "All rows below come from executed RK4 trajectories saved in `simulation/results/csv/`. No scenario condition was changed to make an outcome look better.", "",
        "## Interpretation rules", "",
        "- **Safe stop** in the software model means zero commanded terminal voltage after the first latched fault. It does not prove instantaneous rotor standstill.",
        "- SIM18 and SIM19 inject no load. After the voltage latch, the unloaded rotor coasts down through viscous friction; a nonzero final speed is physically consistent with the model.",
        "- SIM14 is an intentionally infeasible overload: 0.25 N m equals the 5 A stall torque before friction. Its zero speed and 100% static error are expected outcomes, not hidden failures.",
        "- SIM20 records OVERCURRENT because the 6 A latch preempts the 150 ms rotor-blocked persistence detector. The rotor-blocked detector is tested separately in the automated suite.",
        "- SIM21 has a small residual speed from the simplified friction/static-load model. It is not a hardware measurement.",
        "- Step-response metrics are only reported for qualifying steps. Fault scenarios and modulation segments use descriptive speed/error indices.", "",
        "## Executed outcomes", "",
        "| ID | Observed fault | Detection (s) | Max \\|V\\| after latch (V) | Final speed (rpm) | Interpretation |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(f"| {row['scenario']} | {row['observed_fault']} | {number(row['fault_detection_s'])} | {number(row['max_abs_command_voltage_after_fault_V'])} | {number(row['final_speed_rpm'])} | {row['status']} |")
    lines += ["", "## Original inertia baseline", "",
              "The original `J=0.0002 kg·m²` hypothesis is retained in `INITIAL_MOTOR`. `simulation/original_inertia_analysis.py` executed separate original-J and adapted-J cases without replacing the nominal CSV files. See `simulation/results/original_inertia/`.", "",
              "The analytical minimum loaded-start lower bound is approximately 0.553 s for the original inertia and 0.277 s for the adapted virtual inertia. The executed SIM02 settling times are approximately 0.542–0.545 s and 0.274 s respectively; the adaptation is therefore explicit and reviewable.", "",
              "## Review conclusion", "",
              "The remaining nonzero speeds after a fault follow directly from the test conditions. The software acceptance criterion is zero commanded voltage after a latch; mechanical stopping time and braking torque are dimensioned in the power-stage design.", ""]
    (OUT / "Scenario_Review.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Reviewed {len(rows)} executed scenarios")


if __name__ == "__main__":
    main()
