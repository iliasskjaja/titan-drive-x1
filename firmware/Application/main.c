#include <stdio.h>
#include "../Control/motor_control.h"
#include "../Config/configuration.h"

/* Portable host smoke test.  On STM32, replace this file with the HAL adapter
 * in 11_STM32 and call motor_control_step from the 20 kHz timer interrupt. */
int main(void)
{
    MotorController controller;
    MotorControlOutput output;
    motor_control_init(&controller);
    motor_control_step(&controller, 0.0f, 0.0f, 0.0f, 24.0f, 25.0f, 0u, &output);
    if (output.fault_latched != 0 || output.voltage != 0.0f) {
        return 1;
    }
    (void)puts("TITAN portable controller smoke test: PASS");
    return 0;
}
