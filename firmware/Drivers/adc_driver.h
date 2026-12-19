#ifndef TITAN_ADC_DRIVER_H
#define TITAN_ADC_DRIVER_H
#include <stdint.h>
uint16_t adc_driver_voltage_to_code(float voltage_v);
float adc_driver_code_to_voltage(uint16_t code);
float adc_driver_current_from_code(uint16_t code);
#endif
