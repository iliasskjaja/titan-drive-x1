#ifndef TITAN_SIGNAL_FILTER_H
#define TITAN_SIGNAL_FILTER_H

typedef struct {
    float alpha;
    float value;
} SignalFilter;

void signal_filter_init(SignalFilter *filter, float cutoff_hz, float dt_s);
float signal_filter_update(SignalFilter *filter, float sample);
void signal_filter_reset(SignalFilter *filter);

#endif /* TITAN_SIGNAL_FILTER_H */
