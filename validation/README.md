# TITAN DRIVE X1 — Test Plan

## Scope
Automated software tests, compiled-C unit tests, SIL comparison, isolated virtual CAN and simulated-data AI evaluation.

## Environment
Recorded run: Python 3.13, NumPy/SciPy/pandas/scikit-learn, GCC 14, python-can/cantools, on an isolated virtual CAN bus.

## Entry and exit criteria
Entry: source files and requirements baseline present. Exit: every test in the suite has a recorded PASS/FAIL result.

## Test levels
1. Unit tests for PI, filters, fault manager and portable C modules.
2. Scenario tests SIM01–SIM25 with saved CSV trajectories.
3. SIL comparison of Python and compiled C controllers.
4. Virtual CAN DBC round-trip and host-compiled C ↔ cantools interoperability.
5. Robustness, Monte-Carlo, group-safe AI evaluation and standalone dashboard browser QC.

## Hardware exclusions
