#!/usr/bin/env python3
"""Execute an explicit original-inertia baseline without replacing nominal results."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from titan_sim.parameters import (INITIAL_MOTOR, NOMINAL_CONFIG, NOMINAL_GAINS,
                                  NOMINAL_MOTOR, ControllerGains,
                                  _minimum_loaded_start_time)
from titan_sim.run_simulations import run_one_scenario
from titan_sim.scenarios import get_scenario

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "simulation/results" / "original_inertia"


def finite(value):
    if isinstance(value, (float, np.floating)) and not math.isfinite(float(value)):
        return None
    if isinstance(value, dict):
        return {k: finite(v) for k, v in value.items()}
    if isinstance(value, list):
        return [finite(v) for v in value]
    return value


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    trajectories = {}
    # Two separate questions: what happens with the original inertia when the
    # controller is retuned, and what happens if the nominal gains are reused?
    for label, motor, gains in [
        ("original_J_re tuned".replace(" ", ""), INITIAL_MOTOR, ControllerGains.from_parameters(INITIAL_MOTOR, NOMINAL_CONFIG)),
        ("original_J_nominal_gains", INITIAL_MOTOR, NOMINAL_GAINS),
        ("adapted_J_nominal", NOMINAL_MOTOR, NOMINAL_GAINS),
    ]:
        for sid in ("SIM01", "SIM02"):
            data, metrics = run_one_scenario(get_scenario(sid), motor=motor, gains=gains,
                                              seed_offset=0, save=False, make_plots=False)
            trajectories[(label, sid)] = data
            rows.append({
                "case": label, "scenario": sid, "J_kg_m2": motor.J,
                "kp_speed": gains.kp_w, "ki_speed": gains.ki_w,
                "analytical_minimum_loaded_start_s": _minimum_loaded_start_time(motor, NOMINAL_CONFIG),
                "final_speed_rpm": metrics["speed_final_rpm"],
                "steady_state_error_pct": metrics["steady_state_error_pct"],
                "settling_time_2pct_s": metrics["settling_time_2pct_s"],
                "overshoot_pct": metrics["overshoot_pct"],
                "max_abs_current_A": metrics["max_abs_current_A"],
                "fault_code": metrics["fault_code"],
                "executed": True, "virtual_only": True,
            })
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / "original_inertia_comparison.csv", index=False)
    (OUT / "original_inertia_comparison.json").write_text(
        json.dumps(finite(rows), indent=2, allow_nan=False), encoding="utf-8")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for (label, sid), data in trajectories.items():
        if sid == "SIM02":
            axes[0].plot(data["time_s"], data["speed_rpm"], label=label)
            axes[1].plot(data["time_s"], data["current_A"], label=label)
    axes[0].axhline(3000, color="#718096", ls="--", lw=1)
    axes[0].set(title="SIM02 — original vs adapted inertia", xlabel="Time (s)", ylabel="Speed (rpm)")
    axes[1].set(title="SIM02 — current", xlabel="Time (s)", ylabel="Current (A)")
    for ax in axes:
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("EXECUTED VIRTUAL BASELINE — original J=0.0002 kg·m² retained", color="#0B1F33")
    fig.tight_layout()
    fig.savefig(OUT / "original_inertia_comparison.png", dpi=180, bbox_inches="tight")
    fig.savefig(OUT / "original_inertia_comparison.svg", bbox_inches="tight")
    plt.close(fig)
    summary = {
        "status": "COMPLETED — EXECUTED VIRTUAL BASELINE",
        "original_J_kg_m2": INITIAL_MOTOR.J,
        "adapted_J_kg_m2": NOMINAL_MOTOR.J,
        "original_analytical_minimum_loaded_start_s": _minimum_loaded_start_time(INITIAL_MOTOR, NOMINAL_CONFIG),
        "adapted_analytical_minimum_loaded_start_s": _minimum_loaded_start_time(NOMINAL_MOTOR, NOMINAL_CONFIG),
        "rows": len(rows), "hardware_tested": False,
        "interpretation": "The original inertia is not hidden or overwritten. The adapted virtual plant is a documented design choice; compare the executed cases before accepting the 500 ms requirement."
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(frame.to_string(index=False))


if __name__ == "__main__":
    main()
