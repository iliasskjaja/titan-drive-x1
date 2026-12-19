#include "fault_logger.h"

void fault_logger_init(FaultLogger *logger)
{
    logger->count = 0u;
    logger->next = 0u;
}

void fault_logger_push(FaultLogger *logger, uint32_t code, uint32_t timestamp_ms)
{
    logger->entries[logger->next].code = code;
    logger->entries[logger->next].timestamp_ms = timestamp_ms;
    logger->next = (logger->next + 1u) % TITAN_FAULT_LOG_CAPACITY;
    if (logger->count < TITAN_FAULT_LOG_CAPACITY) {
        logger->count++;
    }
}
