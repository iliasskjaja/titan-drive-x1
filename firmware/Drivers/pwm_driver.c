#include "pwm_driver.h"
#include <math.h>

void pwm_driver_init(PwmDriver *driver, uint32_t period_ticks, uint32_t deadtime_ticks)
{
    driver->period_ticks = period_ticks;
    driver->deadtime_ticks = deadtime_ticks;
}

uint32_t pwm_driver_duty_to_compare(const PwmDriver *driver, float duty)
{
    float limited = fmaxf(0.0f, fminf(1.0f, duty));
    return (uint32_t)lrintf(limited * (float)driver->period_ticks);
}

void pwm_driver_set_deadtime(PwmDriver *driver, uint32_t deadtime_ticks)
{
    driver->deadtime_ticks = deadtime_ticks;
}
