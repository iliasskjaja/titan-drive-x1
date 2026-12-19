"""Digital controllers, filters and deterministic fault handling.

The Python implementation is the reference for the portable Embedded C
controller used in the SIL comparison.  Keep both implementations aligned.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

from .parameters import ControllerGains, MotorParameters, SystemConfig


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass
class FirstOrderFilter:
    cutoff_hz: float
    dt: float
    value: float = 0.0

    def __post_init__(self) -> None:
        tau = 1.0 / (2.0 * math.pi * self.cutoff_hz)
        self.alpha = self.dt / (tau + self.dt)

    def update(self, sample: float) -> float:
        self.value += self.alpha * (sample - self.value)
        return self.value


@dataclass
class PIController:
    kp: float
    ki: float
    integral: float = 0.0
    last_raw: float = 0.0
    last_output: float = 0.0

    def reset(self) -> None:
        self.integral = 0.0
        self.last_raw = 0.0
        self.last_output = 0.0

    def step(self, error: float, dt: float, feedforward: float = 0.0,
             output_limit: float = math.inf) -> float:
        """PI with conditional-integration anti-windup.

        Integration is inhibited when the unsaturated output is beyond the
        limit and the error would push it further into saturation.  The
        feedforward term is included in the saturation decision.
        """
        limit = abs(output_limit)
        proportional = self.kp * error
        candidate_integral = self.integral + self.ki * error * dt
        raw = proportional + candidate_integral + feedforward
        push_further = ((raw > limit and error > 0.0) or
                        (raw < -limit and error < 0.0))
        if not push_further:
            self.integral = candidate_integral
        # Bound the state as an additional numerical safeguard.  It does not
        # replace anti-windup and is also implemented in the C reference.
        self.integral = clamp(self.integral, -limit, limit)
        raw = proportional + self.integral + feedforward
        self.last_raw = raw
        self.last_output = clamp(raw, -limit, limit)
        return self.last_output


@dataclass
class FaultManager:
    latch: bool = False
    code: str = "NONE"
    can_timer: float = 0.0
    stall_timer: float = 0.0

    def reset(self) -> None:
        self.latch = False
        self.code = "NONE"
        self.can_timer = 0.0
        self.stall_timer = 0.0

    def update(self, current: float, vbus: float, temperature: float, dt: float,
               current_sensor_ok: bool = True, encoder_ok: bool = True,
               can_ok: bool = True, rotor_blocked: bool = False,
               cfg: SystemConfig = SystemConfig()) -> str:
        if self.latch:
            return self.code
        # Deterministic protections have priority over any AI/diagnostic
        # output. Thresholds are design parameters of the protection layer.
        if not current_sensor_ok:
            self.latch, self.code = True, "CURRENT_SENSOR_LOST"
        elif not encoder_ok:
            self.latch, self.code = True, "ENCODER_LOST"
        elif temperature >= cfg.temperature_fault_c:
            self.latch, self.code = True, "OVERTEMPERATURE"
        elif vbus < cfg.v_min_fault:
            self.latch, self.code = True, "UNDERVOLTAGE"
        elif vbus > cfg.v_max_fault:
            self.latch, self.code = True, "OVERVOLTAGE"
        elif abs(current) >= cfg.i_fault:
            self.latch, self.code = True, "OVERCURRENT"
        elif not can_ok:
            self.can_timer += dt
            if self.can_timer >= 0.100:
                self.latch, self.code = True, "CAN_TIMEOUT"
        else:
            self.can_timer = 0.0
        if rotor_blocked and abs(current) > 2.0:
            self.stall_timer += dt
            if self.stall_timer >= 0.150:
                self.latch, self.code = True, "ROTOR_BLOCKED"
        else:
            self.stall_timer = 0.0
        return self.code


@dataclass
class CascadeController:
    motor: MotorParameters
    cfg: SystemConfig
    gains: ControllerGains
    strategy: str = "advanced"
    current_pi: PIController = field(init=False)
    speed_pi: PIController = field(init=False)
    current_filter: FirstOrderFilter = field(init=False)
    speed_filter: FirstOrderFilter = field(init=False)
    faults: FaultManager = field(default_factory=FaultManager)
    tick: int = field(default=0, init=False)
    reference_rpm: float = field(default=0.0, init=False)

    def __post_init__(self) -> None:
        self.current_pi = PIController(self.gains.kp_i, self.gains.ki_i)
        self.speed_pi = PIController(self.gains.kp_w, self.gains.ki_w)
        self.current_filter = FirstOrderFilter(self.cfg.current_cutoff_hz, self.cfg.current_dt)
        self.speed_filter = FirstOrderFilter(self.cfg.speed_cutoff_hz, self.cfg.current_dt)

    def reset(self) -> None:
        self.current_pi.reset()
        self.speed_pi.reset()
        self.current_filter.value = 0.0
        self.speed_filter.value = 0.0
        self.faults.reset()
        self.tick = 0
        self.reference_rpm = 0.0

    def step(self, current_measurement: float, speed_measurement: float,
             target_rpm: float, vbus: float, temperature: float,
             flags: dict[str, Any] | None = None) -> dict[str, Any]:
        flags = flags or {}
        self.tick += 1
        filtered_i = self.current_filter.update(current_measurement)
        filtered_w = self.speed_filter.update(speed_measurement)
        fault_code = self.faults.update(
            current_measurement, vbus, temperature, self.cfg.current_dt,
            current_sensor_ok=bool(flags.get("current_sensor_ok", True)),
            encoder_ok=bool(flags.get("encoder_ok", True)),
            can_ok=bool(flags.get("can_ok", True)),
            rotor_blocked=bool(flags.get("rotor_blocked", False)),
            cfg=self.cfg,
        )
        speed_tick = ((self.tick - 1) % 20 == 0)
        if speed_tick:
            max_delta = self.cfg.reference_ramp_rpm_s * self.cfg.speed_dt
            delta = target_rpm - self.reference_rpm
            self.reference_rpm += clamp(delta, -max_delta, max_delta)

        current_ref = 0.0
        voltage = 0.0
        raw_voltage = 0.0
        raw_current_ref = 0.0
        if not self.faults.latch:
            if self.strategy == "open_loop":
                # A deliberately open-loop comparison: no measurement feedback.
                voltage = clamp(vbus * target_rpm / self.cfg.speed_max_rpm, 0.0, vbus)
                current_ref = float("nan")
            elif self.strategy == "simple_pi":
                # Single-loop PI directly commanding voltage, for comparison only.
                if speed_tick:
                    voltage = self.speed_pi.step(
                        self.reference_rpm * 2.0 * math.pi / 60.0 - filtered_w,
                        self.cfg.speed_dt, output_limit=vbus)
                else:
                    voltage = self.speed_pi.last_output
                current_ref = float("nan")
            else:
                if speed_tick:
                    speed_error = self.reference_rpm * 2.0 * math.pi / 60.0 - filtered_w
                    raw_current_ref = self.speed_pi.step(
                        speed_error, self.cfg.speed_dt,
                        output_limit=self.cfg.current_limit)
                    current_ref = raw_current_ref
                else:
                    current_ref = self.speed_pi.last_output
                feedforward = 0.0
                if self.strategy == "advanced":
                    feedforward = self.motor.Ke * filtered_w
                voltage = self.current_pi.step(
                    current_ref - filtered_i, self.cfg.current_dt,
                    feedforward=feedforward, output_limit=max(0.0, vbus))
                raw_voltage = self.current_pi.last_raw
        else:
            self.speed_pi.integral = 0.0
            self.current_pi.integral = 0.0
        return {
            "voltage": voltage,
            "current_ref": current_ref,
            "speed_ref_rpm": self.reference_rpm,
            "fault": self.faults.code,
            "fault_latched": self.faults.latch,
            "raw_voltage": raw_voltage,
            "raw_current_ref": raw_current_ref,
            "filtered_current": filtered_i,
            "filtered_speed": filtered_w,
        }


def make_controller(strategy: str = "advanced", motor: MotorParameters = MotorParameters(),
                    cfg: SystemConfig = SystemConfig(),
                    gains: ControllerGains | None = None) -> CascadeController:
    return CascadeController(motor, cfg, gains or ControllerGains.from_parameters(motor, cfg), strategy)
