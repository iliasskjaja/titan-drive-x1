#ifndef TITAN_PWM_DRIVER_H
#define TITAN_PWM_DRIVER_H
#include <stdint.h>
typedef struct { uint32_t period_ticks; uint32_t deadtime_ticks; } PwmDriver;
void pwm_driver_init(PwmDriver *driver, uint32_t period_ticks, uint32_t deadtime_ticks);
uint32_t pwm_driver_duty_to_compare(const PwmDriver *driver, float duty);
void pwm_driver_set_deadtime(PwmDriver *driver, uint32_t deadtime_ticks);
#endif
