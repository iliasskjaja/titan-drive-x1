#include "can_protocol.h"
#include <string.h>

uint64_t can_pack_bits(const uint8_t *data, unsigned start_bit, unsigned length)
{
    uint64_t value = 0u;
    unsigned i;
    if (data == 0) {
        return 0u;
    }
    for (i = 0u; i < length && i < 64u; ++i) {
        const unsigned bit = start_bit + i;
        if (bit < 64u && ((data[bit / 8u] >> (bit % 8u)) & 1u) != 0u) {
            value |= (1ULL << i);
        }
    }
    return value;
}

void can_unpack_bits(const uint8_t *data, unsigned start_bit, unsigned length, uint64_t *value)
{
    if (value != 0) {
        *value = can_pack_bits(data, start_bit, length);
    }
}

static void can_put_bits(uint8_t *data, unsigned start_bit, unsigned length, uint64_t value)
{
    unsigned i;
    for (i = 0u; i < length && i < 64u; ++i) {
        const unsigned bit = start_bit + i;
        const uint8_t mask = (uint8_t)(1u << (bit % 8u));
        if (((value >> i) & 1ULL) != 0u) {
            data[bit / 8u] |= mask;
        } else {
            data[bit / 8u] &= (uint8_t)(~mask);
        }
    }
}

int can_frame_valid(const CanFrame *frame)
{
    return frame != 0 && frame->length <= 8u;
}

int can_encode_drive_command_with_limit(CanFrame *frame, int16_t command_rpm,
                                        uint8_t enable, uint8_t direction,
                                        uint16_t current_limit_centi_a)
{
    if (!can_frame_valid(frame) || enable > 1u || direction > 1u ||
        current_limit_centi_a > TITAN_CAN_DEFAULT_CURRENT_LIMIT_CENTI_A) {
        return 0;
    }
    memset(frame->data, 0, sizeof(frame->data));
    frame->id = TITAN_CAN_ID_DRIVE_COMMAND;
    frame->length = 8u;
    can_put_bits(frame->data, 0u, 1u, enable);
    can_put_bits(frame->data, 1u, 1u, direction);
    can_put_bits(frame->data, 8u, 16u, (uint16_t)command_rpm);
    can_put_bits(frame->data, 24u, 16u, current_limit_centi_a);
    return 1;
}

int can_encode_drive_command(CanFrame *frame, int16_t command_rpm, uint8_t enable)
{
    const uint8_t direction = command_rpm < 0 ? 1u : 0u;
    return can_encode_drive_command_with_limit(frame, command_rpm, enable, direction,
                                                TITAN_CAN_DEFAULT_CURRENT_LIMIT_CENTI_A);
}

int can_decode_drive_command(const CanFrame *frame, int16_t *command_rpm,
                             uint8_t *enable, uint8_t *direction,
                             uint16_t *current_limit_centi_a)
{
    uint64_t raw_rpm, raw_limit;
    if (!can_frame_valid(frame) || frame->id != TITAN_CAN_ID_DRIVE_COMMAND ||
        frame->length < 5u || command_rpm == 0 || enable == 0 || direction == 0 ||
        current_limit_centi_a == 0) {
        return 0;
    }
    raw_rpm = can_pack_bits(frame->data, 8u, 16u);
    raw_limit = can_pack_bits(frame->data, 24u, 16u);
    *command_rpm = (int16_t)(uint16_t)raw_rpm;
    *enable = (uint8_t)(frame->data[0] & 1u);
    *direction = (uint8_t)((frame->data[0] >> 1u) & 1u);
    *current_limit_centi_a = (uint16_t)raw_limit;
    return 1;
}

int can_encode_motor_status(CanFrame *frame, int16_t speed_rpm,
                            int16_t current_centi_a, int16_t torque_milli_nm,
                            uint8_t state, uint8_t fault_active)
{
    if (!can_frame_valid(frame) || state > 7u || fault_active > 1u) {
        return 0;
    }
    memset(frame->data, 0, sizeof(frame->data));
    frame->id = TITAN_CAN_ID_MOTOR_STATUS;
    frame->length = 8u;
    can_put_bits(frame->data, 0u, 16u, (uint16_t)speed_rpm);
    can_put_bits(frame->data, 16u, 16u, (uint16_t)current_centi_a);
    can_put_bits(frame->data, 32u, 16u, (uint16_t)torque_milli_nm);
    can_put_bits(frame->data, 48u, 8u, state);
    can_put_bits(frame->data, 56u, 1u, fault_active);
    return 1;
}

int can_decode_motor_status(const CanFrame *frame, int16_t *speed_rpm,
                            int16_t *current_centi_a)
{
    uint64_t raw_speed, raw_current;
    if (!can_frame_valid(frame) || frame->id != TITAN_CAN_ID_MOTOR_STATUS ||
        frame->length < 4u || speed_rpm == 0 || current_centi_a == 0) {
        return 0;
    }
    raw_speed = can_pack_bits(frame->data, 0u, 16u);
    raw_current = can_pack_bits(frame->data, 16u, 16u);
    *speed_rpm = (int16_t)(uint16_t)raw_speed;
    *current_centi_a = (int16_t)(uint16_t)raw_current;
    return 1;
}
