#include <math.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <mpi.h>
#include "integrand.h"

/*
 * Fordeling av de indre punktene i = 1 .. n-1 mellom rankene:
 *   blokk (standard): rank r får et sammenhengende intervall [lo, hi), step = 1
 *   syklisk (-DCYCLIC): rank r får punktene 1+r, 1+r+P, 1+r+2P, ... (step = P)
 * Med syklisk fordeling får hver rank en jevn blanding av billige (små x) og
 * dyre (store x) punkter for g(x), uten noen kostmodell.
 */
#ifndef CYCLIC
static void block_range(int64_t n, int rank, int size, int64_t *lo, int64_t *hi) {
    int64_t m = n - 1;                 /* antall indre punkter */
    int64_t q = m / size;
    int64_t r = m % size;
    *lo = 1 + rank * q + (rank < r ? rank : r);
    *hi = *lo + q + (rank < r ? 1 : 0);
}
#endif

/* Lokal delsum (uten endepunkter og uten faktor h).
 * Simpson-vekten (4 for odde, 2 for jevn i) bestemmes av den globale indeksen i,
 * så den blir riktig uansett om rankens punkter er sammenhengende eller sykliske. */
static double local_sum(double (*fn)(double), double a, double h,
                        int64_t lo, int64_t hi, int64_t step) {
    double sum = 0.0;
    for (int64_t i = lo; i < hi; i += step) {
        double fx = fn(a + i * h);
#ifdef SIMPSON
        sum += (i % 2 == 0) ? 2.0 * fx : 4.0 * fx;
#else
        sum += fx;
#endif
    }
    return sum;
}

int main(int argc, char **argv) {
    MPI_Init(&argc, &argv);
    int rank;
    int size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    const double a = A_INT;
    const double b = B_INT;
    const double exact = exact_value();
    int64_t n = (argc > 1) ? atoll(argv[1]) : 1000;

#ifdef SIMPSON
    const char *name = "simpson";
    if (n % 2 != 0) {
        if (rank == 0) fprintf(stderr, "Simpson krever partall n\n");
        MPI_Abort(MPI_COMM_WORLD, 1);
    }
#else
    const char *name = "trapezoid";
#endif

    double h = (b - a) / n;
    int64_t lo;
    int64_t hi;
    int64_t step;
#ifdef CYCLIC
    lo = 1 + rank;                     /* første indre punkt for denne ranken */
    hi = n;                            /* alle indre punkter: i < n */
    step = size;                       /* hopp P punkter */
#else
    block_range(n, rank, size, &lo, &hi);
    step = 1;
#endif

    double (*fns[2])(double) = {f, g};
    const char *fnames[2] = {"smooth", "heavy"};

    /* stdout (rank 0): rule,integrand,procs,n,result,rel_error,time_s,tmin_s,tmax_s */
    for (int k = 0; k < 2; k++) {
        MPI_Barrier(MPI_COMM_WORLD);           /* felles start */
        double t0 = MPI_Wtime();

        double my = local_sum(fns[k], a, h, lo, hi, step);
        double tc = MPI_Wtime();
        double tcomp = tc - t0;                /* ren beregningstid per rank */

        double total = 0.0;
        MPI_Reduce(&my, &total, 1, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);
        double t1 = MPI_Wtime();
        double tred = t1 - tc;                 /* venting + reduksjon */

        double tmin, tmax;
        MPI_Reduce(&tcomp, &tmin, 1, MPI_DOUBLE, MPI_MIN, 0, MPI_COMM_WORLD);
        MPI_Reduce(&tcomp, &tmax, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

        double mine[2] = {tcomp, tred};
        double *all = (rank == 0) ? malloc(2 * (size_t)size * sizeof(double)) : NULL;
        MPI_Gather(mine, 2, MPI_DOUBLE, all, 2, MPI_DOUBLE, 0, MPI_COMM_WORLD);

        if (rank == 0) {
#ifdef SIMPSON
            double r = (total + fns[k](a) + fns[k](b)) * h / 3.0;
#else
            double r = (total + 0.5 * (fns[k](a) + fns[k](b))) * h;
#endif
            printf("%s,%s,%d,%lld,%.16e,%.3e,%.6f,%.6f,%.6f\n", name, fnames[k], size,
                   (long long)n, r, fabs(r - exact) / fabs(exact), t1 - t0, tmin, tmax);
            /* per-rank linjer: R,rule,integrand,n,procs,rank,t_comp,t_reduce */
            for (int q = 0; q < size; q++)
                printf("R,%s,%s,%lld,%d,%d,%.6f,%.6f\n", name, fnames[k],
                       (long long)n, size, q, all[2 * q], all[2 * q + 1]);
            free(all);
        }
    }

    MPI_Finalize();
    return 0;
}
