"""Real Software-in-the-Loop comparison of Python and compiled Embedded C."""
from __future__ import annotations

import ctypes
import json
from pathlib import Path
import subprocess
from typing import Any

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .controllers import make_controller
from .parameters import NOMINAL_CONFIG, NOMINAL_GAINS, NOMINAL_MOTOR
from .plant import MotorPlant
from .scenarios import get_scenario

ROOT = Path(__file__).resolve().parents[2]
C_DIR = ROOT / "firmware"
OUT_DIR = ROOT / "validation"


class PiController(ctypes.Structure):
    _fields_ = [(name, ctypes.c_float) for name in ("kp", "ki", "integral", "last_raw", "last_output")]


class SignalFilter(ctypes.Structure):
    _fields_ = [("alpha", ctypes.c_float), ("value", ctypes.c_float)]


class FaultManager(ctypes.Structure):
    _fields_ = [("latch", ctypes.c_int), ("code", ctypes.c_int),
                ("can_timer", ctypes.c_float), ("stall_timer", ctypes.c_float)]


class MotorController(ctypes.Structure):
    _fields_ = [("current_pi", PiController), ("speed_pi", PiController),
                ("current_filter", SignalFilter), ("speed_filter", SignalFilter),
                ("faults", FaultManager), ("tick", ctypes.c_uint32),
                ("reference_rpm", ctypes.c_float)]


class MotorControlOutput(ctypes.Structure):
    _fields_ = [(name, ctypes.c_float) for name in
                ("voltage", "current_ref", "speed_ref_rpm", "raw_voltage",
                 "raw_current_ref", "filtered_current", "filtered_speed")] + [
                ("fault_code", ctypes.c_int), ("fault_latched", ctypes.c_int)]


def ensure_library() -> Path:
    library = C_DIR / "build" / "libtitan_control.so"
    if not library.exists():
        subprocess.run(["make", "shared"], cwd=C_DIR, check=True)
    return library


def load_library() -> tuple[ctypes.CDLL, Path]:
    library_path = ensure_library()
    lib = ctypes.CDLL(str(library_path))
    lib.motor_control_init.argtypes = [ctypes.POINTER(MotorController)]
    lib.motor_control_init.restype = None
    lib.motor_control_step.argtypes = [
        ctypes.POINTER(MotorController), ctypes.c_float, ctypes.c_float,
        ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_uint32,
        ctypes.POINTER(MotorControlOutput)]
    lib.motor_control_step.restype = None
    return lib, library_path


