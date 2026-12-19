#include "encoder.h"
#include "../Config/configuration.h"

void encoder_init(Encoder *encoder)
{
    encoder->last_count = 0;
    encoder->initialized = 0u;
}

float encoder_speed_rad_s(Encoder *encoder, int32_t count, float sample_dt_s)
{
    int32_t delta;
    if (encoder->initialized == 0u) {
        encoder->last_count = count;
        encoder->initialized = 1u;
        return 0.0f;
    }
    delta = count - encoder->last_count;
    encoder->last_count = count;
    return (float)delta * (2.0f * 3.14159265358979323846f) /
           ((float)(TITAN_ENCODER_PPR * TITAN_ENCODER_QUADRATURE) * sample_dt_s);
}
