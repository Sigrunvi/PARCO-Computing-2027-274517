#include <math.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <inttypes.h>
#include <omp.h>
#include "integrand.h"

double tmin, tmax;   /* raskeste og tregeste tråd i siste kjøring */

/* Tar tiden for én tråd og oppdaterer tmin/tmax */
static void record(double t) {
    #pragma omp critical
    {
        if (t < tmin) tmin = t;
        if (t > tmax) tmax = t;
    }
}

double trapezoid(double (*f)(double), double a, double b, int64_t n) {
    double h = (b - a) / n;
    double sum = 0.5 * (f(a) + f(b));
    tmin = 1e30; tmax = 0.0;

    #pragma omp parallel reduction(+:sum)
    {
        double t0 = omp_get_wtime();
        #pragma omp for schedule(runtime) nowait
        for (int64_t i = 1; i < n; i++) {
            sum += f(a + i * h);
        }
        record(omp_get_wtime() - t0);
    }
    return sum * h;
}

double simpson(double (*f)(double), double a, double b, int64_t n) {
    double h = (b - a) / n;
    double sum = f(a) + f(b);
    tmin = 1e30; tmax = 0.0;

    #pragma omp parallel reduction(+:sum)
    {
        double t0 = omp_get_wtime();
        #pragma omp for schedule(runtime) nowait
        for (int64_t i = 1; i < n; i++) {
            double fx = f(a + i * h);
            sum += (i % 2 == 0) ? 2.0 * fx : 4.0 * fx;
        }
        record(omp_get_wtime() - t0);
    }
    return sum * h / 3.0;
}

int main(int argc, char **argv) {
    const double a = A_INT, b = B_INT;
    const double exact = exact_value();
    int64_t n = (argc > 1) ? atoll(argv[1]) : 1000;
    int p = omp_get_max_threads();

#ifdef SIMPSON
    double (*rule)(double (*)(double), double, double, int64_t) = simpson;
    const char *name = "simpson";
#else
    double (*rule)(double (*)(double), double, double, int64_t) = trapezoid;
    const char *name = "trapezoid";
#endif

    /* rule,integrand,threads,n,result,abs_error,time_s,tmin_s,tmax_s */
    double t0 = omp_get_wtime();
    double r = rule(f, a, b, n);
    double t1 = omp_get_wtime();
    printf("%s,smooth,%d,%lld,%.16e,%.3e,%.6f,%.6f,%.6f\n", name, p, (long long)n,
           r, fabs(r - exact), t1 - t0, tmin, tmax);

    t0 = omp_get_wtime();
    r = rule(g, a, b, n);
    t1 = omp_get_wtime();
    printf("%s,heavy,%d,%lld,%.16e,%.3e,%.6f,%.6f,%.6f\n", name, p, (long long)n,
           r, fabs(r - exact), t1 - t0, tmin, tmax);
    return 0;
}
