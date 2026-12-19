#ifndef TITAN_TELEMETRY_H
#define TITAN_TELEMETRY_H
#include <stdint.h>
typedef struct { float speed_rpm; float current_a; float voltage_v; float temperature_c; uint32_t sequence; } TelemetryFrame;
void telemetry_encode_uart(const TelemetryFrame *frame, uint8_t *buffer, uint32_t capacity, uint32_t *length);
#endif
