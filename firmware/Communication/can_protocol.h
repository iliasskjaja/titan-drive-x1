#ifndef TITAN_CAN_PROTOCOL_H
#define TITAN_CAN_PROTOCOL_H
#include <stdint.h>

/* TITAN_DRIVE_X1 DBC 1.0 contract. All multi-byte signals use Intel/
 * little-endian bit numbering, as in TitanDrive.dbc. */
#define TITAN_CAN_ID_DRIVE_COMMAND 0x100u
#define TITAN_CAN_ID_MOTOR_STATUS 0x101u
#define TITAN_CAN_ID_ELECTRICAL 0x102u
#define TITAN_CAN_ID_THERMAL 0x103u
#define TITAN_CAN_ID_FAULT 0x104u
#define TITAN_CAN_ID_DIAGNOSTIC 0x105u
#define TITAN_CAN_ID_PARAMETERS 0x106u
#define TITAN_CAN_ID_HEARTBEAT 0x107u
#define TITAN_CAN_DEFAULT_CURRENT_LIMIT_CENTI_A 500u

typedef struct { uint16_t id; uint8_t length; uint8_t data[8]; } CanFrame;
uint64_t can_pack_bits(const uint8_t *data, unsigned start_bit, unsigned length);
void can_unpack_bits(const uint8_t *data, unsigned start_bit, unsigned length, uint64_t *value);
int can_frame_valid(const CanFrame *frame);

int can_encode_drive_command(CanFrame *frame, int16_t command_rpm, uint8_t enable);
int can_encode_drive_command_with_limit(CanFrame *frame, int16_t command_rpm,
                                        uint8_t enable, uint8_t direction,
                                        uint16_t current_limit_centi_a);
int can_decode_drive_command(const CanFrame *frame, int16_t *command_rpm,
                             uint8_t *enable, uint8_t *direction,
                             uint16_t *current_limit_centi_a);
int can_encode_motor_status(CanFrame *frame, int16_t speed_rpm,
                            int16_t current_centi_a, int16_t torque_milli_nm,
                            uint8_t state, uint8_t fault_active);
int can_decode_motor_status(const CanFrame *frame, int16_t *speed_rpm,
                            int16_t *current_centi_a);
#endif
