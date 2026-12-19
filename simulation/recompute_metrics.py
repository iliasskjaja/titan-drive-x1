#!/usr/bin/env python3
"""Recompute metric JSON/CSV files from saved trajectories without changing them."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from titan_sim.metrics import compute_metrics
from titan_sim.scenarios import SCENARIOS
from titan_sim.parameters import NOMINAL_MOTOR, NOMINAL_CONFIG
from titan_sim.json_utils import json_safe

ROOT = Path(__file__).resolve().parents[1]
PRESERVE = ["max_abs_current_A", "max_current_A", "min_current_A", "max_temperature_C",
            "max_measured_temperature_C", "integration_step_us", "csv_sample_rate_hz",
            "executed", "strategy", "random_seed"]

def main() -> None:
    all_metrics = []
    for scenario in SCENARIOS:
        frame = pd.read_csv(ROOT / "simulation/results" / "csv" / f"{scenario.sid}.csv")
        data = {key: frame[key].to_numpy() for key in frame.columns}
        data["fault_latched"] = data["fault_latched"].astype(bool)
        old_path = ROOT / "simulation/results" / "csv" / f"{scenario.sid}_metrics.json"
        old = json.loads(old_path.read_text()) if old_path.exists() else {}
        metrics = compute_metrics(data, scenario, NOMINAL_MOTOR, NOMINAL_CONFIG)
        for key in PRESERVE:
            if key in old:
                metrics[key] = old[key]
        old_path.write_text(json.dumps(json_safe(metrics), indent=2, ensure_ascii=False, allow_nan=False))
        all_metrics.append(metrics)
    pd.DataFrame(all_metrics).to_csv(ROOT / "simulation/results" / "simulation_metrics.csv", index=False)
    (ROOT / "simulation/results" / "simulation_metrics.json").write_text(
        json.dumps(json_safe(all_metrics), indent=2, ensure_ascii=False, allow_nan=False))
    print(f"Recomputed {len(all_metrics)} metric files from saved CSV trajectories")

if __name__ == "__main__":
    main()
