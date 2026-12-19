#include "platform.h"

#ifdef TITAN_TARGET_STM32
#include "stm32g4xx_hal.h"
uint32_t platform_millis(void) { return HAL_GetTick(); }
void platform_delay_ms(uint32_t milliseconds) { HAL_Delay(milliseconds); }
#else
#include <time.h>
uint32_t platform_millis(void)
{
    struct timespec now;
    (void)clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint32_t)(now.tv_sec * 1000u + now.tv_nsec / 1000000u);
}
void platform_delay_ms(uint32_t milliseconds)
{
    struct timespec delay;
    delay.tv_sec = milliseconds / 1000u;
    delay.tv_nsec = (long)(milliseconds % 1000u) * 1000000L;
    (void)nanosleep(&delay, 0);
}
#endif
