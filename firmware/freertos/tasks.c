#include "tasks.h"
#include "../10_Embedded_C/Diagnostics/fault_logger.h"

TitanTaskHandles_t titan_tasks;
QueueHandle_t titan_telemetry_queue;
QueueHandle_t titan_fault_queue;
SemaphoreHandle_t titan_can_mutex;
static FaultLogger fault_logger;

/* Static allocation: no heap is required by this reference architecture. */
static StaticTask_t speed_tcb, can_tcb, diagnostic_tcb, thermal_tcb, telemetry_tcb, logging_tcb;
static StackType_t speed_stack[512], can_stack[512], diagnostic_stack[512];
static StackType_t thermal_stack[384], telemetry_stack[512], logging_stack[384];
static StaticQueue_t telemetry_queue_struct, fault_queue_struct;
static uint8_t telemetry_queue_storage[8 * sizeof(TitanTelemetry_t)];
static uint8_t fault_queue_storage[8 * sizeof(uint32_t)];
static StaticSemaphore_t can_mutex_struct;

static void create_tasks(void)
{
    (void)xTaskCreateStatic(vSpeedSupervisorTask, "SPEED", 512, 0, 4, speed_stack, &speed_tcb, &titan_tasks.speed);
    (void)xTaskCreateStatic(vCanTask, "CAN", 512, 0, 3, can_stack, &can_tcb, &titan_tasks.can);
    (void)xTaskCreateStatic(vDiagnosticTask, "DIAG", 512, 0, 5, diagnostic_stack, &diagnostic_tcb, &titan_tasks.diagnostic);
    (void)xTaskCreateStatic(vThermalTask, "THERMAL", 384, 0, 2, thermal_stack, &thermal_tcb, &titan_tasks.thermal);
    (void)xTaskCreateStatic(vTelemetryTask, "TELEMETRY", 512, 0, 1, telemetry_stack, &telemetry_tcb, &titan_tasks.telemetry);
    (void)xTaskCreateStatic(vLoggingTask, "LOG", 384, 0, 0, logging_stack, &logging_tcb, &titan_tasks.logging);
}

void tasks_create(void)
{
    titan_telemetry_queue = xQueueCreateStatic(8, sizeof(TitanTelemetry_t), telemetry_queue_storage, &telemetry_queue_struct);
    titan_fault_queue = xQueueCreateStatic(8, sizeof(uint32_t), fault_queue_storage, &fault_queue_struct);
    titan_can_mutex = xSemaphoreCreateMutexStatic(&can_mutex_struct);
    fault_logger_init(&fault_logger);
    create_tasks();
}

/* 1 kHz supervisor. The actual speed PI is divided inside the 20 kHz
 * current-control ISR; this task coordinates references and health signals. */
void vSpeedSupervisorTask(void *argument)
{
    TickType_t last = xTaskGetTickCount();
    (void)argument;
    for (;;) {
        (void)ulTaskNotifyTake(pdTRUE, 0);
        /* Target adapter: update ramp/reference coordinator and check ISR health. */
        vTaskDelayUntil(&last, pdMS_TO_TICKS(1));
    }
}

void vCanTask(void *argument)
{
    TickType_t last = xTaskGetTickCount();
    (void)argument;
    for (;;) {
        if (xSemaphoreTake(titan_can_mutex, pdMS_TO_TICKS(10)) == pdTRUE) {
            /* Target adapter: encode DBC Heartbeat/MotorStatus and transmit. */
            (void)xSemaphoreGive(titan_can_mutex);
        }
        vTaskDelayUntil(&last, pdMS_TO_TICKS(100));
    }
}

void vDiagnosticTask(void *argument)
{
    uint32_t fault = 0;
    (void)argument;
    for (;;) {
        if (xQueueReceive(titan_fault_queue, &fault, portMAX_DELAY) == pdTRUE) {
            fault_logger_push(&fault_logger, fault, (uint32_t)xTaskGetTickCount());
        }
    }
}

void vThermalTask(void *argument)
{
    TickType_t last = xTaskGetTickCount();
    (void)argument;
    for (;;) {
        /* Target adapter: read NTC/ADC and request deterministic thermal fault. */
        vTaskDelayUntil(&last, pdMS_TO_TICKS(100));
    }
}

void vTelemetryTask(void *argument)
{
    TickType_t last = xTaskGetTickCount();
    TitanTelemetry_t frame = {0};
    (void)argument;
    for (;;) {
        if (xQueueReceive(titan_telemetry_queue, &frame, 0) == pdTRUE) {
            /* Target adapter: telemetry_encode_uart and UART2 DMA transfer. */
        }
        vTaskDelayUntil(&last, pdMS_TO_TICKS(100));
    }
}

void vLoggingTask(void *argument)
{
    TickType_t last = xTaskGetTickCount();
    (void)argument;
    for (;;) {
        /* Target adapter: flush bounded fault logger without ISR dynamic allocation. */
        vTaskDelayUntil(&last, pdMS_TO_TICKS(1000));
    }
}
