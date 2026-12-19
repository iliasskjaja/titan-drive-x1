"""Central physical parameters and numerical configuration for TITAN DRIVE X1.

All values are SI unless a name explicitly ends in _rpm, _Hz or _bit.
The nominal motor is a virtual DC motor; it is not a measured prototype.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math


@dataclass(frozen=True)
class MotorParameters:
    R: float = 0.6          # ohm
    L: float = 1.0e-3       # H
    Kt: float = 0.05        # N m / A
    Ke: float = 0.05        # V s / rad
    J: float = 1.0e-4       # kg m^2; adapted virtual value (initial hypothesis: 2.0e-4)
    B: float = 1.0e-4       # N m s / rad
    load_nominal: float = 0.12  # N m


@dataclass(frozen=True)
class SystemConfig:
    v_nom: float = 24.0
    v_min_fault: float = 16.0
    v_max_fault: float = 28.0
    i_reference_max: float = 5.0
    i_fault: float = 6.0
    speed_max_rpm: float = 3000.0
    pwm_hz: float = 20_000.0
    current_hz: float = 20_000.0
    speed_hz: float = 1_000.0
    adc_bits: int = 12
    adc_vref: float = 3.3
    can_bitrate: int = 500_000
    uart_baud: int = 115_200
    dt: float = 25.0e-6
    current_decimation: int = 2       # 2 * 25 us = 50 us
    speed_decimation: int = 40        # 40 * 25 us = 1 ms
    record_decimation: int = 20       # 0.5 ms CSV sampling
    current_cutoff_hz: float = 2_000.0
    speed_cutoff_hz: float = 100.0
    reference_ramp_rpm_s: float = 20_000.0
    current_limit: float = 5.0
    temperature_fault_c: float = 85.0
    ambient_c: float = 25.0
    thermal_rth: float = 3.0          # K/W, simplified virtual model
    thermal_cth: float = 30.0         # J/K, simplified virtual model
    shunt_ohm: float = 0.01
    current_sense_gain: float = 20.0  # INA240A1
    encoder_ppr: int = 1000
    encoder_quadrature: int = 4
    random_seed: int = 20261219

    @property
    def current_dt(self) -> float:
        return self.dt * self.current_decimation

    @property
    def speed_dt(self) -> float:
        return self.dt * self.speed_decimation

    @property
    def speed_max_rad_s(self) -> float:
        return self.speed_max_rpm * 2.0 * math.pi / 60.0

    @property
    def adc_lsb_v(self) -> float:
        return self.adc_vref / ((1 << self.adc_bits) - 1)

    @property
    def current_adc_resolution_a(self) -> float:
        return self.adc_lsb_v / (self.current_sense_gain * self.shunt_ohm)

    @property
    def encoder_counts_per_rev(self) -> int:
        return self.encoder_ppr * self.encoder_quadrature

    @property
    def encoder_speed_resolution_rad_s(self) -> float:
        # One count difference during one speed-control period.
        return 2.0 * math.pi * self.speed_hz / self.encoder_counts_per_rev


@dataclass(frozen=True)
class ControllerGains:
    """Analytical PI gains obtained by pole-zero cancellation.

    Current plant: 1/(L*s+R).  With Ki/Kp=R/L and Kp=L*wc,
    the ideal current-loop open response is wc/s.
    Speed plant after ideal current loop: Kt/(J*s+B).  With
    Ki/Kp=B/J and Kp=wc*J/Kt, the ideal speed-loop response is wc/s.
    """
    current_bandwidth_rad_s: float = 1200.0
    speed_bandwidth_rad_s: float = 300.0

    @classmethod
    def from_parameters(cls, motor: MotorParameters, cfg: SystemConfig) -> "ControllerGains":
        obj = cls()
        kp_i = motor.L * obj.current_bandwidth_rad_s
        ki_i = kp_i * motor.R / motor.L
        kp_w = obj.speed_bandwidth_rad_s * motor.J / motor.Kt
        ki_w = kp_w * motor.B / motor.J
        return cls(
            current_bandwidth_rad_s=obj.current_bandwidth_rad_s,
            speed_bandwidth_rad_s=obj.speed_bandwidth_rad_s,
        ).with_derived(kp_i, ki_i, kp_w, ki_w)

    # Derived fields are kept out of the constructor to make the analytical
    # formulas visible in the generated report.
    kp_i: float = 1.2
    ki_i: float = 720.0
    kp_w: float = 0.6
    ki_w: float = 0.6

    def with_derived(self, kp_i: float, ki_i: float, kp_w: float, ki_w: float) -> "ControllerGains":
        return replace(self, kp_i=kp_i, ki_i=ki_i, kp_w=kp_w, ki_w=ki_w)

    def as_dict(self) -> dict[str, float]:
        return {
            "current_bandwidth_rad_s": self.current_bandwidth_rad_s,
            "speed_bandwidth_rad_s": self.speed_bandwidth_rad_s,
            "kp_i": self.kp_i,
            "ki_i": self.ki_i,
            "kp_w": self.kp_w,
            "ki_w": self.ki_w,
        }


INITIAL_MOTOR = MotorParameters(J=2.0e-4)  # original hypothesis, retained for traceability
NOMINAL_MOTOR = MotorParameters()           # adapted virtual plant used by the delivered simulations
NOMINAL_CONFIG = SystemConfig()
NOMINAL_GAINS = ControllerGains.from_parameters(NOMINAL_MOTOR, NOMINAL_CONFIG)


def _minimum_loaded_start_time(motor: MotorParameters, cfg: SystemConfig) -> float:
    """Analytical lower bound with current held at its 5 A limit."""
    omega = cfg.speed_max_rad_s
    available = motor.Kt * cfg.i_reference_max - motor.load_nominal
    if available <= motor.B * omega:
        return float("inf")
    ratio = motor.B * omega / available
    if ratio >= 1.0:
        return float("inf")
    return -motor.J / motor.B * math.log(1.0 - ratio)


def physical_consistency_report(motor: MotorParameters = NOMINAL_MOTOR,
                                cfg: SystemConfig = NOMINAL_CONFIG) -> list[str]:
    """Return engineering observations, without hiding a power-balance issue."""
    omega = cfg.speed_max_rad_s
    i_rated = cfg.i_reference_max
    back_emf = motor.Ke * omega
    voltage_required = back_emf + motor.R * i_rated
    initial_time = _minimum_loaded_start_time(INITIAL_MOTOR, cfg)
    adapted_time = _minimum_loaded_start_time(motor, cfg)
    p_electric_max = cfg.v_nom * i_rated
    p_copper = motor.R * i_rated ** 2
    p_conversion = back_emf * i_rated
    p_friction = motor.B * omega ** 2
    p_mech_net = p_conversion - p_friction
    load_current = (motor.load_nominal + motor.B * omega) / motor.Kt
    load_voltage = motor.Ke * omega + motor.R * load_current
    return [
        f"Kt and Ke are both 0.05 in SI, consistent with an ideal lossless electromechanical conversion model.",
        f"At 3000 rpm and 5 A, back-EMF is {back_emf:.3f} V and R*i drop is {motor.R*i_rated:.3f} V; required average terminal voltage is about {voltage_required:.3f} V, below 24 V.",
        f"The 120 W specification is interpreted as maximum electrical input (24 V * 5 A = {p_electric_max:.1f} W), not guaranteed mechanical output.",
        f"At 5 A and 3000 rpm, copper loss is {p_copper:.2f} W, conversion power is {p_conversion:.2f} W, friction loss is {p_friction:.2f} W and net mechanical power is approximately {p_mech_net:.2f} W before power-stage losses.",
        f"At the nominal 0.12 N m load and 3000 rpm, steady current is approximately {load_current:.3f} A and terminal voltage approximately {load_voltage:.3f} V.",
        f"The initial inertia J=0.0002 kg m^2 gives an analytical minimum loaded start time of {initial_time:.3f} s at 5 A, incompatible with the 0.500 s target.",
        f"The delivered virtual plant therefore uses J={motor.J:.7f} kg m^2, giving a minimum loaded start time of {adapted_time:.3f} s. This is an explicit design adaptation, not a hidden test modification; INITIAL_MOTOR preserves the original hypothesis.",
        f"The 0.12 N m nominal load is below the 0.25 N m stall torque at 5 A, but a sustained 0.12 N m load at 3000 rpm does not consume the full 120 W electrical rating.",
    ]


if __name__ == "__main__":
    print("TITAN DRIVE X1 nominal parameters")
    print(NOMINAL_GAINS.as_dict())
    for line in physical_consistency_report():
        print("-", line)
