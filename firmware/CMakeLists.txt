cmake_minimum_required(VERSION 3.16)
project(titan_embedded_c VERSION 1.0.0 LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -Wall -Wextra -Werror")

set(TITAN_CONTROL_SOURCES
    Control/pi_controller.c
    Control/motor_control.c
    Control/current_control.c
    Control/speed_control.c
    Drivers/signal_filter.c
    Drivers/pwm_driver.c
    Drivers/adc_driver.c
    Drivers/encoder.c
    Drivers/temperature.c
    Safety/fault_manager.c
    Safety/safety.c
    Diagnostics/state_machine.c
    Diagnostics/watchdog.c
    Diagnostics/fault_logger.c
    Communication/can_protocol.c
    Communication/telemetry.c
)

add_library(titan_control SHARED ${TITAN_CONTROL_SOURCES})
target_include_directories(titan_control PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
add_executable(titan_host_smoke Application/main.c)
target_link_libraries(titan_host_smoke PRIVATE titan_control)
add_executable(titan_unit_tests Tests/test_control.c)
target_link_libraries(titan_unit_tests PRIVATE titan_control m)
enable_testing()
add_test(NAME titan_unit_tests COMMAND titan_unit_tests)
add_test(NAME titan_host_smoke COMMAND titan_host_smoke)
