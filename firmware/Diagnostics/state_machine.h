#ifndef TITAN_STATE_MACHINE_H
#define TITAN_STATE_MACHINE_H
#include <stdint.h>
typedef enum {
    INITIALIZATION = 0, SELF_TEST, IDLE, READY, RUN, STOPPING, FAULT, EMERGENCY_STOP
} TitanState;
typedef struct { TitanState state; uint32_t self_test_done; } StateMachine;
void state_machine_init(StateMachine *machine);
void state_machine_update(StateMachine *machine, int fault_latched, int emergency_stop,
                          int ready, int run_request);
#endif
