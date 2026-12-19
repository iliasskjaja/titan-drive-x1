"""Executed automated validation suite for TITAN DRIVE X1.

Run with: PYTHONPATH=simulation pytest -q validation/test_validation.py
The suite covers the model, the controller, the SIL comparison, the CAN codec and the
dashboard build.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

os.environ.setdefault("MPLCONFIGDIR", "/tmp/titan_mpl")
import joblib
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys_path = str(ROOT / "simulation")
import sys
sys.path.insert(0, sys_path)

from titan_sim.controllers import FaultManager, PIController, FirstOrderFilter, make_controller
from titan_sim.parameters import NOMINAL_CONFIG, NOMINAL_MOTOR, physical_consistency_report
from titan_sim.plant import MotorPlant
from titan_sim.scenarios import get_scenario

RESULTS = ROOT / "simulation/results"


def metric(sid: str) -> dict:
    return json.loads((RESULTS / "csv" / f"{sid}_metrics.json").read_text())


def frame(sid: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS / "csv" / f"{sid}.csv")


def test_physical_constants() -> None:
    assert NOMINAL_MOTOR.Kt == NOMINAL_MOTOR.Ke
    assert NOMINAL_MOTOR.R > 0 and NOMINAL_MOTOR.L > 0 and NOMINAL_MOTOR.J > 0
    assert len(physical_consistency_report()) >= 5


def test_voltage_feasibility() -> None:
    omega = NOMINAL_CONFIG.speed_max_rad_s
    required = NOMINAL_MOTOR.Ke * omega + NOMINAL_MOTOR.R * NOMINAL_CONFIG.i_reference_max
    assert required < NOMINAL_CONFIG.v_nom
    assert NOMINAL_CONFIG.v_nom * NOMINAL_CONFIG.i_reference_max == pytest.approx(120.0)


def test_pi_anti_windup() -> None:
    pi = PIController(1.0, 10.0)
    for _ in range(100):
        output = pi.step(100.0, 0.01, output_limit=5.0)
    assert output == 5.0
    assert abs(pi.integral) <= 5.0


def test_pi_saturation() -> None:
    pi = PIController(2.0, 0.0)
    assert pi.step(-3.0, 0.001, output_limit=4.0) == -4.0
    assert pi.step(3.0, 0.001, output_limit=4.0) == 4.0


def test_filter_converges() -> None:
    filt = FirstOrderFilter(100.0, 0.001)
    value = 0.0
    for _ in range(1000):
        value = filt.update(10.0)
    assert value == pytest.approx(10.0, abs=1e-3)


@pytest.mark.parametrize("current,vbus,temp,flags,expected", [
    (6.0, 24.0, 25.0, {}, "OVERCURRENT"),
    (0.0, 24.0, 90.0, {}, "OVERTEMPERATURE"),
    (0.0, 14.0, 25.0, {}, "UNDERVOLTAGE"),
    (0.0, 30.0, 25.0, {}, "OVERVOLTAGE"),
    (0.0, 24.0, 25.0, {"current_sensor_ok": False}, "CURRENT_SENSOR_LOST"),
    (0.0, 24.0, 25.0, {"encoder_ok": False}, "ENCODER_LOST"),
])
def test_fault_thresholds(current, vbus, temp, flags, expected) -> None:
    manager = FaultManager()
    code = manager.update(current, vbus, temp, 0.001,
                          current_sensor_ok=flags.get("current_sensor_ok", True),
                          encoder_ok=flags.get("encoder_ok", True), cfg=NOMINAL_CONFIG)
    assert code == expected
    assert manager.latch


def test_can_timeout_persistence() -> None:
    manager = FaultManager()
    for _ in range(99):
        code = manager.update(0.0, 24.0, 25.0, 0.001, can_ok=False, cfg=NOMINAL_CONFIG)
    assert not manager.latch
    code = manager.update(0.0, 24.0, 25.0, 0.001, can_ok=False, cfg=NOMINAL_CONFIG)
    assert code == "CAN_TIMEOUT" and manager.latch


def test_stall_persistence() -> None:
    manager = FaultManager()
    for _ in range(149):
        manager.update(3.0, 24.0, 25.0, 0.001, rotor_blocked=True, cfg=NOMINAL_CONFIG)
    assert not manager.latch
    code = manager.update(3.0, 24.0, 25.0, 0.001, rotor_blocked=True, cfg=NOMINAL_CONFIG)
    assert code == "ROTOR_BLOCKED"


def test_adc_resolution() -> None:
    assert 0.003 < NOMINAL_CONFIG.current_adc_resolution_a < 0.005
    plant = MotorPlant()
    assert abs(plant.quantized_current(1.0) - 1.0) <= NOMINAL_CONFIG.current_adc_resolution_a


def test_adc_bidirectional() -> None:
    plant = MotorPlant()
    assert plant.quantized_current(2.0) > 0
    assert plant.quantized_current(-2.0) < 0


def test_encoder_resolution() -> None:
    plant = MotorPlant()
    resolution = NOMINAL_CONFIG.encoder_speed_resolution_rad_s
    assert resolution > 0
    assert abs(plant.quantized_speed(10.0) - 10.0) <= resolution / 2 + 1e-9


def test_rk4_finite() -> None:
    plant = MotorPlant()
    for _ in range(100):
        state = plant.rk4_step(12.0, 0.0, 24.0, NOMINAL_CONFIG.dt)
    assert np.isfinite([state.current, state.speed, state.temperature]).all()


def test_energy_balance_steady() -> None:
    data = frame("SIM02").tail(100)
    residual = (data["voltage_V"] * data["current_A"] -
                (NOMINAL_MOTOR.R * data["current_A"] ** 2 +
                 NOMINAL_MOTOR.Ke * data["speed_rad_s"] * data["current_A"]))
    assert residual.abs().mean() < 0.01


def test_energy_monotonic() -> None:
    for sid in ("SIM01", "SIM02", "SIM23", "SIM25"):
        assert frame(sid)["energy_consumed_J"].is_monotonic_increasing


@pytest.mark.parametrize("sid", ["SIM01", "SIM02", "SIM10", "SIM11", "SIM12", "SIM13"])
def test_nominal_static_error(sid) -> None:
    assert metric(sid)["steady_state_error_pct"] < 2.0
    assert np.isfinite(frame(sid)["speed_rpm"]).all()


@pytest.mark.parametrize("sid", ["SIM01", "SIM02"])
def test_nominal_response(sid) -> None:
    assert metric(sid)["settling_time_2pct_s"] < 0.5


@pytest.mark.parametrize("sid", ["SIM01", "SIM02", "SIM03"])
def test_nominal_overshoot(sid) -> None:
    assert metric(sid)["overshoot_pct"] < 10.0


@pytest.mark.parametrize("sid", ["SIM01", "SIM02", "SIM10", "SIM11", "SIM12", "SIM13"])
def test_normal_current_below_fault(sid) -> None:
    assert metric(sid)["max_abs_current_A"] < NOMINAL_CONFIG.i_fault


@pytest.mark.parametrize("sid", ["SIM15", "SIM16", "SIM17", "SIM18", "SIM19", "SIM20", "SIM21", "SIM22"])
def test_fault_detection_and_safe_stop(sid) -> None:
    m = metric(sid)
    assert m["fault_code"] == get_scenario(sid).expected_fault
    assert np.isfinite(m["fault_detection_time_s"])
    assert m["safe_stop_max_voltage_V"] == pytest.approx(0.0, abs=1e-6)


def test_saturation_scenario() -> None:
    m = metric("SIM14")
    assert m["max_abs_current_A"] <= 5.1
    assert m["speed_final_rpm"] < 100.0


def test_braking_scenario() -> None:
    assert abs(metric("SIM23")["speed_final_rpm"]) < 1.0


def test_reversal_scenario() -> None:
    m = metric("SIM24")
    assert m["speed_final_rpm"] < 0
    assert abs(m["speed_final_rpm"] + 1500.0) < 30.0


def test_dynamic_scenario_finite() -> None:
    data = frame("SIM25")
    assert np.isfinite(data[["current_A", "speed_rpm", "voltage_V", "temperature_C"]]).all().all()


def test_sil_execution() -> None:
    summary = json.loads((ROOT / "validation" / "SIL_summary.json").read_text())
    assert summary["status"] == "PASS"
    assert summary["max_abs_speed_error_rpm"] < 1.0
    assert summary["samples_control"] > 1000


def test_c_unit_executable() -> None:
    executable = ROOT / "firmware" / "build" / "titan_unit_tests"
    result = subprocess.run([str(executable)], capture_output=True, text=True, check=True)
    assert "38 checks PASS" in result.stdout


def test_can_c_interop() -> None:
    report = json.loads((ROOT / "can" / "can_c_interop.json").read_text())
    assert report["status"] == "PASS"
    assert report["check_count"] >= 8
    assert report["bus"] == "isolated virtual bus"


def test_can_virtual_roundtrip() -> None:
    report = json.loads((ROOT / "can" / "can_validation.json").read_text())
    assert report["status"] == "PASS"
    assert report["frames_roundtrip"] == 8
    assert report["bus"] == "isolated virtual bus"


def test_monte_carlo_count() -> None:
    data = pd.read_csv(RESULTS / "monte_carlo.csv")
    assert len(data) >= 100
    assert data["realization"].nunique() == len(data)


def test_sensitivity_count() -> None:
    data = pd.read_csv(RESULTS / "parametric_sensitivity.csv")
    assert len(data) >= 30
    assert {"R_scale", "J_scale"}.issubset(data.columns)


def test_ai_group_separation() -> None:
    data = pd.read_csv(ROOT / "simulation/ai" / "dataset.csv")
    train_groups = set(data.loc[data["split"] == "TRAIN", "source_group"])
    test_groups = set(data.loc[data["split"] == "TEST", "source_group"])
    assert train_groups.isdisjoint(test_groups)
    assert len(test_groups) >= 5


def test_ai_serialized_model() -> None:
    payload = joblib.load(ROOT / "simulation/ai" / "titan_diagnostic_model.joblib")
    test = pd.read_csv(ROOT / "simulation/ai" / "test.csv")
    predictions = payload["model"].predict(test[payload["features"]].to_numpy(dtype=float))
    assert len(predictions) == len(test)
    assert set(predictions).issubset(set(payload["classes"]))


def test_dashboard_contains_real_mode_and_data() -> None:
    dashboard = ROOT / "dashboard" / "index.html"
    text = dashboard.read_text(encoding="utf-8")
    assert "SIMULATION / SOFTWARE-IN-THE-LOOP" in text
    assert "SIM25" in text and "Kalman" in text and "canReport" in text
    assert dashboard.stat().st_size > 100_000


def test_result_json_is_strict() -> None:
    def reject_constant(value):
        raise ValueError(f"Non-standard JSON constant: {value}")
    for path in ROOT.rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)


def test_scenario_review_preserves_anomalies() -> None:
    rows = json.loads((RESULTS / "scenario_review.json").read_text())
    by_id = {row["scenario"]: row for row in rows}
    assert len(rows) == 25
    assert "INFEASIBLE" in by_id["SIM14"]["status"]
    assert "coast" in by_id["SIM18"]["note"]
    assert by_id["SIM18"]["max_abs_command_voltage_after_fault_V"] == 0.0
    assert by_id["SIM20"]["observed_fault"] == "OVERCURRENT"


def test_original_inertia_baseline_executed() -> None:
    summary = json.loads((RESULTS / "original_inertia" / "summary.json").read_text())
    rows = json.loads((RESULTS / "original_inertia" / "original_inertia_comparison.json").read_text())
    assert summary["original_J_kg_m2"] == 0.0002
    assert summary["adapted_J_kg_m2"] == 0.0001
    assert len(rows) == 6
    assert all(row["executed"] and row["virtual_only"] for row in rows)
