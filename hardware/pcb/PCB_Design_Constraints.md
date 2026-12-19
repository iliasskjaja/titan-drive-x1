# PCB Design Constraints

## Four-layer architecture
- L1: signals and local power; L2: solid ground reference; L3: 24 V/12 V power distribution and selected signals; L4: low-speed signals/ground.
- Use 2 oz copper for high-current layers after a thermal and current-capacity review. Do not treat the candidate stackup as fabrication-ready.

## High di/dt loop
- Minimize Q1/Q3 and Q2/Q4 switching loops. Place DC-link capacitors and MOSFETs close; route the shunt/Kelvin return separately from gate-drive switching currents.
- Avoid shared high-current return segments in the analog measurement area.

## Track and clearance starting points (to be verified by DRC)
- Logic signals: 0.2 mm track, 0.15 mm clearance as a starting rule, not a manufactured guarantee.
- 24 V power tracks: calculate width from copper weight, allowed temperature rise and ambient; a starting point is 1.0–2.0 mm for 5 A, subject to DRC/thermal review.
- Maintain creepage/clearance appropriate to the actual voltage, pollution degree and material; automotive use requires a separate review.

## Analog and Kelvin measurements
- Route shunt Kelvin pins directly to INA240A1 VSENSE pins; avoid power-current flow through measurement nodes.
- Place 100 nF close to each IC supply pin and bulk capacitance at the supply entry.
- Keep ADC/divider/INA traces short and away from gate-drive and motor phases. Provide a single controlled analog return.

## Thermal and EMC
- Provide thermal copper and a defined heatsink/airflow assumption for TO-220 devices; do not rely on an unvalidated junction-temperature calculation.
- Provide a controlled gate-driver return, short encoder traces, CAN termination at the physical bus ends and a separate protective ground strategy if required.
- Regenerative energy, TVS clamping and fault-current paths require a dedicated review.

## Verification
Run KiCad ERC and DRC after schematic capture and routing. Generate Gerbers, drill files, assembly drawing and 3D views only from the reviewed routed design. No such outputs are claimed here.
