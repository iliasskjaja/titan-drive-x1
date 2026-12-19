#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "../Control/motor_control.h"
#include "../Config/configuration.h"
#include "../Control/current_control.h"
#include "../Control/speed_control.h"
#include "../Drivers/pwm_driver.h"
#include "../Drivers/adc_driver.h"
#include "../Drivers/encoder.h"
#include "../Diagnostics/state_machine.h"
#include "../Diagnostics/watchdog.h"
#include "../Communication/can_protocol.h"
#include "../Communication/telemetry.h"
#include "../Safety/fault_manager.h"

static int tests_run = 0;
#define CHECK(condition) do { assert(condition); tests_run++; } while (0)

static void test_pi(void)
{
    PiController pi;
    pi_init(&pi, 1.0f, 10.0f);
    float output = pi_step(&pi, 2.0f, 0.1f, 0.0f, 5.0f);
    CHECK(fabsf(output - 4.0f) < 1.0e-5f);
    output = pi_step(&pi, 100.0f, 0.1f, 0.0f, 5.0f);
    CHECK(output == 5.0f);
    CHECK(pi.integral < 5.0f);
    pi_reset(&pi);
    CHECK(pi.integral == 0.0f);
}

static void test_controller(void)
{
    MotorController controller;
    MotorControlOutput output;
    motor_control_init(&controller);
    motor_control_step(&controller, 0.0f, 0.0f, 0.0f, 24.0f, 25.0f, 0u, &output);
    CHECK(output.fault_latched == 0);
    CHECK(output.voltage == 0.0f);
    motor_control_step(&controller, 7.0f, 0.0f, 0.0f, 24.0f, 25.0f, 0u, &output);
    CHECK(output.fault_latched == 1);
    CHECK(output.fault_code == TITAN_FAULT_OVERCURRENT);
    CHECK(output.voltage == 0.0f);
}

static void test_faults(void)
{
    FaultManager manager;
    fault_manager_init(&manager);
    (void)fault_manager_update(&manager, 0.0f, 24.0f, 90.0f, 0.001f, 0u,
                               6.0f, 16.0f, 28.0f, 85.0f, 0.1f, 0.15f);
    CHECK(manager.code == TITAN_FAULT_OVERTEMPERATURE);
    fault_manager_reset(&manager);
    (void)fault_manager_update(&manager, 0.0f, 24.0f, 25.0f, 0.05f,
                               TITAN_FLAG_CAN_LOST, 6.0f, 16.0f, 28.0f,
                               85.0f, 0.1f, 0.15f);
    CHECK(manager.latch == 0);
    (void)fault_manager_update(&manager, 0.0f, 24.0f, 25.0f, 0.05f,
                               TITAN_FLAG_CAN_LOST, 6.0f, 16.0f, 28.0f,
                               85.0f, 0.1f, 0.15f);
    CHECK(manager.code == TITAN_FAULT_CAN_TIMEOUT);
}

static void test_drivers(void)
{
    PwmDriver pwm;
    pwm_driver_init(&pwm, 1000u, 10u);
    CHECK(pwm_driver_duty_to_compare(&pwm, 0.5f) == 500u);
    CHECK(pwm_driver_duty_to_compare(&pwm, 2.0f) == 1000u);
    CHECK(adc_driver_voltage_to_code(0.0f) == 0u);
    CHECK(adc_driver_voltage_to_code(3.3f) == 4095u);
    CHECK(fabsf(adc_driver_code_to_voltage(2048u) - 1.6508f) < 0.01f);
    Encoder encoder;
    encoder_init(&encoder);
    (void)encoder_speed_rad_s(&encoder, 0, 0.001f);
    float speed = encoder_speed_rad_s(&encoder, 4, 0.001f);
    CHECK(speed > 6.0f && speed < 7.0f);
}

static void test_state_and_comm(void)
{
    StateMachine machine;
    state_machine_init(&machine);
    state_machine_update(&machine, 0, 0, 1, 0);
    CHECK(machine.state == SELF_TEST);
    state_machine_update(&machine, 0, 0, 1, 0);
    CHECK(machine.state == IDLE);
    state_machine_update(&machine, 0, 0, 1, 0);
    CHECK(machine.state == READY);
    state_machine_update(&machine, 0, 0, 1, 1);
    CHECK(machine.state == RUN);
    state_machine_update(&machine, 1, 0, 1, 1);
    CHECK(machine.state == FAULT);
    Watchdog watchdog;
    watchdog_init(&watchdog, 100u);
    (void)watchdog_kick(&watchdog, 1000u);
    CHECK(!watchdog_expired(&watchdog, 1050u));
    CHECK(watchdog_expired(&watchdog, 1101u));
    CanFrame frame;
    frame.length = 8u;
    CHECK(can_encode_drive_command(&frame, 3000, 1u) == 1);
    CHECK(frame.id == TITAN_CAN_ID_DRIVE_COMMAND);
    CHECK(frame.data[0] == 0x01u && frame.data[1] == 0xb8u && frame.data[2] == 0x0bu);
    CHECK(frame.data[3] == 0xf4u && frame.data[4] == 0x01u);
    CHECK(can_encode_drive_command(&frame, -1500, 1u) == 1);
    CHECK(frame.data[0] == 0x03u && frame.data[1] == 0x24u && frame.data[2] == 0xfau);
    int16_t decoded_rpm = 0;
    uint8_t decoded_enable = 0, decoded_direction = 0;
    uint16_t decoded_limit = 0;
    CHECK(can_decode_drive_command(&frame, &decoded_rpm, &decoded_enable,
                                   &decoded_direction, &decoded_limit) == 1);
    CHECK(decoded_rpm == -1500 && decoded_enable == 1 && decoded_direction == 1);
    CHECK(decoded_limit == 500u);
    CHECK(can_encode_motor_status(&frame, -2995, -302, 151, 4u, 0u) == 1);
    frame.length = 4u;
    int16_t speed = 0;
    int16_t current = 0;
    CHECK(can_decode_motor_status(&frame, &speed, &current) == 1);
    CHECK(speed == -2995 && current == -302);
    TelemetryFrame telemetry = {3000.0f, 1.0f, 24.0f, 25.0f, 42u};
    uint8_t buffer[32];
    uint32_t length = 0u;
    telemetry_encode_uart(&telemetry, buffer, sizeof(buffer), &length);
    CHECK(length == 20u);
}

int main(void)
{
    test_pi();
    test_controller();
    test_faults();
    test_drivers();
    test_state_and_comm();
    printf("TITAN C unit tests: %d checks PASS\n", tests_run);
    return 0;
}
