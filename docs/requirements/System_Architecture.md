# TITAN DRIVE X1 — System Architecture

## Functional architecture
24 V DC input → protections and DC-link → four-MOSFET H-bridge → virtual DC motor.
STM32G474RE target → gate drivers/PWM, ADC current/voltage/temperature, incremental encoder, CAN and UART.

## Control architecture
20 kHz current loop with PI, back-EMF feedforward, saturation and anti-windup; 1 kHz speed loop with PI and reference ramp. Deterministic fault manager has priority over AI.

## Verification basis
The Python RK4 plant is the reference model. The host-compiled Embedded C controller is executed in SIL against that same plant, and the CAN layer is verified on an isolated virtual bus.
