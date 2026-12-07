#include "integrand.h"

// smoth function
double exp(double x) {
    return exp(x);
}

// rapidly varying
double exp_taylor(double x) {
    double term = 1.0;
    double sum = 1.0;
    for (int k = 1; term > 1e-17 * sum; k++) {
        term *= x / k;
        sum  += term;
    }
    return sum;
}