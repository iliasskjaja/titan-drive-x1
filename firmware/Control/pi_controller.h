#ifndef TITAN_PI_CONTROLLER_H
#define TITAN_PI_CONTROLLER_H

typedef struct {
    float kp;
    float ki;
    float integral;
    float last_raw;
    float last_output;
} PiController;

void pi_init(PiController *pi, float kp, float ki);
void pi_reset(PiController *pi);
float pi_step(PiController *pi, float error, float dt_s,
              float feedforward, float output_limit);

#endif /* TITAN_PI_CONTROLLER_H */
