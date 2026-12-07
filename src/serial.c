#include <math.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <inttypes.h>
#include <time.h>
#include "integrand.h"

typedef double (*rule_fn)(double (*)(double), double, double, int64_t);

double trapezoid(double (*f)(double), double a, double b, int64_t n) {
    double h = (b - a) / n;
    double sum = 0.5 * (f(a) + f(b));
    for (int64_t i = 1; i < n; i++) {
        sum += f(a + i * h);
    }
    return sum * h;
}

double simpson(double (*f)(double), double a, double b, int64_t n) {
    double h = (b - a) / n;
    double sum = f(a) + f(b);
    for (int64_t i = 1; i < n; i++){
        double fx = f(a + i * h);
        sum += (i % 2 == 0) ? 2.0 * fx : 4.0 * fx;
    }
    return sum * h / 3.0;
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + 1e-9 * t.tv_nsec;
}

int main(int argc, char **argv) {

    const double a = A_INT, b = B_INT;
    const double exact = exact_value();
    int64_t n = (argc > 1) ? atoll(argv[1]) : 1000; // default n = 1000

#ifdef SIMPSON
    rule_fn rule = simpson;   const char *name = "simpson";
    if (n % 2 != 0) { fprintf(stderr, "Simpson krever partall n\n"); return 1; }
#else
    rule_fn rule = trapezoid; const char *name = "trapezoid";
#endif

    double t0 = now();
    double rs = rule(f, a, b, n);
    double t1 = now();
    double rh = rule(g, a, b, n);
    double t2 = now();

    /* rule,integrand,n,result,rel_error,time_s */
    printf("%s,smooth,%" PRId64 ",%.16e,%.3e,%.9f\n", name, n, rs, fabs(rs - exact) / fabs(exact), t1 - t0);
    printf("%s,heavy,%"  PRId64 ",%.16e,%.3e,%.9f\n", name, n, rh, fabs(rh - exact) / fabs(exact), t2 - t1);
    return 0;
}