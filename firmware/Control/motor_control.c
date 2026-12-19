#include "motor_control.h"
#include "../Config/configuration.h"
#include <math.h>

static float clampf(float value, float low, float high)
{
    return fmaxf(low, fminf(high, value));
}

void motor_control_init(MotorController *controller)
{
    pi_init(&controller->current_pi, TITAN_KP_I, TITAN_KI_I);
    pi_init(&controller->speed_pi, TITAN_KP_W, TITAN_KI_W);
    signal_filter_init(&controller->current_filter, TITAN_CURRENT_CUTOFF_HZ, TITAN_CURRENT_DT_S);
    signal_filter_init(&controller->speed_filter, TITAN_SPEED_CUTOFF_HZ, TITAN_CURRENT_DT_S);
    fault_manager_init(&controller->faults);
    controller->tick = 0u;
    controller->reference_rpm = 0.0f;
}

void motor_control_reset(MotorController *controller)
{
    motor_control_init(controller);
}

void motor_control_step(MotorController *controller,
                        float current_measurement_a, float speed_measurement_rad_s,
                        float target_rpm, float vbus_v, float temperature_c,
                        uint32_t flags, MotorControlOutput *output)
{
    float filtered_i;
    float filtered_w;
    float current_ref = 0.0f;
    float voltage = 0.0f;
    float raw_voltage = 0.0f;
    float raw_current_ref = 0.0f;
    int speed_tick;

    controller->tick++;
    filtered_i = signal_filter_update(&controller->current_filter, current_measurement_a);
    filtered_w = signal_filter_update(&controller->speed_filter, speed_measurement_rad_s);
    (void)fault_manager_update(&controller->faults, current_measurement_a, vbus_v,
                               temperature_c, TITAN_CURRENT_DT_S, flags,
                               TITAN_OVERCURRENT_A, TITAN_VBUS_MIN_V, TITAN_VBUS_MAX_V,
                               TITAN_TEMP_FAULT_C, TITAN_CAN_TIMEOUT_S, TITAN_STALL_TIMEOUT_S);
    speed_tick = (((controller->tick - 1u) % TITAN_SPEED_TICKS_PER_CURRENT_LOOP) == 0u);
    if (speed_tick) {
        const float max_delta = TITAN_REFERENCE_RAMP_RPM_S * TITAN_SPEED_DT_S;
        const float delta = target_rpm - controller->reference_rpm;
        controller->reference_rpm += clampf(delta, -max_delta, max_delta);
    }

    if (!controller->faults.latch) {
        if (speed_tick) {
            const float reference_rad_s = controller->reference_rpm * (2.0f * TITAN_PI / 60.0f);
            const float speed_error = reference_rad_s - filtered_w;
            raw_current_ref = pi_step(&controller->speed_pi, speed_error,
                                      TITAN_SPEED_DT_S, 0.0f, TITAN_CURRENT_LIMIT_A);
            current_ref = raw_current_ref;
        } else {
            current_ref = controller->speed_pi.last_output;
        }
        voltage = pi_step(&controller->current_pi, current_ref - filtered_i,
                          TITAN_CURRENT_DT_S, TITAN_KE_V_S_PER_RAD * filtered_w,
                          fmaxf(0.0f, vbus_v));
        raw_voltage = controller->current_pi.last_raw;
    } else {
        pi_reset(&controller->speed_pi);
        pi_reset(&controller->current_pi);
    }

    output->voltage = voltage;
    output->current_ref = current_ref;
    output->speed_ref_rpm = controller->reference_rpm;
    output->raw_voltage = raw_voltage;
    output->raw_current_ref = raw_current_ref;
    output->filtered_current = filtered_i;
    output->filtered_speed = filtered_w;
    output->fault_code = controller->faults.code;
    output->fault_latched = controller->faults.latch;
}
