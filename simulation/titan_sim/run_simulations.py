"""Execute reproducible TITAN DRIVE X1 simulations and save real results."""
from __future__ import annotations

import argparse
from collections import deque
from dataclasses import replace
import json
import math
from pathlib import Path
import sys
from typing import Any

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .controllers import make_controller
from .metrics import compute_metrics
from .parameters import (NOMINAL_CONFIG, NOMINAL_GAINS, NOMINAL_MOTOR,
                         ControllerGains, MotorParameters, SystemConfig)
from .plant import MotorPlant
from .scenarios import SCENARIOS, Scenario, get_scenario
from .json_utils import json_safe

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "simulation/results"
CSV_DIR = RESULTS / "csv"
FIGURE_DIR = RESULTS / "figures"
NAVY = "#0B1F33"
CYAN = "#00A8CC"
GREEN = "#2E9E6B"
RED = "#D64550"
GREY = "#718096"


def configure_plotting() -> None:
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "#F7FAFC",
        "axes.edgecolor": "#CBD5E1", "axes.grid": True,
        "grid.color": "#E2E8F0", "grid.linewidth": 0.7,
        "font.family": "DejaVu Sans", "font.size": 9,
        "axes.titlesize": 11, "axes.labelsize": 9,
        "legend.frameon": False, "savefig.bbox": "tight",
    })


def _record_row(t: float, plant: MotorPlant, applied_voltage: float,
                load: float, vbus: float, target_rpm: float,
                control: dict[str, Any], temperature_meas: float) -> dict[str, Any]:
    s = plant.state
    return {
        "time_s": t,
        "current_A": s.current,
        "speed_rad_s": s.speed,
        "speed_rpm": s.speed * 60.0 / (2.0 * math.pi),
        "voltage_V": applied_voltage,
        "vbus_V": vbus,
        "target_rpm": target_rpm,
        "speed_ref_rpm": control.get("speed_ref_rpm", 0.0),
        "current_ref_A": control.get("current_ref", float("nan")),
        "raw_voltage_V": control.get("raw_voltage", float("nan")),
        "load_Nm": load,
        "temperature_C": s.temperature,
        "temperature_meas_C": temperature_meas,
        "power_elec_W": applied_voltage * s.current,
        "power_mech_W": plant.mechanical_power(load),
        "fault": control.get("fault", "NONE"),
        "fault_latched": bool(control.get("fault_latched", False)),
    }


