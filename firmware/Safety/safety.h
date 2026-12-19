#ifndef TITAN_SAFETY_H
#define TITAN_SAFETY_H
#include <stdint.h>
typedef struct { uint32_t hardware_stop_asserted; } SafetyIO;
void safety_independent_stop(SafetyIO *io);
void safety_reset(SafetyIO *io);
#endif
