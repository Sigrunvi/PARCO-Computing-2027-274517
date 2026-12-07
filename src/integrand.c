#include "integrand.h"

//smooth function
double f(double x) {
    return exp(x);
}

// rapidly varying function
double g(double x) {
    double term = 1.0;
    double sum  = 1.0;
    for (int k = 1; term > 1e-17 * sum; k++) {
        term *= x / k;
        sum  += term;
    }
    return sum;
}
