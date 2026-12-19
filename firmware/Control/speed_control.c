#include "speed_control.h"
#include "../Config/configuration.h"

#define TITAN_PI_LOCAL 3.14159265358979323846f

void speed_control_init(PiController *controller)
{
    pi_init(controller, TITAN_KP_W, TITAN_KI_W);
}

float speed_control_step(PiController *controller, float reference_rpm,
                         float measured_rad_s)
{
    const float reference_rad_s = reference_rpm * (2.0f * TITAN_PI_LOCAL / 60.0f);
    return pi_step(controller, reference_rad_s - measured_rad_s,
                   TITAN_SPEED_DT_S, 0.0f, TITAN_CURRENT_LIMIT_A);
}
