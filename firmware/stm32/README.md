# STM32 target integration

This folder contains the pinout table, the integration procedure and the HAL adapter interface that connects the portable controller to the STM32G474RE peripherals.

The portable motor controller in `10_Embedded_C` is the validated implementation on the host and through `libtitan_control.so` in SIM02 SIL. No STM32 cross-compile, FreeRTOS execution, CAN transceiver test, motor connection or hardware test has occurred.

Resolve PA2/PA3 ADC versus UART conflicts, verify every alternate function against the official datasheet, implement real HAL adapters, then validate on an isolated current-limited bench.
