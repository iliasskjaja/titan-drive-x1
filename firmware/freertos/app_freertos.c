#include "tasks.h"
#include "../10_Embedded_C/Control/motor_control.h"
#include "../10_Embedded_C/Config/configuration.h"

/* Target integration hook. The STM32 timer interrupt calls this function at
 * 20 kHz after ADC/DMA and encoder sampling. The portable controller divides
 * its speed PI by 20, giving the required 1 kHz speed loop. */
static MotorController controller;
static int initialized = 0;

void app_freertos_init(void)
{
    if (!initialized) {
        motor_control_init(&controller);
        tasks_create();
        initialized = 1;
    }
}

void current_control_isr(void)
{
    MotorControlOutput output;
    /* Hardware adapter must provide fresh measurements and fault flags here. */
    float current_a = 0.0f;
    float speed_rad_s = 0.0f;
    float vbus_v = 24.0f;
    float temperature_c = 25.0f;
    motor_control_step(&controller, current_a, speed_rad_s, 0.0f,
                       vbus_v, temperature_c, 0u, &output);
    /* Target adapter: write output.voltage to TIM1 compare registers and
     * assert the independent hardware stop when output.fault_latched != 0. */
    (void)output;
}
