#ifndef TITAN_MOTOR_CONTROL_H
#define TITAN_MOTOR_CONTROL_H

#include <stdint.h>
#include "pi_controller.h"
#include "../Drivers/signal_filter.h"
#include "../Safety/fault_manager.h"

typedef struct {
    PiController current_pi;
    PiController speed_pi;
    SignalFilter current_filter;
    SignalFilter speed_filter;
    FaultManager faults;
    uint32_t tick;
    float reference_rpm;
} MotorController;

typedef struct {
    float voltage;
    float current_ref;
    float speed_ref_rpm;
    float raw_voltage;
    float raw_current_ref;
    float filtered_current;
    float filtered_speed;
    int fault_code;
    int fault_latched;
} MotorControlOutput;

void motor_control_init(MotorController *controller);
void motor_control_reset(MotorController *controller);
void motor_control_step(MotorController *controller,
                        float current_measurement_a, float speed_measurement_rad_s,
                        float target_rpm, float vbus_v, float temperature_c,
                        uint32_t flags, MotorControlOutput *output);

#endif /* TITAN_MOTOR_CONTROL_H */
