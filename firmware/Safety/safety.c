#include "safety.h"

/* Target integrator must map hardware_stop_asserted to an independent
 * hardware enable/remove-power circuit, not only to a software PWM write. */
void safety_independent_stop(SafetyIO *io)
{
    io->hardware_stop_asserted = 1u;
}

void safety_reset(SafetyIO *io)
{
    io->hardware_stop_asserted = 0u;
}
