#include "fault_manager.h"
#include "../Config/configuration.h"
#include <math.h>

void fault_manager_init(FaultManager *manager)
{
    fault_manager_reset(manager);
}

void fault_manager_reset(FaultManager *manager)
{
    manager->latch = 0;
    manager->code = TITAN_FAULT_NONE;
    manager->can_timer = 0.0f;
    manager->stall_timer = 0.0f;
}

int fault_manager_update(FaultManager *manager, float current_a, float vbus_v,
                         float temperature_c, float dt_s, uint32_t flags,
                         float i_fault_a, float vbus_min_v, float vbus_max_v,
                         float temperature_fault_c, float can_timeout_s,
                         float stall_timeout_s)
{
    if (manager->latch) {
        return manager->code;
    }
    if ((flags & TITAN_FLAG_CURRENT_SENSOR_LOST) != 0u) {
        manager->latch = 1;
        manager->code = TITAN_FAULT_CURRENT_SENSOR_LOST;
    } else if ((flags & TITAN_FLAG_ENCODER_LOST) != 0u) {
        manager->latch = 1;
        manager->code = TITAN_FAULT_ENCODER_LOST;
    } else if (temperature_c >= temperature_fault_c) {
        manager->latch = 1;
        manager->code = TITAN_FAULT_OVERTEMPERATURE;
    } else if (vbus_v < vbus_min_v) {
        manager->latch = 1;
        manager->code = TITAN_FAULT_UNDERVOLTAGE;
    } else if (vbus_v > vbus_max_v) {
        manager->latch = 1;
        manager->code = TITAN_FAULT_OVERVOLTAGE;
    } else if (fabsf(current_a) >= i_fault_a) {
        manager->latch = 1;
        manager->code = TITAN_FAULT_OVERCURRENT;
    } else if ((flags & TITAN_FLAG_CAN_LOST) != 0u) {
        manager->can_timer += dt_s;
        if (manager->can_timer >= can_timeout_s) {
            manager->latch = 1;
            manager->code = TITAN_FAULT_CAN_TIMEOUT;
        }
    } else {
        manager->can_timer = 0.0f;
    }
    if ((flags & TITAN_FLAG_ROTOR_BLOCKED) != 0u && fabsf(current_a) > 2.0f) {
        manager->stall_timer += dt_s;
        if (manager->stall_timer >= stall_timeout_s) {
            manager->latch = 1;
            manager->code = TITAN_FAULT_ROTOR_BLOCKED;
        }
    } else {
        manager->stall_timer = 0.0f;
    }
    return manager->code;
}

const char *fault_manager_name(int code)
{
    switch (code) {
    case TITAN_FAULT_NONE: return "NONE";
    case TITAN_FAULT_CURRENT_SENSOR_LOST: return "CURRENT_SENSOR_LOST";
    case TITAN_FAULT_ENCODER_LOST: return "ENCODER_LOST";
    case TITAN_FAULT_OVERTEMPERATURE: return "OVERTEMPERATURE";
    case TITAN_FAULT_UNDERVOLTAGE: return "UNDERVOLTAGE";
    case TITAN_FAULT_OVERVOLTAGE: return "OVERVOLTAGE";
    case TITAN_FAULT_OVERCURRENT: return "OVERCURRENT";
    case TITAN_FAULT_CAN_TIMEOUT: return "CAN_TIMEOUT";
    case TITAN_FAULT_ROTOR_BLOCKED: return "ROTOR_BLOCKED";
    default: return "UNKNOWN";
    }
}
