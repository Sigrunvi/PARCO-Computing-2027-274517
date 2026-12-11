# Parallel numerical integration (PARCO 2026/27, project 11)

Trapezoid and Simpson integration of `f(x) = exp(x)` and `g(x)` (Taylor series of exp, cost grows with x), in three versions: serial, OpenMP and MPI (block and cyclic distribution).

```
src/       C code (serial.c, omp.c, mpi.c, integrand.c)
scripts/   run scripts (*.sh) and PBS jobs (*.pbs)
results/   CSV files and job logs used in the report
plots/     figure scripts
figures/   figures in the report
```

## Requirements

- GCC 14.2.0 (with OpenMP), MPICH 4.3.0, make
- Python 3.12 with the packages in `requirements.txt`

On the UniTN HPC cluster:

```bash
module load MPICH/4.3.0-GCC-14.2.0
```

## Build

```bash
make        # bin/serial_{trap,simpson}, bin/omp_{trap,simpson}
make mpi    # bin/mpi_{trap,simpson}[_cyclic]
make clean
```

## Run

Run from the repository root, results go to `results/`:

```bash
./scripts/run_serial.sh   # results/serial.csv
./scripts/run_omp.sh      # results/omp.csv, omp_threads.csv
./scripts/run_mpi.sh      # results/mpi.csv, mpi_ranks.csv
```

On the cluster (PBS), the jobs used for the report:

```bash
qsub scripts/omp.pbs      # serial + OpenMP, 1 node x 16 cores
qsub scripts/mpi.pbs      # MPI, 2 nodes x 16 ranks
qsub scripts/small.pbs    # small n, results/small/
```

Each run writes a `*_meta.txt` file (commit, node, compiler, modules) and a log in `results/logs/`.

## Figures

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 plots/plots.py                   # results/ -> figures/
```
