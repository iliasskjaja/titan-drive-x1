#ifndef TITAN_SPEED_CONTROL_H
#define TITAN_SPEED_CONTROL_H
#include "pi_controller.h"
void speed_control_init(PiController *controller);
float speed_control_step(PiController *controller, float reference_rpm,
                         float measured_rad_s);
#endif