def run_one_scenario(scenario: Scenario, cfg: SystemConfig = NOMINAL_CONFIG,
                     motor: MotorParameters = NOMINAL_MOTOR,
                     gains: ControllerGains = NOMINAL_GAINS,
                     strategy: str = "advanced", seed_offset: int = 0,
                     save: bool = True, make_plots: bool = True) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    """Run one scenario with fixed-step RK4 and discrete controller updates."""
    configure_plotting()
    plant = MotorPlant(motor, cfg)
    controller = make_controller(strategy, motor, cfg, gains)
    rng = np.random.default_rng(cfg.random_seed + seed_offset)
    steps = int(round(scenario.duration / cfg.dt))
    delay_ticks = int(scenario.delay_ticks)
    pending: deque[float] = deque()
    rows: list[dict[str, Any]] = []
    applied_voltage = 0.0
    control: dict[str, Any] = {"fault": "NONE", "fault_latched": False,
                               "speed_ref_rpm": 0.0, "current_ref": 0.0}
    max_abs_current = 0.0
    max_positive_current = 0.0
    min_current = 0.0
    max_temperature = cfg.ambient_c
    max_power = 0.0
    last_record = -1

    for n in range(steps + 1):
        t = n * cfg.dt
        is_current_tick = (n % cfg.current_decimation == 0)
        if is_current_tick:
            inputs = scenario.inputs(t, motor, cfg)
            if plant.motor != inputs["motor"]:
                plant.motor = inputs["motor"]
            true_i = plant.state.current
            true_w = plant.state.speed
            measured_i = true_i + (rng.normal(0.0, inputs["noise_current"]) if inputs["noise_current"] else 0.0)
            measured_w = true_w + (rng.normal(0.0, inputs["noise_speed"]) if inputs["noise_speed"] else 0.0)
            if inputs["adc_quantize"]:
                measured_i = plant.quantized_current(measured_i)
            if inputs["encoder_quantize"]:
                measured_w = plant.quantized_speed(measured_w)
            if inputs["current_override"] is not None:
                measured_i = float(inputs["current_override"])
            temperature_meas = (float(inputs["temperature_override"])
                                if inputs["temperature_override"] is not None else plant.state.temperature)
            control = controller.step(
                measured_i, measured_w, float(inputs["target_rpm"]),
                float(inputs["vbus"]), temperature_meas, inputs["flags"])
            new_voltage = float(control["voltage"])
            if delay_ticks > 0:
                pending.append(new_voltage)
                applied_voltage = pending.popleft() if len(pending) > delay_ticks else 0.0
            else:
                applied_voltage = new_voltage

        if n % cfg.record_decimation == 0 or n == steps:
            # Use the latest inputs for a consistent recorded operating point.
            if not is_current_tick:
                inputs = scenario.inputs(t, motor, cfg)
                temperature_meas = (float(inputs["temperature_override"])
                                    if inputs["temperature_override"] is not None else plant.state.temperature)
            else:
                inputs = scenario.inputs(t, motor, cfg)
            rows.append(_record_row(t, plant, applied_voltage, float(inputs["load"]),
                                    float(inputs["vbus"]), float(inputs["target_rpm"]),
                                    control, temperature_meas))
            last_record = n

        if n == steps:
            break
        # Inputs are held over the integration step.  At non-control ticks,
        # reuse the most recent scenario values.
        if not is_current_tick:
            inputs = scenario.inputs(t, motor, cfg)
        plant.rk4_step(applied_voltage, float(inputs["load"]), float(inputs["vbus"]),
                       cfg.dt, bool(inputs["flags"].get("rotor_blocked", False)),
                       freewheel=bool(control.get("fault_latched", False)))
        max_abs_current = max(max_abs_current, abs(plant.state.current))
        max_positive_current = max(max_positive_current, plant.state.current)
        min_current = min(min_current, plant.state.current)
        max_temperature = max(max_temperature, plant.state.temperature)
        max_power = max(max_power, applied_voltage * plant.state.current)

    if not rows:
        raise RuntimeError(f"No rows generated for {scenario.sid}")
    # Convert the row-oriented recording to column-oriented arrays.
    data: dict[str, np.ndarray] = {}
    for key in rows[0]:
        values = [row[key] for row in rows]
        if key in ("fault",):
            data[key] = np.asarray(values, dtype=str)
        elif key == "fault_latched":
            data[key] = np.asarray(values, dtype=bool)
        else:
            data[key] = np.asarray(values, dtype=float)
    # Cumulative energies are useful for the dashboard and energy-balance checks.
    p_elec = data["power_elec_W"]
    p_mech = data["power_mech_W"]
    t = data["time_s"]
    if hasattr(np, "trapezoid"):
        cumulative_in = np.concatenate([[0.0], np.cumsum((np.maximum(p_elec[1:], 0.0) + np.maximum(p_elec[:-1], 0.0)) * 0.5 * np.diff(t))])
        cumulative_mech = np.concatenate([[0.0], np.cumsum((np.maximum(p_mech[1:], 0.0) + np.maximum(p_mech[:-1], 0.0)) * 0.5 * np.diff(t))])
    else:
        cumulative_in = np.concatenate([[0.0], np.cumsum((np.maximum(p_elec[1:], 0.0) + np.maximum(p_elec[:-1], 0.0)) * 0.5 * np.diff(t))])
        cumulative_mech = np.concatenate([[0.0], np.cumsum((np.maximum(p_mech[1:], 0.0) + np.maximum(p_mech[:-1], 0.0)) * 0.5 * np.diff(t))])
    data["energy_consumed_J"] = cumulative_in
    data["mechanical_energy_J"] = cumulative_mech
    metrics = compute_metrics(data, scenario, motor, cfg)
    metrics["max_abs_current_A"] = max(max_abs_current, float(np.max(np.abs(data["current_A"]))))
    metrics["max_current_A"] = max(max_positive_current, float(np.max(data["current_A"])))
    metrics["min_current_A"] = min(min_current, float(np.min(data["current_A"])))
    metrics["max_temperature_C"] = max(max_temperature, float(np.max(data["temperature_C"])))
    metrics["max_measured_temperature_C"] = float(np.max(data["temperature_meas_C"]))
    metrics["integration_step_us"] = cfg.dt * 1.0e6
    metrics["csv_sample_rate_hz"] = 1.0 / (cfg.dt * cfg.record_decimation)
    metrics["executed"] = True
    metrics["strategy"] = strategy
    metrics["random_seed"] = cfg.random_seed + seed_offset

    if save:
        CSV_DIR.mkdir(parents=True, exist_ok=True)
        FIGURE_DIR.mkdir(parents=True, exist_ok=True)
        import pandas as pd
        frame = pd.DataFrame(data)
        frame.to_csv(CSV_DIR / f"{scenario.sid}.csv", index=False, float_format="%.9g")
        with open(CSV_DIR / f"{scenario.sid}_metrics.json", "w", encoding="utf-8") as handle:
            json.dump(json_safe(metrics), handle, indent=2, ensure_ascii=False, allow_nan=False)
        if make_plots:
            save_scenario_figures(scenario, data, metrics)
    return data, metrics


