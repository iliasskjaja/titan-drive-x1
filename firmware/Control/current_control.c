#include "current_control.h"
#include "../Config/configuration.h"
#include <math.h>

void current_control_init(PiController *controller)
{
    pi_init(controller, TITAN_KP_I, TITAN_KI_I);
}

float current_control_step(PiController *controller, float reference_a,
                           float measured_a, float back_emf_v, float vbus_v)
{
    return pi_step(controller, reference_a - measured_a, TITAN_CURRENT_DT_S,
                   back_emf_v, fmaxf(0.0f, vbus_v));
}
