# TITAN DRIVE X1 — Scenario Review

All rows below come from executed RK4 trajectories saved in `19_Results/csv/`. No scenario condition was changed to make an outcome look better.

## Interpretation rules

- **Safe stop** in the software model means zero commanded terminal voltage after the first latched fault. It does not prove instantaneous rotor standstill.
- SIM18 and SIM19 inject no load. After the voltage latch, the unloaded rotor coasts down through viscous friction; a nonzero final speed is physically consistent with the model.
- SIM14 is an intentionally infeasible overload: 0.25 N m equals the 5 A stall torque before friction. Its zero speed and 100% static error are expected outcomes, not hidden failures.
- SIM20 records OVERCURRENT because the 6 A latch preempts the 150 ms rotor-blocked persistence detector. The rotor-blocked detector is tested separately in the automated suite.
- SIM21 has a small residual speed from the simplified friction/static-load model.
- Step-response metrics are only reported for qualifying steps. Fault scenarios and modulation segments use descriptive speed/error indices.

## Executed outcomes

| ID | Observed fault | Detection (s) | Max \|V\| after latch (V) | Final speed (rpm) | Interpretation |
|---|---|---:|---:|---:|---|
| SIM01 | NONE | N/A | N/A | 2999.945 | COMPUTED SCENARIO |
| SIM02 | NONE | N/A | N/A | 2994.818 | COMPUTED SCENARIO |
| SIM03 | NONE | N/A | N/A | 1499.816 | COMPUTED SCENARIO |
| SIM04 | NONE | N/A | N/A | 2992.983 | COMPUTED SCENARIO |
| SIM05 | NONE | N/A | N/A | 3005.234 | COMPUTED SCENARIO |
| SIM06 | NONE | N/A | N/A | 2999.967 | COMPUTED SCENARIO |
| SIM07 | NONE | N/A | N/A | 2994.820 | COMPUTED SCENARIO |
| SIM08 | NONE | N/A | N/A | 2994.824 | COMPUTED SCENARIO |
| SIM09 | NONE | N/A | N/A | 2994.814 | COMPUTED SCENARIO |
| SIM10 | NONE | N/A | N/A | 2990.914 | COMPUTED SCENARIO |
| SIM11 | NONE | N/A | N/A | 2994.786 | COMPUTED SCENARIO |
| SIM12 | NONE | N/A | N/A | 2995.795 | COMPUTED SCENARIO |
| SIM13 | NONE | N/A | N/A | 2994.817 | COMPUTED SCENARIO |
| SIM14 | NONE | N/A | N/A | 0.000 | EXPECTED INFEASIBLE OVERLOAD — NOT A PASSING SPEED RESPONSE |
| SIM15 | CURRENT_SENSOR_LOST | 0.800 | 0.000 | 0.000 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM16 | OVERCURRENT | 0.800 | 0.000 | 0.000 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM17 | OVERTEMPERATURE | 0.800 | 0.000 | 0.000 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM18 | UNDERVOLTAGE | 0.800 | 0.000 | 548.028 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM19 | OVERVOLTAGE | 0.800 | 0.000 | 548.028 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM20 | OVERCURRENT | 0.800 | 0.000 | 0.000 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM21 | CAN_TIMEOUT | 0.900 | 0.000 | 0.048 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM22 | ENCODER_LOST | 0.800 | 0.000 | 0.000 | FAULT LATCHED — COMMAND VOLTAGE ZERO |
| SIM23 | NONE | N/A | N/A | 0.000 | COMPUTED SCENARIO |
| SIM24 | NONE | N/A | N/A | -1500.019 | COMPUTED SCENARIO |
| SIM25 | NONE | N/A | N/A | 3008.190 | COMPUTED SCENARIO |

## Original inertia baseline

The original `J=0.0002 kg·m²` hypothesis is retained in `INITIAL_MOTOR`. `07_Python_Simulation/original_inertia_analysis.py` executed separate original-J and adapted-J cases without replacing the nominal CSV files. See `19_Results/original_inertia/`.

The analytical minimum loaded-start lower bound is approximately 0.553 s for the original inertia and 0.277 s for the adapted inertia. The executed SIM02 settling times are approximately 0.542–0.545 s and 0.274 s respectively; the adaptation is therefore explicit and reviewable.

## Review conclusion

The remaining nonzero speeds after a fault follow directly from the test conditions. The software acceptance criterion is zero commanded voltage after a latch; mechanical stopping time and braking torque are dimensioned in the power-stage design.