def save_scenario_figures(scenario: Scenario, data: dict[str, np.ndarray],
                          metrics: dict[str, Any]) -> None:
    t = data["time_s"]
    speed = data["speed_rpm"]
    ref = data["speed_ref_rpm"]
    current = data["current_A"]
    # Speed curve, PNG + SVG.
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(t, speed, color=CYAN, lw=1.8, label="Speed")
    ax.step(t, ref, where="post", color=NAVY, lw=1.2, ls="--", label="Ramped reference")
    ax.axhline(0, color=GREY, lw=0.7)
    ax.set(title=f"{scenario.sid} — {scenario.name} | Speed", xlabel="Time (s)", ylabel="Speed (rpm)")
    ax.legend(loc="best")
    fig.text(0.01, 0.01, "VIRTUAL SIMULATION / SOFTWARE-IN-THE-LOOP — not hardware test data", color=RED, fontsize=8)
    for ext in ("png", "svg"):
        fig.savefig(FIGURE_DIR / f"{scenario.sid}_speed.{ext}", dpi=180 if ext == "png" else None)
    plt.close(fig)
    # Current curve.
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(t, current, color=CYAN, lw=1.5, label="Motor current")
    ax.axhline(5.0, color=GREEN, ls="--", lw=1.0, label="Reference limit 5 A")
    ax.axhline(6.0, color=RED, ls="--", lw=1.0, label="Fault threshold 6 A")
    ax.axhline(-5.0, color=GREEN, ls="--", lw=1.0)
    ax.axhline(-6.0, color=RED, ls="--", lw=1.0)
    ax.set(title=f"{scenario.sid} — {scenario.name} | Current", xlabel="Time (s)", ylabel="Current (A)")
    ax.legend(loc="best", ncol=3)
    fig.text(0.01, 0.01, "SIMULATION — deterministic fault thresholds", color=RED, fontsize=8)
    for ext in ("png", "svg"):
        fig.savefig(FIGURE_DIR / f"{scenario.sid}_current.{ext}", dpi=180 if ext == "png" else None)
    plt.close(fig)
    # Four-panel overview used by reports and the dashboard.
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.2))
    axes[0, 0].plot(t, speed, color=CYAN, label="Speed")
    axes[0, 0].step(t, ref, where="post", color=NAVY, ls="--", label="Reference")
    axes[0, 0].set(title="Speed", ylabel="rpm")
    axes[0, 1].plot(t, current, color=CYAN, label="Current")
    axes[0, 1].axhline(6, color=RED, ls="--", label="6 A fault")
    axes[0, 1].set(title="Current", ylabel="A")
    axes[1, 0].plot(t, data["voltage_V"], color=NAVY, label="Terminal voltage")
    axes[1, 0].plot(t, data["vbus_V"], color=GREY, ls="--", label="DC bus")
    axes[1, 0].set(title="Voltage", ylabel="V", xlabel="Time (s)")
    axes[1, 1].plot(t, data["temperature_meas_C"], color=RED, label="Temperature measurement")
    axes[1, 1].axhline(85, color=RED, ls="--", label="85 °C fault")
    axes[1, 1].set(title="Thermal", ylabel="°C", xlabel="Time (s)")
    for ax in axes.flat:
        ax.legend(loc="best", fontsize=8)
        ax.grid(True)
    fig.suptitle(f"{scenario.sid} — {scenario.name}\nVIRTUAL SIMULATION / SIL", color=NAVY, fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    fig.text(0.01, 0.01, f"Fault: {metrics.get('fault_code', 'NONE')} | Values computed from the executed RK4 trajectory", color=GREY, fontsize=8)
    for ext in ("png", "svg"):
        fig.savefig(FIGURE_DIR / f"{scenario.sid}_overview.{ext}", dpi=180 if ext == "png" else None)
    plt.close(fig)


def run_all(scenarios: list[Scenario] | None = None, save: bool = True,
            make_plots: bool = True) -> list[dict[str, Any]]:
    selected = scenarios or SCENARIOS
    all_metrics: list[dict[str, Any]] = []
    for index, scenario in enumerate(selected):
        print(f"[{index+1}/{len(selected)}] {scenario.sid} {scenario.name}", flush=True)
        _, metrics = run_one_scenario(scenario, seed_offset=index, save=save, make_plots=make_plots)
        all_metrics.append(metrics)
    if save:
        import pandas as pd
        RESULTS.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(all_metrics).to_csv(RESULTS / "simulation_metrics.csv", index=False)
        with open(RESULTS / "simulation_metrics.json", "w", encoding="utf-8") as handle:
            json.dump(json_safe(all_metrics), handle, indent=2, ensure_ascii=False, allow_nan=False)
    return all_metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", help="SIM01 ... SIM25; default runs all")
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args()
    if args.scenario:
        scenario = get_scenario(args.scenario.upper())
        _, metrics = run_one_scenario(scenario, save=True, make_plots=not args.no_plots)
        print(json.dumps(json_safe(metrics), indent=2, ensure_ascii=False, allow_nan=False))
    else:
        run_all(make_plots=not args.no_plots)


if __name__ == "__main__":
    main()
