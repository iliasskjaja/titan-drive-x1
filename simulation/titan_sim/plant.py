"""Virtual DC-motor plant with RK4 integration and simplified thermal model."""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from .parameters import MotorParameters, SystemConfig


@dataclass
class PlantState:
    current: float = 0.0       # A
    speed: float = 0.0         # rad/s
    temperature: float = 25.0  # deg C


class MotorPlant:
    def __init__(self, motor: MotorParameters = MotorParameters(),
                 cfg: SystemConfig = SystemConfig()) -> None:
        self.motor = motor
        self.cfg = cfg
        self.state = PlantState(temperature=cfg.ambient_c)

    def reset(self) -> None:
        self.state = PlantState(temperature=self.cfg.ambient_c)

    def derivatives(self, state: PlantState, voltage: float, load_torque: float,
                    vbus: float, rotor_blocked: bool = False,
                    freewheel: bool = False) -> PlantState:
        m = self.motor
        # In a latched fault the power stage is disabled.  An ideal diode
        # freewheeling path is assumed: current cannot reverse through the
        # off-state bridge.  This avoids the non-physical negative-current
        # surge produced by a simple voltage-source model with u=0.
        if freewheel and state.current <= 0.0:
            i = 0.0
            di = 0.0
        else:
            i = state.current
            di = (voltage - m.R * i - m.Ke * (0.0 if rotor_blocked else state.speed)) / m.L
        w = 0.0 if rotor_blocked else state.speed
        if rotor_blocked:
            dw = 0.0
        else:
            # Scenario load is a resisting-torque magnitude. Its direction
            # opposes actual rotation, including progressive reversal. At
            # standstill, static load holds the rotor until electromagnetic
            # torque exceeds that load; this prevents Coulomb-chatter at zero.
            if abs(w) <= 1.0e-6 and abs(m.Kt * i) <= load_torque + 1.0e-12:
                dw = 0.0
            else:
                if abs(w) > 1.0e-6:
                    direction = 1.0 if w > 0.0 else -1.0
                else:
                    direction = 1.0 if i >= 0.0 else -1.0
                load_signed = load_torque * direction
                dw = (m.Kt * i - m.B * w - load_signed) / m.J
        p_stage = power_stage_loss(vbus, i, self.cfg.pwm_hz) if not freewheel else 0.0
        p_thermal = m.R * i * i + m.B * w * w + p_stage
        dtemp = (p_thermal - (state.temperature - self.cfg.ambient_c) / self.cfg.thermal_rth) / self.cfg.thermal_cth
        return PlantState(di, dw, dtemp)

    def rk4_step(self, voltage: float, load_torque: float, vbus: float,
                 dt: float, rotor_blocked: bool = False,
                 freewheel: bool = False) -> PlantState:
        """One fixed-step RK4 integration with inputs held constant."""
        if rotor_blocked:
            self.state.speed = 0.0
        if freewheel and self.state.current < 0.0:
            self.state.current = 0.0
        s = self.state
        k1 = self.derivatives(s, voltage, load_torque, vbus, rotor_blocked, freewheel)
        s2 = PlantState(s.current + 0.5 * dt * k1.current,
                        s.speed + 0.5 * dt * k1.speed,
                        s.temperature + 0.5 * dt * k1.temperature)
        k2 = self.derivatives(s2, voltage, load_torque, vbus, rotor_blocked, freewheel)
        s3 = PlantState(s.current + 0.5 * dt * k2.current,
                        s.speed + 0.5 * dt * k2.speed,
                        s.temperature + 0.5 * dt * k2.temperature)
        k3 = self.derivatives(s3, voltage, load_torque, vbus, rotor_blocked, freewheel)
        s4 = PlantState(s.current + dt * k3.current,
                        s.speed + dt * k3.speed,
                        s.temperature + dt * k3.temperature)
        k4 = self.derivatives(s4, voltage, load_torque, vbus, rotor_blocked, freewheel)
        new_current = s.current + dt * (k1.current + 2*k2.current + 2*k3.current + k4.current) / 6.0
        if freewheel and new_current < 0.0:
            new_current = 0.0
        new_speed = 0.0 if rotor_blocked else s.speed + dt * (k1.speed + 2*k2.speed + 2*k3.speed + k4.speed) / 6.0
        if (not rotor_blocked and abs(new_speed) < 1.0e-3 and
                abs(self.motor.Kt * new_current) <= load_torque + 1.0e-12):
            new_speed = 0.0
        self.state = PlantState(
            new_current,
            new_speed,
            s.temperature + dt * (k1.temperature + 2*k2.temperature + 2*k3.temperature + k4.temperature) / 6.0,
        )
        if not all(math.isfinite(v) for v in (self.state.current, self.state.speed, self.state.temperature)):
            raise FloatingPointError("Non-finite plant state")
        return self.state

    def quantized_current(self, current: float) -> float:
        """12-bit ADC model of a bidirectional INA240A1 front end."""
        cfg = self.cfg
        vout = cfg.adc_vref / 2.0 + cfg.current_sense_gain * cfg.shunt_ohm * current
        vout = max(0.0, min(cfg.adc_vref, vout))
        code = int(round(vout / cfg.adc_lsb_v))
        code = max(0, min((1 << cfg.adc_bits) - 1, code))
        return (code * cfg.adc_lsb_v - cfg.adc_vref / 2.0) / (cfg.current_sense_gain * cfg.shunt_ohm)

    def quantized_speed(self, speed: float) -> float:
        cfg = self.cfg
        resolution = cfg.encoder_speed_resolution_rad_s
        return round(speed / resolution) * resolution

    def terminal_power(self, voltage: float) -> float:
        return voltage * self.state.current

    def mechanical_power(self, load_torque: float) -> float:
        # Useful mechanical output delivered to the load, excluding friction.
        # During regenerative/braking operation the load absorbs power instead.
        if self.state.current * self.state.speed < 0.0:
            return 0.0
        return abs(load_torque * self.state.speed)


def power_stage_loss(vbus: float, current: float, pwm_hz: float,
                     rds_on: float = 0.022, transition_s: float = 60.0e-9) -> float:
    """Average loss estimate for two conducting MOSFET paths.

    Conduction uses two devices in series. Switching loss is a simple
    linear-transition estimate; actual losses depend on commutation mode,
    gate charge and dead time and must be verified on hardware.
    """
    conduction = 2.0 * rds_on * current * current
    switching = 0.5 * abs(vbus * current) * transition_s * pwm_hz
    return conduction + switching


def varied_motor(base: MotorParameters, resistance_scale: float = 1.0,
                 inertia_scale: float = 1.0) -> MotorParameters:
    return replace(base, R=base.R * resistance_scale, J=base.J * inertia_scale)
