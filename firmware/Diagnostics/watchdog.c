#include "watchdog.h"

void watchdog_init(Watchdog *watchdog, uint32_t timeout_ms)
{
    watchdog->last_kick_ms = 0u;
    watchdog->timeout_ms = timeout_ms;
}

int watchdog_kick(Watchdog *watchdog, uint32_t now_ms)
{
    watchdog->last_kick_ms = now_ms;
    return 1;
}

int watchdog_expired(const Watchdog *watchdog, uint32_t now_ms)
{
    return (now_ms - watchdog->last_kick_ms) > watchdog->timeout_ms;
}
