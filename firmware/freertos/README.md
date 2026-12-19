# FreeRTOS target architecture — NOT EXECUTED

The C files describe a static-allocation target architecture: 20 kHz current-control ISR, divided 1 kHz speed supervision, CAN, diagnostic, thermal, telemetry and logging tasks, queues, notifications and a CAN mutex.

FreeRTOS and STM32 HAL headers/toolchains are not installed here. The sources were **not compiled or executed**. `task_scheduling.xlsx` contains theoretical WCET/CPU/memory estimates only; inspect the target map file and measure actual execution before relying on them.

`rtos_architecture.svg/.png` is a programmatic conceptual diagram. Integrate with the candidate pinout in `11_STM32`, then verify ISR latency, deadline misses, stack usage, CAN timeout behavior and independent hardware stop on target.
