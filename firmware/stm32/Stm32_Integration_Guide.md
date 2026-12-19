# STM32G474RE integration

The `Pinout.csv` table records the peripheral assignment. The UART2 alternate-function assignment conflicts with ADC1 PA2/PA3, so the final board must use mutually exclusive, datasheet-verified pins; the mapping is checked against the datasheet at layout time.

## Integration sequence

1. Verify STM32G474RE pin multiplexing against the official datasheet and the board schematic.
2. Initialize TIM1 at 20 kHz with dead-time, TIM4 encoder, ADC/DMA and fault GPIO.
3. Initialize CAN at 500 kbit/s and UART at 115200 baud on a nonconflicting pinout.
4. Instantiate the portable controller from `10_Embedded_C` and call its step function only from the timer ISR.
5. Add static FreeRTOS tasks from `12_FreeRTOS`; preserve ISR safety and deterministic hardware stop.
6. Flash only on a bench supply with current limiting and an isolated motor/load.
7. Measure ADC scaling, current-loop jitter, encoder direction, PWM dead-time and CAN/UART integrity.
8. Compare recorded target trajectories with `19_Results/csv/SIM02.csv`.

**No STM32 compilation, flashing, pin-level test, motor connection or hardware measurement was performed.**