def run_sil(duration_s: float = 1.5) -> dict[str, Any]:
    """Run two identical plants, one driven by each controller implementation.

    This is SIL: the C controller is compiled and executed on the host, while
    the plant remains the Python reference model. It is not PIL or HIL.
    """
    lib, library_path = load_library()
    c_controller = MotorController()
    lib.motor_control_init(ctypes.byref(c_controller))
    py_controller = make_controller("advanced", NOMINAL_MOTOR, NOMINAL_CONFIG, NOMINAL_GAINS)
    py_plant = MotorPlant(NOMINAL_MOTOR, NOMINAL_CONFIG)
    c_plant = MotorPlant(NOMINAL_MOTOR, NOMINAL_CONFIG)
    scenario = get_scenario("SIM02")
    cfg = NOMINAL_CONFIG
    steps = int(round(duration_s / cfg.dt))
    rows: list[dict[str, float]] = []
    control_rows: list[dict[str, float]] = []
    c_output = MotorControlOutput()

    for n in range(steps + 1):
        t = n * cfg.dt
        if n % cfg.current_decimation == 0:
            inputs = scenario.inputs(t, NOMINAL_MOTOR, cfg)
            py_control = py_controller.step(
                py_plant.state.current, py_plant.state.speed,
                float(inputs["target_rpm"]), float(inputs["vbus"]),
                py_plant.state.temperature, {})
            lib.motor_control_step(
                ctypes.byref(c_controller), ctypes.c_float(c_plant.state.current),
                ctypes.c_float(c_plant.state.speed), ctypes.c_float(inputs["target_rpm"]),
                ctypes.c_float(inputs["vbus"]), ctypes.c_float(c_plant.state.temperature),
                ctypes.c_uint32(0), ctypes.byref(c_output))
            control_rows.append({
                "time_s": t,
                "python_voltage_V": float(py_control["voltage"]),
                "c_voltage_V": float(c_output.voltage),
                "python_current_ref_A": float(py_control["current_ref"]),
                "c_current_ref_A": float(c_output.current_ref),
                "python_speed_ref_rpm": float(py_control["speed_ref_rpm"]),
                "c_speed_ref_rpm": float(c_output.speed_ref_rpm),
            })
            py_voltage = float(py_control["voltage"])
            c_voltage = float(c_output.voltage)
        if n % cfg.record_decimation == 0 or n == steps:
            rows.append({
                "time_s": t,
                "python_speed_rpm": py_plant.state.speed * 60.0 / (2.0 * np.pi),
                "c_speed_rpm": c_plant.state.speed * 60.0 / (2.0 * np.pi),
                "python_current_A": py_plant.state.current,
                "c_current_A": c_plant.state.current,
                "python_voltage_V": py_voltage,
                "c_voltage_V": c_voltage,
            })
        if n == steps:
            break
        inputs = scenario.inputs(t, NOMINAL_MOTOR, cfg)
        py_plant.rk4_step(py_voltage, float(inputs["load"]), float(inputs["vbus"]), cfg.dt)
        c_plant.rk4_step(c_voltage, float(inputs["load"]), float(inputs["vbus"]), cfg.dt)

    trajectory = pd.DataFrame(rows)
    control = pd.DataFrame(control_rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    trajectory.to_csv(OUT_DIR / "SIL_comparison.csv", index=False)
    control.to_csv(OUT_DIR / "SIL_controller_outputs.csv", index=False)
    speed_error = trajectory["c_speed_rpm"] - trajectory["python_speed_rpm"]
    current_error = trajectory["c_current_A"] - trajectory["python_current_A"]
    voltage_error = control["c_voltage_V"] - control["python_voltage_V"]
    current_ref_error = control["c_current_ref_A"] - control["python_current_ref_A"]
    summary = {
        "validation_type": "SIL — compiled C controller against Python plant/reference controller",
        "duration_s": duration_s,
        "c_library": str(library_path),
        "c_library_sha256": __import__("hashlib").sha256(library_path.read_bytes()).hexdigest(),
        "samples_trajectory": int(len(trajectory)),
        "samples_control": int(len(control)),
        "max_abs_voltage_error_V": float(np.max(np.abs(voltage_error))),
        "max_abs_current_reference_error_A": float(np.max(np.abs(current_ref_error))),
        "max_abs_speed_error_rpm": float(np.max(np.abs(speed_error))),
        "rms_speed_error_rpm": float(np.sqrt(np.mean(speed_error ** 2))),
        "max_abs_current_error_A": float(np.max(np.abs(current_error))),
        "final_speed_error_rpm": float(speed_error.iloc[-1]),
        "tolerances": {"voltage_V": 0.05, "current_reference_A": 0.05,
                       "speed_rpm": 1.0, "current_A": 0.05},
    }
    summary["status"] = "PASS" if (
        summary["max_abs_voltage_error_V"] <= 0.05 and
        summary["max_abs_current_reference_error_A"] <= 0.05 and
        summary["max_abs_speed_error_rpm"] <= 1.0 and
        summary["max_abs_current_error_A"] <= 0.05) else "FAIL"
    with open(OUT_DIR / "SIL_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    axes[0].plot(trajectory["time_s"], trajectory["python_speed_rpm"], label="Python reference", color="#0B1F33")
    axes[0].plot(trajectory["time_s"], trajectory["c_speed_rpm"], label="Compiled C / SIL", color="#00A8CC", ls="--")
    axes[0].set(ylabel="Speed (rpm)", title="MIL/SIL comparison — SIM02 loaded start")
    axes[0].legend()
    axes[1].plot(control["time_s"], voltage_error, color="#D64550", label="C - Python voltage")
    axes[1].set(xlabel="Time (s)", ylabel="Voltage error (V)")
    axes[1].legend()
    for ax in axes:
        ax.grid(True, alpha=0.25)
    fig.suptitle(f"SIL status: {summary['status']} — compiled C controller vs Python reference", color="#0B1F33")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "MIL_vs_SIL.png", dpi=180, bbox_inches="tight")
    fig.savefig(OUT_DIR / "MIL_vs_SIL.svg", bbox_inches="tight")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_sil(), indent=2))
