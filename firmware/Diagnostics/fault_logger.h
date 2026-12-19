#ifndef TITAN_FAULT_LOGGER_H
#define TITAN_FAULT_LOGGER_H
#include <stdint.h>
#define TITAN_FAULT_LOG_CAPACITY 16u
typedef struct { uint32_t code; uint32_t timestamp_ms; } FaultLogEntry;
typedef struct { FaultLogEntry entries[TITAN_FAULT_LOG_CAPACITY]; uint32_t count; uint32_t next; } FaultLogger;
void fault_logger_init(FaultLogger *logger);
void fault_logger_push(FaultLogger *logger, uint32_t code, uint32_t timestamp_ms);
#endif
