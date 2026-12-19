#ifndef TITAN_WATCHDOG_H
#define TITAN_WATCHDOG_H
#include <stdint.h>
typedef struct { uint32_t last_kick_ms; uint32_t timeout_ms; } Watchdog;
void watchdog_init(Watchdog *watchdog, uint32_t timeout_ms);
int watchdog_kick(Watchdog *watchdog, uint32_t now_ms);
int watchdog_expired(const Watchdog *watchdog, uint32_t now_ms);
#endif
