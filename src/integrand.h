#pragma once
#include <math.h>

#define A_INT 0.0
#define B_INT 20.0

double f(double x);   
double g(double x);   

static inline double exact_value(void) { return exp(B_INT) - exp(A_INT); }
