"""Performance indicators computed from simulated trajectories.

Dynamic scenarios are evaluated on the final relevant segment for step-response
indicators. Whole-trajectory integration indices and energy balances are kept
separate so that a reference change is not misreported as an overshoot.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from .parameters import MotorParameters, SystemConfig


def _integrate(y: np.ndarray, x: np.ndarray) -> float:
    if hasattr(np, "trapezoid"):
        return float(np.trapezoid(y, x))
    return float(np.trapz(y, x))


def _first_crossing(t: np.ndarray, y: np.ndarray, level: float) -> float:
    indices = np.flatnonzero(y >= level)
    return float(t[indices[0]]) if indices.size else float("nan")


def _settling_time(t: np.ndarray, y: np.ndarray, reference: float, band: float) -> float:
    outside = np.flatnonzero(np.abs(y - reference) > band)
    if not outside.size:
        return 0.0
    if outside[-1] >= len(t) - 1:
        return float("inf")
    return float(t[outside[-1] + 1] - t[0])


def _segment_start(sid: str) -> float:
    # Start of the final relevant operating segment for step-response metrics.
    return {
        "SIM03": 1.6, "SIM04": 0.8, "SIM05": 1.2, "SIM06": 0.8,
        "SIM07": 0.8, "SIM08": 0.8, "SIM09": 0.8,
        "SIM23": 0.8, "SIM24": 1.75, "SIM25": 2.55,
    }.get(sid, 0.0)


def compute_metrics(data: dict[str, np.ndarray], scenario: Any,
                    motor: MotorParameters, cfg: SystemConfig) -> dict[str, Any]:
    # Whole-trajectory arrays for energy, integration indices and fault timing.
    t_all = data["time_s"]
    current_all = data["current_A"]
    voltage_all = data["voltage_V"]
    temp_all = data["temperature_C"]
    p_elec_all = data["power_elec_W"]
    p_mech_all = data["power_mech_W"]
    fault_latched_all = data["fault_latched"].astype(bool)
    fault_indices = np.flatnonzero(fault_latched_all)
    fault_time = float(t_all[fault_indices[0]]) if fault_indices.size else float("nan")
    fault_code = str(data["fault"][-1]) if len(data["fault"]) else "NONE"

    start = _segment_start(scenario.sid)
    mask = t_all >= start - 1e-12
    if not np.any(mask):
        mask = np.ones(len(t_all), dtype=bool)
    segment = {key: value[mask] for key, value in data.items()
               if isinstance(value, np.ndarray) and len(value) == len(t_all)}
    t = segment["time_s"]
    speed = segment["speed_rpm"]
    ref = segment["speed_ref_rpm"]
    ref_final = float(ref[-1])
    start_speed = float(speed[0])
    delta = ref_final - start_speed
    magnitude = max(abs(ref_final), abs(delta), 1.0)

    step_threshold = max(50.0, 0.10 * abs(ref_final))
    has_step = abs(delta) > step_threshold
    if has_step:
        progress = (speed - start_speed) / delta
        rise_10 = _first_crossing(t, progress, 0.10)
        rise_90 = _first_crossing(t, progress, 0.90)
        rise_time = rise_90 - rise_10 if np.isfinite(rise_10) and np.isfinite(rise_90) else float("nan")
        direction = 1.0 if delta > 0 else -1.0
        overshoot = max(0.0, float(np.max((speed - ref_final) * direction)) / abs(delta) * 100.0)
    else:
        rise_time = float("nan")
        overshoot = float("nan")
    settling_2 = _settling_time(t, speed, ref_final, 0.02 * magnitude)
    settling_5 = _settling_time(t, speed, ref_final, 0.05 * magnitude)
    tail = speed[max(0, int(0.9 * len(speed))):]
    steady_error = abs(float(np.mean(tail)) - ref_final) / magnitude * 100.0

    # Whole-trajectory error indices use the ramped reference, including all
    # reference and load events.
    ref_rad_all = data["speed_ref_rpm"] * 2.0 * math.pi / 60.0
    speed_rad_all = data["speed_rpm"] * 2.0 * math.pi / 60.0
    error = speed_rad_all - ref_rad_all
    iae = _integrate(np.abs(error), t_all)
    ise = _integrate(error ** 2, t_all)
    itae = _integrate(np.abs(error) * t_all, t_all)
    energy_in = _integrate(np.maximum(p_elec_all, 0.0), t_all)
    energy_recovered = _integrate(np.maximum(-p_elec_all, 0.0), t_all)
    energy_mech = _integrate(np.maximum(p_mech_all, 0.0), t_all)
    copper_energy = _integrate(motor.R * current_all ** 2, t_all)
    friction_energy = _integrate(motor.B * speed_rad_all ** 2, t_all)
    efficiency = 100.0 * energy_mech / energy_in if energy_in > 1.0e-9 else float("nan")
    if fault_indices.size:
        after = fault_indices[0]
        safe_stop_max = float(np.max(np.abs(voltage_all[after:]))) if after < len(voltage_all) else float("nan")
    else:
        safe_stop_max = float("nan")

    fault_scenario = scenario.expected_fault != "NONE"
    review_notes = {
        "SIM14": "INFEASIBLE OVERLOAD: at the 5 A reference limit, Kt*I=0.25 N m equals the applied load before friction; zero speed and 100% static error are expected, not a hidden passing result.",
        "SIM18": "UNDERVOLTAGE latch commands zero terminal voltage. With zero injected load, the unloaded rotor coasts down through friction; zero voltage does not mean zero speed.",
        "SIM19": "OVERVOLTAGE latch commands zero terminal voltage. With zero injected load, the unloaded rotor coasts down through friction; zero voltage does not mean zero speed.",
        "SIM20": "The 6 A overcurrent latch fires before the 150 ms rotor-blocked persistence detector. OVERCURRENT is the expected first deterministic fault; rotor-blocked logic remains independently tested.",
        "SIM21": "CAN timeout commands zero terminal voltage. The loaded rotor approaches standstill; the small residual speed is a virtual friction/static-load model result, not a hardware measurement.",
    }
    post_fault_speed = float(speed[-1]) if fault_indices.size else None
    requirements = {
        "static_error_lt_2pct": bool(steady_error < 2.0) if not fault_scenario else None,
        "overshoot_lt_10pct": bool(overshoot < 10.0) if not fault_scenario and has_step else None,
        "response_lt_500ms": bool(settling_2 < 0.5) if not fault_scenario else None,
        "current_below_fault_threshold": bool(np.max(np.abs(current_all)) < cfg.i_fault) if not fault_scenario else None,
        "fault_expected_detected": bool(fault_indices.size) if fault_scenario else None,
        "safe_stop_after_fault": bool(safe_stop_max < 1.0e-6) if fault_scenario and fault_indices.size else None,
    }
    scope = "final segment after last event; whole-trajectory IAE/ISE/ITAE and energy" if start > 0 else "whole trajectory"
    if fault_scenario:
        scope = "fault detection and safe stop; speed indices are descriptive only"
    return {
        "scenario": scenario.sid,
        "name": scenario.name,
        "duration_s": float(t_all[-1]),
        "analysis_start_s": start,
        "reference_final_rpm": ref_final,
        "speed_final_rpm": float(speed[-1]),
        "rise_time_10_90_s": rise_time,
        "settling_time_2pct_s": settling_2,
        "settling_time_5pct_s": settling_5,
        "overshoot_pct": overshoot,
        "steady_state_error_pct": steady_error,
        "max_abs_current_A": float(np.max(np.abs(current_all))),
        "max_current_A": float(np.max(current_all)),
        "min_current_A": float(np.min(current_all)),
        "rms_current_A": float(np.sqrt(np.mean(current_all ** 2))),
        "max_abs_torque_Nm": float(np.max(np.abs(motor.Kt * current_all))),
        "max_electric_power_W": float(np.max(p_elec_all)),
        "rms_electric_power_W": float(np.sqrt(np.mean(p_elec_all ** 2))),
        "max_mechanical_power_W": float(np.max(p_mech_all)),
        "energy_consumed_J": energy_in,
        "energy_recovered_J": energy_recovered,
        "mechanical_energy_J": energy_mech,
        "copper_loss_energy_J": copper_energy,
        "friction_loss_energy_J": friction_energy,
        "simulated_efficiency_pct": efficiency,
        "IAE_rad_s": iae,
        "ISE_rad2_s2": ise,
        "ITAE_rad_s2": itae,
        "max_temperature_C": float(np.max(temp_all)),
        "fault_code": fault_code,
        "fault_detection_time_s": fault_time,
        "safe_stop_max_voltage_V": safe_stop_max,
        "safe_stop_definition": "Maximum absolute commanded terminal voltage after the first latch; this is not proof of zero rotor speed.",
        "post_fault_final_speed_rpm": post_fault_speed,
        "rotor_stopped_at_end": bool(abs(float(speed[-1])) < 1.0) if fault_indices.size else None,
        "scenario_review_note": review_notes.get(scenario.sid, ""),
        "metrics_scope": scope,
        **requirements,
    }


def metrics_to_row(metrics: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in metrics.items() if not isinstance(v, (dict, list))}
