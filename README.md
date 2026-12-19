# TITAN DRIVE X1

**24 V / 120 W DC motor drive — cascade control, CAN telemetry, digital twin and fault diagnosis**

[![CI](https://github.com/iliasskjaja/titan-drive-x1/actions/workflows/ci.yml/badge.svg)](https://github.com/iliasskjaja/titan-drive-x1/actions/workflows/ci.yml)

**[Live supervision dashboard →](https://iliasskjaja.github.io/titan-drive-x1/dashboard/)** · **[Technical report (FR, PDF) →](docs/TITAN_DRIVE_X1_Report.pdf)**

---

## Overview

TITAN DRIVE X1 is the complete control chain of a 24 V, 120 W-class DC motor drive: an average-value
motor model integrated with RK4, a cascaded current/speed controller in portable C, a CAN protocol
described by a DBC file, a Kalman-based digital twin, a deterministic fault manager, a data-driven
diagnostic layer, and a standalone supervision dashboard.

Everything in this repository runs from the command line: 25 reference scenarios (`SIM01`–`SIM25`),
38 C unit checks, 60 automated validation tests and a software-in-the-loop comparison between the
compiled C controller and its Python reference.

| Spec | Value |
|---|---|
| DC bus | 24 V nominal, 16 V undervoltage / 28 V overvoltage thresholds |
| Electrical power | 120 W maximum input |
| Current | 5 A reference, 6 A overcurrent latch |
| Speed | 3000 rpm reference |
| Loops | current 20 kHz, speed 1 kHz |
| MCU target | STM32G474RE |
| Bus | CAN 500 kbit/s, UART 115200 baud |

## Results

| Quantity | Result |
|---|---|
| SIM01 step response | rise 0.120 s, settling 0.148 s, overshoot 0.78 %, static error 0.002 % |
| SIM02 loaded start | settling 0.274 s, overshoot 0 %, static error 0.196 % |
| SIL vs Python reference | max speed error 0.0048 rpm, RMS 0.0022 rpm, max current error 0.00024 A |
| C unit checks | 38 PASS (GCC, warnings as errors) |
| Automated validation | 60 PASS / 0 FAIL |
| CAN DBC round trips | 8 / 8 messages on an isolated virtual bus |
| C ↔ DBC interoperability | 10 checks PASS, including signed values and rejection of current limit > 5 A |
| Digital twin (Kalman) | speed RMS 1.317 rpm, current RMS 0.0157 A over 5 001 samples |
| Diagnostic classifier | SVM accuracy 0.774, weighted F1 0.704, complete trajectories held out |
| Monte-Carlo | 100 realizations, mean static error 0.716 %, maximum 1.255 % |

At 3000 rpm and 5 A the back-EMF is 15.708 V and the resistive drop 3.000 V, so the required mean
terminal voltage is 18.708 V — inside the 24 V bus. The 120 W rating is the maximum electrical input,
not a guaranteed mechanical output.

## Architecture

```
24 V DC ──► fuse, TVS, DC-link ──► H-bridge (4 × MOSFET) ──► DC motor
                    │                     ▲
                    │            gate drivers / PWM 20 kHz
                    ▼                     │
        current + voltage sensing ──► STM32G474RE ──► CAN 500 kbit/s, UART 115200 baud
                                          │
                              speed loop 1 kHz, fault manager, diagnostics
```

The power stage, sensing chains and protection architecture are in
[`hardware/schematics`](hardware/schematics); the component list with budgetary pricing is in
[`hardware/bom`](hardware/bom); the placement and stackup concept for the board is in
[`hardware/pcb`](hardware/pcb).

## Control

The controller is a cascade: a 20 kHz current loop with PI, back-EMF feedforward, saturation and
conditional-integration anti-windup, and a 1 kHz speed loop with reference ramp. Adapted gains for the
delivered plant are `KpI = 1.2`, `KiI = 720`, `KpV = 0.6`, `KiV = 0.6`.

The fault manager latches on overcurrent, over/undervoltage, overtemperature, sensor loss, CAN timeout
and encoder loss, and it commands zero terminal voltage on a latch. It has priority over the
data-driven diagnostic layer.

## Digital twin and diagnostics

The twin runs the reference model, a perturbed model (`R +10 %`, `J −10 %`) and noisy measurements
against a two-state Kalman observer, plus an RC thermal estimate. The diagnostic layer trains on
features extracted from the simulated trajectories with complete source trajectories held out of the
training set, so no window from a test trajectory leaks into training.

## Repository layout

```
docs/            technical report (PDF + LaTeX source), requirements, FMEA, presentation
simulation/      RK4 plant, controllers, 25 scenarios, results, figures, digital twin, AI diagnostics
firmware/        portable C controller, drivers, safety, tests, STM32 pinout, FreeRTOS tasks
can/             DBC, CAN matrix, virtual-bus simulator, C ↔ cantools interoperability checks
dashboard/       standalone HTML supervision dashboard (the live demo)
validation/      automated test suite, test plan, results and SIL artifacts
hardware/        schematics, BOM, PCB placement and stackup concept
```

## Reproduce

```bash
# C controller: build, unit tests, shared library
make -C firmware clean test

# 25 reference scenarios (writes simulation/results/)
PYTHONPATH=simulation python3 -m titan_sim.run_simulations

# software-in-the-loop comparison against the compiled C controller
PYTHONPATH=simulation python3 -m titan_sim.sil_validation

# CAN codec on an isolated virtual bus
PYTHONPATH=simulation python3 can/can_simulator.py
PYTHONPATH=simulation python3 can/can_c_interop.py

# automated validation suite
PYTHONPATH=simulation pytest -q validation/test_validation.py
```

Open `dashboard/index.html` in a browser, or use the
[live version](https://iliasskjaja.github.io/titan-drive-x1/dashboard/): pick a scenario, step through
the trajectory, and compare two scenarios side by side.

Dependencies: Python 3.10+, `numpy`, `pandas`, `matplotlib`, `scipy`, `scikit-learn`, `joblib`,
`pytest`, `cantools`, `python-can`, `openpyxl`; GCC for the C controller.

## Documentation

- [Technical report (FR, PDF)](docs/TITAN_DRIVE_X1_Report.pdf) — model, dimensioning, results, validation.
  Source: [docs/report/TITAN_DRIVE_X1_Report.tex](docs/report/TITAN_DRIVE_X1_Report.tex), figures generated by
  `docs/report/make_figures.py`, built with two `pdflatex` passes.
- [Requirements and architecture](docs/requirements) — system and software specifications, mathematical model.
- [FMEA / AMDEC](docs/fmea) — 18 failure modes with severity, occurrence, detection and actions.
- [Presentation](docs/presentation) — 13-slide project overview.

## License

MIT — see [LICENSE](LICENSE).
