#ifndef TITAN_ENCODER_H
#define TITAN_ENCODER_H
#include <stdint.h>
typedef struct { int32_t last_count; uint32_t initialized; } Encoder;
void encoder_init(Encoder *encoder);
float encoder_speed_rad_s(Encoder *encoder, int32_t count, float sample_dt_s);
#endif
