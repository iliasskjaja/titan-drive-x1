#include "pi_controller.h"
#include <math.h>

static float clampf(float value, float low, float high)
{
    return fmaxf(low, fminf(high, value));
}

void pi_init(PiController *pi, float kp, float ki)
{
    pi->kp = kp;
    pi->ki = ki;
    pi_reset(pi);
}

void pi_reset(PiController *pi)
{
    pi->integral = 0.0f;
    pi->last_raw = 0.0f;
    pi->last_output = 0.0f;
}

float pi_step(PiController *pi, float error, float dt_s,
              float feedforward, float output_limit)
{
    const float limit = fabsf(output_limit);
    const float proportional = pi->kp * error;
    const float candidate_integral = pi->integral + pi->ki * error * dt_s;
    float raw = proportional + candidate_integral + feedforward;
    const int push_further = ((raw > limit && error > 0.0f) ||
                              (raw < -limit && error < 0.0f));
    if (!push_further) {
        pi->integral = candidate_integral;
    }
    pi->integral = clampf(pi->integral, -limit, limit);
    raw = proportional + pi->integral + feedforward;
    pi->last_raw = raw;
    pi->last_output = clampf(raw, -limit, limit);
    return pi->last_output;
}
