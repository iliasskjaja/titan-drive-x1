#include "state_machine.h"

void state_machine_init(StateMachine *machine)
{
    machine->state = INITIALIZATION;
    machine->self_test_done = 0u;
}

void state_machine_update(StateMachine *machine, int fault_latched, int emergency_stop,
                          int ready, int run_request)
{
    if (emergency_stop) {
        machine->state = EMERGENCY_STOP;
    } else if (fault_latched) {
        machine->state = FAULT;
    } else {
        switch (machine->state) {
        case INITIALIZATION:
            machine->self_test_done = 1u;
            machine->state = SELF_TEST;
            break;
        case SELF_TEST:
            machine->state = ready ? IDLE : SELF_TEST;
            break;
        case IDLE:
            machine->state = ready ? READY : IDLE;
            break;
        case READY:
            machine->state = run_request ? RUN : READY;
            break;
        case RUN:
            machine->state = run_request ? RUN : STOPPING;
            break;
        case STOPPING:
            machine->state = READY;
            break;
        default:
            machine->state = IDLE;
            break;
        }
    }
}
