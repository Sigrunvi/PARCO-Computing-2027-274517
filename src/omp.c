#include <math.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <inttypes.h>
#include <omp.h>
#include "integrand.h"

#define MAX_THREADS 256

typedef double (*rule_fn)(double (*)(double), double, double, int64_t, double *);

double trapezoid(double (*f)(double), double a, double b, int64_t n, double *thread_times) {
    double h = (b - a) / n;
    double sum = 0.5 * (f(a) + f(b));

    #pragma omp parallel reduction(+:sum)
    {
        double t0 = omp_get_wtime();
        #pragma omp for schedule(runtime) nowait
        for (int64_t i = 1; i < n; i++) {
            sum += f(a + i * h);
        }
        if(thread_times != NULL) {
            thread_times[omp_get_thread_num()] = omp_get_wtime() - t0;
        }
    }
    return sum * h;
}

double simpson(double (*f)(double), double a, double b, int64_t n, double *thread_times) {
    double h = (b - a) / n;
    double sum = f(a) + f(b);

    #pragma omp parallel reduction(+:sum)
    {
        double t0 = omp_get_wtime();
        #pragma omp for schedule(runtime) nowait
        for (int64_t i = 1; i < n; i++) {
            double fx = f(a + i * h);
            double w = 2.0 + 2.0 * (i & 1);
            sum += w * fx;
        }
        if(thread_times != NULL) {
            thread_times[omp_get_thread_num()] = omp_get_wtime() - t0;
        }
    }
    return sum * h / 3.0;
}

int main(int argc, char **argv) {
    const double a = A_INT, b = B_INT;
    const double exact = exact_value();
    int64_t n = (argc > 1) ? atoll(argv[1]) : 1000;
    int p = omp_get_max_threads(); /* antall tråder, brukes til per-tråd-utskrift */
    double thread_times[MAX_THREADS] = {0.0};

#ifdef SIMPSON
    double (*rule)(double (*)(double), double, double, int64_t, double *) = simpson;
    const char *name = "simpson";
#else
    double (*rule)(double (*)(double), double, double, int64_t, double *) = trapezoid;
    const char *name = "trapezoid";
#endif

    /* stdout: rule,integrand,threads,n,result,abs_error,time_s,tmin_s,tmax_s
       stderr: rule,integrand,threads,n,tid,time_s   (én linje per tråd) */
    double (*fns[2])(double) = {f, g};
    const char *fnames[2] = {"smooth", "heavy"};

    /* Oppvarming uten timing: oppretter trådene og vekker kjernene før
       første måling (hver repetisjon er en ny prosess). */
    #pragma omp parallel
    {
        volatile double x = 0.0;
        for (int i = 0; i < 10000000; i++) x += 1e-9;
    }

    for (int k = 0; k < 2; k++) {
        double t0 = omp_get_wtime();
        double r = rule(fns[k], a, b, n, thread_times);
        double t1 = omp_get_wtime();
        double tmin = thread_times[0], tmax = thread_times[0];
        for (int t = 0; t < p; t++) {
            if (thread_times[t] < tmin) tmin = thread_times[t];
            if (thread_times[t] > tmax) tmax = thread_times[t];
            fprintf(stderr, "%s,%s,%d,%lld,%d,%.6f\n", name, fnames[k], p,
                    (long long)n, t, thread_times[t]);
        }
        printf("%s,%s,%d,%lld,%.16e,%.3e,%.6f,%.6f,%.6f\n", name, fnames[k], p,
               (long long)n, r, fabs(r - exact) / fabs(exact), t1 - t0, tmin, tmax);
    }
    return 0;
}
