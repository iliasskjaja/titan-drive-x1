#include "adc_driver.h"
#include "../Config/configuration.h"
#include <math.h>

uint16_t adc_driver_voltage_to_code(float voltage_v)
{
    const float max_code = (float)((1u << TITAN_ADC_BITS) - 1u);
    float limited = fmaxf(0.0f, fminf(TITAN_ADC_VREF_V, voltage_v));
    return (uint16_t)lrintf(limited / TITAN_ADC_VREF_V * max_code);
}

float adc_driver_code_to_voltage(uint16_t code)
{
    const float max_code = (float)((1u << TITAN_ADC_BITS) - 1u);
    return (float)code * TITAN_ADC_VREF_V / max_code;
}

float adc_driver_current_from_code(uint16_t code)
{
    const float voltage = adc_driver_code_to_voltage(code);
    return (voltage - TITAN_ADC_VREF_V / 2.0f) /
           (TITAN_CURRENT_SENSE_GAIN * TITAN_SHUNT_OHM);
}
