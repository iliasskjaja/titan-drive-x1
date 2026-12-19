# TITAN DRIVE X1 — Mathematical model

## Continuous average model

For armature current `i` in A and rotor speed `ω` in rad/s:

\[
\frac{di}{dt}=\frac{u-Ri-K_e\omega}{L},\qquad
J\frac{d\omega}{dt}=K_t i-B\omega-T_{load}\operatorname{sgn}(\omega).
\]

The implementation uses SI units and a fixed-step RK4 integrator. At standstill, a static-load rule prevents Coulomb chatter until electromagnetic torque exceeds the applied load. A latched fault commands zero terminal voltage and uses a simplified ideal freewheeling path; it does not model a mechanical brake.

## Nominal parameters

| Parameter | Adapted virtual value | Initial hypothesis / note |
|---|---:|---|
| R | 0.6 Ω | unchanged |
| L | 1 mH | unchanged |
| Kt | 0.05 N·m/A | SI-consistent with Ke |
| Ke | 0.05 V·s/rad | SI-consistent with Kt |
| J | 0.0001 kg·m² | initial 0.0002 kg·m² retained in `INITIAL_MOTOR` |
| B | 0.0001 N·m·s/rad | unchanged |
| nominal load | 0.12 N·m | resisting torque |

The original and adapted inertia baselines are executed separately in `simulation/original_inertia_analysis.py`; results are in `simulation/results/original_inertia/`.

## Discrete control

- Current loop: 20 kHz, PI with saturation and conditional-integration anti-windup.
- Speed loop: 1 kHz, obtained by dividing the 20 kHz controller updates by 20.
- Adapted analytical gains: `KpI=1.2`, `KiI=720`, `KpV=0.6`, `KiV=0.6`.
- Reference ramp and current limit are explicit; deterministic fault manager has priority over AI.

## Model scope

The model is an average-value model of the electrical and mechanical dynamics; the switching behaviour of the power stage is dimensioned separately in `hardware/`. RK4 convergence, sensitivity and Monte-Carlo studies are recorded in `simulation/results/`. The RC thermal estimator of the digital twin adds the thermal state used by the protection layer.
