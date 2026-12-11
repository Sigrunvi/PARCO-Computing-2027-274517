#pragma once
#include <time.h>

/* Monoton klokke: påvirkes ikke av endringer i systemtiden (NTP o.l.). */
static inline double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}
