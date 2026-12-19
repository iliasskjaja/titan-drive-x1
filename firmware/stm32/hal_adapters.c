#include "hal_adapters.h"

/* Deliberately stubbed target integration API. These are NOT validated STM32
 * implementations: no HAL header is available and no pin mapping is approved.
 * Replace with datasheet-reviewed implementations before target integration. */

void stm32_init(void) { }
void stm32_read_measurements(TitanMeasurements_t *measurements)
{
    if (measurements != 0) {
        measurements->current_a = 0.0f;
        measurements->speed_rad_s = 0.0f;
        measurements->vbus_v = 24.0f;
        measurements->temperature_c = 25.0f;
        measurements->raw_fault_flags = 0u;
    }
}
void stm32_write_actuator_command(const TitanActuatorCommand_t *command)
{
    (void)command;
}
void stm32_assert_independent_stop(void) { }
void stm32_can_send(const uint8_t *data, uint32_t length)
{
    (void)data; (void)length;
}
void stm32_uart_send(const uint8_t *data, uint32_t length)
{
    (void)data; (void)length;
}
