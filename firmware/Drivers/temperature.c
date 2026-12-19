#include "temperature.h"
#include "../Config/configuration.h"

int temperature_is_fault(float temperature_c)
{
    return temperature_c >= TITAN_TEMP_FAULT_C;
}
