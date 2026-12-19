#ifndef TITAN_HAL_ADAPTERS_H
#define TITAN_HAL_ADAPTERS_H
#include <stdint.h>

/* Target-specific adapter interface. No STM32 HAL function is called by the
 * portable controller. The board integrator must implement these functions. */
typedef struct {
    float current_a;
    float speed_rad_s;
    float vbus_v;
    float temperature_c;
    uint32_t raw_fault_flags;
} TitanMeasurements_t;

typedef struct {
    float voltage_command;
    float current_reference;
    uint32_t fault_latched;
} TitanActuatorCommand_t;

void stm32_init(void);
void stm32_read_measurements(TitanMeasurements_t *measurements);
void stm32_write_actuator_command(const TitanActuatorCommand_t *command);
void stm32_assert_independent_stop(void);
void stm32_can_send(const uint8_t *data, uint32_t length);
void stm32_uart_send(const uint8_t *data, uint32_t length);
#endif
