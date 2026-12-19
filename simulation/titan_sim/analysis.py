"""Strategy comparison, convergence, sensitivity and Monte-Carlo studies."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .parameters import (NOMINAL_CONFIG, NOMINAL_GAINS, NOMINAL_MOTOR,
                         SystemConfig)
from .plant import varied_motor
from .run_simulations import FIGURE_DIR, RESULTS, run_one_scenario
from .scenarios import get_scenario

NAVY = "#0B1F33"
CYAN = "#00A8CC"
GREEN = "#2E9E6B"
RED = "#D64550"
GREY = "#718096"


def _savefig(fig: Any, stem: Path) -> None:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(f"{stem}.png", dpi=180, bbox_inches="tight")
    fig.savefig(f"{stem}.svg", bbox_inches="tight")
    plt.close(fig)


def compare_strategies() -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    trajectories: dict[str, dict[str, np.ndarray]] = {}
    for strategy in ("open_loop", "simple_pi", "cascade", "advanced"):
        print("Strategy:", strategy, flush=True)
        data, metrics = run_one_scenario(get_scenario("SIM02"), strategy=strategy,
                                         seed_offset=100, save=False, make_plots=False)
        trajectories[strategy] = data
        rows.append({"strategy": strategy, **metrics})
    frame = pd.DataFrame(rows)
    frame.to_csv(RESULTS / "strategy_comparison.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for strategy, data in trajectories.items():
        axes[0].plot(data["time_s"], data["speed_rpm"], label=strategy, lw=1.5)
        axes[1].plot(data["time_s"], data["current_A"], label=strategy, lw=1.5)
    axes[0].set(title="SIM02 — speed by control strategy", xlabel="Time (s)", ylabel="Speed (rpm)")
    axes[1].set(title="SIM02 — current by control strategy", xlabel="Time (s)", ylabel="Current (A)")
    for ax in axes:
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("VIRTUAL COMPARISON — open-loop and single-loop may trip deterministic protection", color=NAVY)
    fig.tight_layout()
    _savefig(fig, FIGURE_DIR / "strategy_comparison")
    return frame


def numerical_convergence() -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    reference: dict[str, float] | None = None
    for dt in (50.0e-6, 25.0e-6, 12.5e-6):
        cfg = replace(NOMINAL_CONFIG, dt=dt,
                      current_decimation=int(round(50.0e-6 / dt)),
                      speed_decimation=int(round(1.0e-3 / dt)),
                      record_decimation=int(round(0.5e-3 / dt)))
        print("Convergence dt:", dt, flush=True)
        data, metrics = run_one_scenario(get_scenario("SIM02"), cfg=cfg,
                                         save=False, make_plots=False)
        row = {"dt_us": dt * 1e6, "final_speed_rpm": metrics["speed_final_rpm"],
               "final_current_A": float(data["current_A"][-1]),
               "settling_time_2pct_s": metrics["settling_time_2pct_s"],
               "IAE_rad_s": metrics["IAE_rad_s"],
               "max_abs_current_A": metrics["max_abs_current_A"]}
        rows.append(row)
        if reference is None:
            reference = row
            row["final_speed_change_from_coarsest_rpm"] = 0.0
        else:
            row["final_speed_change_from_coarsest_rpm"] = row["final_speed_rpm"] - reference["final_speed_rpm"]
    frame = pd.DataFrame(rows)
    frame.to_csv(RESULTS / "numerical_convergence.csv", index=False)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(frame["dt_us"], frame["final_speed_rpm"], "o-", color=CYAN)
    ax.set(xscale="log", xlabel="RK4 integration step (µs; logarithmic axis)",
           ylabel="Final speed (rpm)", title="SIM02 — numerical convergence")
    ax.grid(True, which="both", alpha=0.25)
    _savefig(fig, FIGURE_DIR / "numerical_convergence")
    return frame


def parametric_sensitivity() -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    r_values = (0.70, 0.85, 1.00, 1.15, 1.30)
    j_values = (0.70, 0.85, 1.00, 1.15, 1.30, 1.50)
    for r_scale in r_values:
        for j_scale in j_values:
            motor = varied_motor(NOMINAL_MOTOR, resistance_scale=r_scale, inertia_scale=j_scale)
            _, metrics = run_one_scenario(get_scenario("SIM02"), motor=motor,
                                          seed_offset=200, save=False, make_plots=False)
            rows.append({"R_scale": r_scale, "J_scale": j_scale,
                         "R_ohm": motor.R, "J_kg_m2": motor.J,
                         "final_speed_rpm": metrics["speed_final_rpm"],
                         "steady_state_error_pct": metrics["steady_state_error_pct"],
                         "settling_time_2pct_s": metrics["settling_time_2pct_s"],
                         "max_abs_current_A": metrics["max_abs_current_A"],
                         "IAE_rad_s": metrics["IAE_rad_s"],
                         "fault_code": metrics["fault_code"]})
    frame = pd.DataFrame(rows)
    frame.to_csv(RESULTS / "parametric_sensitivity.csv", index=False)
    pivot = frame.pivot(index="R_scale", columns="J_scale", values="steady_state_error_pct")
    fig, ax = plt.subplots(figsize=(8, 5))
    image = ax.imshow(pivot.values, cmap="viridis", aspect="auto")
    ax.set_xticks(range(len(pivot.columns)), [str(x) for x in pivot.columns])
    ax.set_yticks(range(len(pivot.index)), [str(x) for x in pivot.index])
    ax.set(xlabel="Inertia scale J/Jnom", ylabel="Resistance scale R/Rnom",
           title="SIM02 — steady-state error (%) sensitivity map")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            ax.text(j, i, f"{pivot.iloc[i, j]:.2f}", ha="center", va="center", color="white", fontsize=8)
    fig.colorbar(image, ax=ax, label="Error (%)")
    _savefig(fig, FIGURE_DIR / "sensitivity_heatmap")
    return frame


def monte_carlo(count: int = 100) -> pd.DataFrame:
    if count < 100:
        raise ValueError("Monte-Carlo study requires at least 100 realizations")
    rng = np.random.default_rng(NOMINAL_CONFIG.random_seed + 5000)
    base = replace(get_scenario("SIM02"), duration=1.2, noise_current=0.02, noise_speed=1.0)
    rows: list[dict[str, Any]] = []
    for index in range(count):
        r_scale = float(np.clip(rng.normal(1.0, 0.05), 0.70, 1.30))
        j_scale = float(np.clip(rng.normal(1.0, 0.10), 0.70, 1.50))
        load = float(np.clip(rng.normal(0.12, 0.02), 0.0, 0.20))
        motor = varied_motor(NOMINAL_MOTOR, r_scale, j_scale)
        scenario = replace(base, load=load)
        _, metrics = run_one_scenario(scenario, motor=motor, seed_offset=1000 + index,
                                      save=False, make_plots=False)
        rows.append({"realization": index + 1, "R_scale": r_scale, "J_scale": j_scale,
                     "load_Nm": load, "final_speed_rpm": metrics["speed_final_rpm"],
                     "steady_state_error_pct": metrics["steady_state_error_pct"],
                     "settling_time_2pct_s": metrics["settling_time_2pct_s"],
                     "max_abs_current_A": metrics["max_abs_current_A"],
                     "IAE_rad_s": metrics["IAE_rad_s"],
                     "energy_consumed_J": metrics["energy_consumed_J"],
                     "max_temperature_C": metrics["max_temperature_C"],
                     "fault_code": metrics["fault_code"]})
        if (index + 1) % 20 == 0:
            print(f"Monte-Carlo: {index+1}/{count}", flush=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(RESULTS / "monte_carlo.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].hist(frame["steady_state_error_pct"], bins=18, color=CYAN, edgecolor="white")
    axes[0].set(title="Monte-Carlo — steady-state error", xlabel="Error (%)", ylabel="Realizations")
    axes[1].boxplot([frame["max_abs_current_A"], frame["IAE_rad_s"]], tick_labels=["Max |I| (A)", "IAE (rad·s)"])
    axes[1].set(title="Monte-Carlo — dispersion", ylabel="Value")
    for ax in axes:
        ax.grid(True, alpha=0.25)
    fig.suptitle(f"{count} independent realizations of the simulated plant", color=NAVY)
    fig.tight_layout()
    _savefig(fig, FIGURE_DIR / "monte_carlo")
    return frame


def run_analysis() -> dict[str, Any]:
    RESULTS.mkdir(parents=True, exist_ok=True)
    strategy = compare_strategies()
    convergence = numerical_convergence()
    sensitivity = parametric_sensitivity()
    mc = monte_carlo(100)
    summary = {
        "strategy_comparison": strategy[["strategy", "speed_final_rpm", "steady_state_error_pct", "max_abs_current_A", "fault_code"]].to_dict(orient="records"),
        "numerical_convergence": convergence.to_dict(orient="records"),
        "sensitivity_realizations": int(len(sensitivity)),
        "monte_carlo_realizations": int(len(mc)),
        "monte_carlo_error_mean_pct": float(mc["steady_state_error_pct"].mean()),
        "monte_carlo_error_max_pct": float(mc["steady_state_error_pct"].max()),
        "monte_carlo_fault_count": int((mc["fault_code"] != "NONE").sum()),
        "note": "All values are computed from the executed simulations.",
    }
    with open(RESULTS / "analysis_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False, allow_nan=False)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_analysis(), indent=2, ensure_ascii=False, allow_nan=False))
