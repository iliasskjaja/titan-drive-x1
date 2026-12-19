#include "signal_filter.h"
#include "../Config/configuration.h"

void signal_filter_init(SignalFilter *filter, float cutoff_hz, float dt_s)
{
    const float tau = 1.0f / (2.0f * TITAN_PI * cutoff_hz);
    filter->alpha = dt_s / (tau + dt_s);
    filter->value = 0.0f;
}

float signal_filter_update(SignalFilter *filter, float sample)
{
    filter->value += filter->alpha * (sample - filter->value);
    return filter->value;
}

void signal_filter_reset(SignalFilter *filter)
{
    filter->value = 0.0f;
}
