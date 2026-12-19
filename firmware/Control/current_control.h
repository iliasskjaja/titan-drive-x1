#ifndef TITAN_CURRENT_CONTROL_H
#define TITAN_CURRENT_CONTROL_H
#include "pi_controller.h"
void current_control_init(PiController *controller);
float current_control_step(PiController *controller, float reference_a,
                           float measured_a, float back_emf_v, float vbus_v);
#endif
