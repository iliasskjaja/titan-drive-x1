#include "telemetry.h"
#include <string.h>

/* Compact binary telemetry frame: sequence, then four IEEE-754 floats.
 * The host decoder must use the same little-endian layout. */
void telemetry_encode_uart(const TelemetryFrame *frame, uint8_t *buffer, uint32_t capacity, uint32_t *length)
{
    const uint32_t needed = 4u + 4u * 4u;
    if (buffer == 0 || length == 0 || capacity < needed) {
        *length = 0u;
        return;
    }
    memcpy(buffer, &frame->sequence, 4u);
    memcpy(buffer + 4u, &frame->speed_rpm, 4u);
    memcpy(buffer + 8u, &frame->current_a, 4u);
    memcpy(buffer + 12u, &frame->voltage_v, 4u);
    memcpy(buffer + 16u, &frame->temperature_c, 4u);
    *length = needed;
}
