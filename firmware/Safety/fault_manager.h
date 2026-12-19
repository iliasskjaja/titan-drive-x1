#ifndef TITAN_FAULT_MANAGER_H
#define TITAN_FAULT_MANAGER_H

#include <stdint.h>

typedef enum {
    TITAN_FAULT_NONE = 0,
    TITAN_FAULT_CURRENT_SENSOR_LOST,
    TITAN_FAULT_ENCODER_LOST,
    TITAN_FAULT_OVERTEMPERATURE,
    TITAN_FAULT_UNDERVOLTAGE,
    TITAN_FAULT_OVERVOLTAGE,
    TITAN_FAULT_OVERCURRENT,
    TITAN_FAULT_CAN_TIMEOUT,
    TITAN_FAULT_ROTOR_BLOCKED
} TitanFaultCode;

typedef struct {
    int latch;
    int code;
    float can_timer;
    float stall_timer;
} FaultManager;

void fault_manager_init(FaultManager *manager);
void fault_manager_reset(FaultManager *manager);
int fault_manager_update(FaultManager *manager, float current_a, float vbus_v,
                         float temperature_c, float dt_s, uint32_t flags,
                         float i_fault_a, float vbus_min_v, float vbus_max_v,
                         float temperature_fault_c, float can_timeout_s,
                         float stall_timeout_s);
const char *fault_manager_name(int code);

#endif /* TITAN_FAULT_MANAGER_H */
