# TITAN DRIVE X1 — Software Architecture

- `simulation/titan_sim`: parameters, plant, controllers, scenarios, metrics, analysis and SIL wrapper.
- `firmware`: portable C controller, drivers, safety, diagnostics, communication and unit tests.
- `can`: DBC, matrix, virtual-bus encoder/decoder/logger.
- `simulation/twin`: Kalman observer and RC thermal estimator.
- `15_Artificial_Intelligence`: group-separated simulated dataset and classifiers.
- `dashboard`: standalone offline HTML/CSS/JavaScript supervision.
- `validation`: executable pytest suite and generated traceability artifacts.

No dynamic allocation is used in the portable control path. Hardware adapters must be separated from the portable controller.
