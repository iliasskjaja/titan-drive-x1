#ifndef TITAN_TASKS_H
#define TITAN_TASKS_H
#include "FreeRTOS.h"
#include "task.h"
#include "queue.h"
#include "semphr.h"
#include <stdint.h>

typedef struct { float speed_rpm; float current_a; float voltage_v; float temperature_c; uint32_t sequence; } TitanTelemetry_t;
typedef struct { TaskHandle_t speed; TaskHandle_t can; TaskHandle_t diagnostic; TaskHandle_t thermal; TaskHandle_t telemetry; TaskHandle_t logging; } TitanTaskHandles_t;
extern TitanTaskHandles_t titan_tasks;
extern QueueHandle_t titan_telemetry_queue;
extern QueueHandle_t titan_fault_queue;
extern SemaphoreHandle_t titan_can_mutex;
void tasks_create(void);
void app_freertos_init(void);
void current_control_isr(void);
void vSpeedSupervisorTask(void *argument);
void vCanTask(void *argument);
void vDiagnosticTask(void *argument);
void vThermalTask(void *argument);
void vTelemetryTask(void *argument);
void vLoggingTask(void *argument);
#endif
