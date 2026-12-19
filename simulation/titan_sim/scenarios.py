"""Twenty-five reproducible virtual test scenarios.

A scenario is a test condition, not a promise of a passing result. Fault
injections are explicit and all random noise uses the project seed.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from .parameters import MotorParameters, SystemConfig
from .plant import varied_motor


@dataclass(frozen=True)
class Scenario:
    sid: str
    name: str
    duration: float
    description: str
    target_rpm: float = 3000.0
    load: float = 0.0
    vbus: float = 24.0
    noise_current: float = 0.0
    noise_speed: float = 0.0
    adc_quantize: bool = False
    encoder_quantize: bool = False
    delay_ticks: int = 0
    expected_fault: str = "NONE"
    target_fn: Any = None
    load_fn: Any = None
    vbus_fn: Any = None
    flags_fn: Any = None
    motor_fn: Any = None
    current_override_fn: Any = None
    temperature_override_fn: Any = None

    def inputs(self, t: float, base_motor: MotorParameters,
               cfg: SystemConfig) -> dict[str, Any]:
        target = self.target_fn(t) if self.target_fn else self.target_rpm
        load = self.load_fn(t) if self.load_fn else self.load
        vbus = self.vbus_fn(t) if self.vbus_fn else self.vbus
        flags = self.flags_fn(t) if self.flags_fn else {}
        motor = self.motor_fn(t, base_motor) if self.motor_fn else base_motor
        current_override = self.current_override_fn(t) if self.current_override_fn else None
        temperature_override = self.temperature_override_fn(t) if self.temperature_override_fn else None
        return {
            "target_rpm": target, "load": load, "vbus": vbus,
            "flags": flags, "motor": motor,
            "current_override": current_override,
            "temperature_override": temperature_override,
            "noise_current": self.noise_current,
            "noise_speed": self.noise_speed,
            "adc_quantize": self.adc_quantize,
            "encoder_quantize": self.encoder_quantize,
            "delay_ticks": self.delay_ticks,
        }


def _after(t: float, event: float = 0.8) -> bool:
    return t >= event


def _flags(**kwargs: Any) -> Any:
    def fn(t: float) -> dict[str, Any]:
        if not _after(t):
            return {}
        return kwargs
    return fn


def _motor_variation(resistance_scale: float = 1.0, inertia_scale: float = 1.0) -> Any:
    def fn(t: float, base: MotorParameters) -> MotorParameters:
        if _after(t):
            return varied_motor(base, resistance_scale, inertia_scale)
        return base
    return fn


def _piecewise(target_rpm: float, load: float, vbus: float) -> Any:
    # Used only to keep scenario definitions readable in generated sources.
    return None


SCENARIOS: list[Scenario] = [
    Scenario("SIM01", "No-load start", 2.0,
             "Start at 3000 rpm with zero load; verify nominal tracking.", load=0.0),
    Scenario("SIM02", "Loaded start", 2.5,
             "Start at 3000 rpm with the nominal 0.12 N m resisting torque.", load=0.12),
    Scenario("SIM03", "Reference changes", 2.5,
             "Change the reference between 1500 and 3000 rpm.",
             target_fn=lambda t: 1500.0 if t < 0.8 else (3000.0 if t < 1.6 else 1500.0)),
    Scenario("SIM04", "Load application", 2.5,
             "Apply 0.12 N m at 0.8 s while running at 3000 rpm.",
             load_fn=lambda t: 0.12 if t >= 0.8 else 0.0),
    Scenario("SIM05", "Load removal", 2.5,
             "Remove a 0.12 N m load at 1.2 s.",
             load_fn=lambda t: 0.12 if t < 1.2 else 0.0),
    Scenario("SIM06", "Bus voltage drop", 2.5,
             "Reduce DC bus from 24 V to 18 V at 0.8 s; 18 V is above the undervoltage fault threshold.",
             vbus_fn=lambda t: 18.0 if t >= 0.8 else 24.0),
    Scenario("SIM07", "Resistance variation", 2.5,
             "Increase motor resistance by 30 percent at 0.8 s.",
             load=0.12, motor_fn=_motor_variation(resistance_scale=1.30)),
    Scenario("SIM08", "Inertia increase", 2.5,
             "Increase rotor inertia by 50 percent at 0.8 s.",
             load=0.12, motor_fn=_motor_variation(inertia_scale=1.50)),
    Scenario("SIM09", "Inertia decrease", 2.5,
             "Decrease rotor inertia by 30 percent at 0.8 s.",
             load=0.12, motor_fn=_motor_variation(inertia_scale=0.70)),
    Scenario("SIM10", "Measurement noise", 2.5,
             "Add deterministic Gaussian current and speed measurement noise.",
             load=0.12, noise_current=0.05, noise_speed=2.0),
    Scenario("SIM11", "ADC quantization", 2.5,
             "Quantize the bidirectional current measurement with a 12-bit, 3.3 V ADC.",
             load=0.12, adc_quantize=True),
    Scenario("SIM12", "Encoder quantization", 2.5,
             "Quantize speed using a 1000 PPR encoder with quadrature x4 and 1 kHz sampling.",
             load=0.12, encoder_quantize=True),
    Scenario("SIM13", "Computation delay", 2.5,
             "Delay the voltage command by three current-control periods (150 microseconds).",
             load=0.12, delay_ticks=3),
    Scenario("SIM14", "Regulator saturation", 2.5,
             "Apply 0.25 N m, requiring more than the 5 A reference limit at 3000 rpm.",
             load=0.25),
    Scenario("SIM15", "Current sensor loss", 2.5,
             "Latch a current-sensor loss at 0.8 s and command a safe stop.",
             load=0.12, flags_fn=_flags(current_sensor_ok=False), expected_fault="CURRENT_SENSOR_LOST"),
    Scenario("SIM16", "Simulated overcurrent", 2.5,
             "Inject a 6.5 A current measurement at 0.8 s to exercise the deterministic overcurrent latch.",
             load=0.12, current_override_fn=lambda t: 6.5 if t >= 0.8 else None,
             expected_fault="OVERCURRENT"),
    Scenario("SIM17", "Simulated overtemperature", 2.5,
             "Inject a 90 deg C temperature measurement at 0.8 s.",
             load=0.12, temperature_override_fn=lambda t: 90.0 if t >= 0.8 else None,
             expected_fault="OVERTEMPERATURE"),
    Scenario("SIM18", "Undervoltage fault", 2.5,
             "Reduce the bus to 14 V at 0.8 s, below the 16 V undervoltage threshold.",
             vbus_fn=lambda t: 14.0 if t >= 0.8 else 24.0, expected_fault="UNDERVOLTAGE"),
    Scenario("SIM19", "Overvoltage fault", 2.5,
             "Raise the bus to 30 V at 0.8 s, above the 28 V overvoltage threshold.",
             vbus_fn=lambda t: 30.0 if t >= 0.8 else 24.0, expected_fault="OVERVOLTAGE"),
    Scenario("SIM20", "Rotor blocked", 2.5,
             "Block the rotor at 0.8 s. The faster 6 A overcurrent latch may preempt the 150 ms stall-persistence detector; both are safe deterministic protections.",
             load=0.12, flags_fn=_flags(rotor_blocked=True), expected_fault="OVERCURRENT"),
    Scenario("SIM21", "CAN loss", 2.5,
             "Remove CAN heartbeat at 0.8 s; latch after 100 ms without a valid heartbeat.",
             load=0.12, flags_fn=_flags(can_ok=False), expected_fault="CAN_TIMEOUT"),
    Scenario("SIM22", "Encoder loss", 2.5,
             "Latch an encoder loss at 0.8 s.",
             load=0.12, flags_fn=_flags(encoder_ok=False), expected_fault="ENCODER_LOST"),
    Scenario("SIM23", "Active braking", 2.5,
             "Command 3000 rpm until 0.8 s and then zero speed with the same current-limited controller.",
             load=0.12, target_fn=lambda t: 3000.0 if t < 0.8 else 0.0),
    Scenario("SIM24", "Progressive reversal", 3.0,
             "Ramp the reference progressively from +1500 rpm to -1500 rpm between 0.8 and 1.6 s.",
             target_fn=lambda t: 1500.0 if t < 0.8 else (-1500.0 if t >= 1.6 else 1500.0 - 3000.0 * (t - 0.8) / 0.8)),
    Scenario("SIM25", "Dynamic operating cycle", 3.2,
             "Cycle reference, load and bus voltage through normal operating conditions without injected faults.",
             target_fn=lambda t: 3000.0 if t < 0.6 else (1500.0 if t < 1.2 else (2400.0 if t < 1.8 else (0.0 if t < 2.4 else 3000.0))),
             load_fn=lambda t: 0.0 if t < 0.6 else (0.12 if t < 1.2 else (0.06 if t < 1.8 else (0.12 if t < 2.4 else 0.0))),
             vbus_fn=lambda t: 24.0 if t < 1.8 else (20.0 if t < 2.4 else 24.0)),
]

SCENARIO_MAP = {s.sid: s for s in SCENARIOS}


def get_scenario(sid: str) -> Scenario:
    if sid not in SCENARIO_MAP:
        raise KeyError(f"Unknown scenario {sid}; available: {', '.join(SCENARIO_MAP)}")
    return SCENARIO_MAP[sid]
