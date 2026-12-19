# Supervision dashboard

`index.html` is a standalone supervision interface: no server, no external script, no network call.
It embeds the 25 trajectories and the CAN, twin and diagnostic results, and it runs from a local file
or from GitHub Pages.

**Live:** https://iliasskjaja.github.io/titan-drive-x1/dashboard/

What it shows:

- **Overview** — bus voltage, speed, current and load torque for the selected scenario.
- **Electrical monitoring** — terminal voltage, power, energy and the ADC resolution of the sensing chain.
- **Digital twin** — reference, perturbed model, noisy measurements and Kalman estimates side by side.
- **Fault diagnosis** — deterministic latch per scenario, detection time and commanded voltage after the latch.
- **Predictive maintenance** — current and thermal trends with the anomaly score.
- **CAN** — the eight DBC messages with their round-trip payloads.
- **Scenarios** — the full SIM01–SIM25 table, with CSV export and import.
