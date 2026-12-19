CC ?= gcc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror
SOURCES := Control/pi_controller.c Control/motor_control.c Control/current_control.c Control/speed_control.c Drivers/signal_filter.c Drivers/pwm_driver.c Drivers/adc_driver.c Drivers/encoder.c Drivers/temperature.c Safety/fault_manager.c Safety/safety.c Diagnostics/state_machine.c Diagnostics/watchdog.c Diagnostics/fault_logger.c Communication/can_protocol.c Communication/telemetry.c
BUILD := build

.PHONY: all test clean shared
all: $(BUILD)/titan_host_smoke $(BUILD)/titan_unit_tests

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/titan_host_smoke: Application/main.c $(SOURCES) | $(BUILD)
	$(CC) $(CFLAGS) -I. $^ -lm -o $@

$(BUILD)/titan_unit_tests: Tests/test_control.c $(SOURCES) | $(BUILD)
	$(CC) $(CFLAGS) -I. $^ -lm -o $@

shared: | $(BUILD)
	$(CC) $(CFLAGS) -fPIC -shared -I. $(SOURCES) -lm -o $(BUILD)/libtitan_control.so

test: all shared
	./$(BUILD)/titan_unit_tests
	./$(BUILD)/titan_host_smoke

clean:
	rm -rf $(BUILD)
