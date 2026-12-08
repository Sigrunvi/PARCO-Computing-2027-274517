# PARCO-Computing-2027-274517

//from claude

## Building

Requirements: `gcc` (C11 with GNU extensions) and `make`.

```bash
make            # builds both variants into bin/
make clean      # removes bin/ and build/
make debug      # rebuilds everything with -O0 -g (do not use for timings)
```

The integration rule is selected at **compile time** with the `SIMPSON` macro.
The same source file `src/serial.c` is compiled twice:

| Executable           | Rule                   | Compiler flag |
|----------------------|------------------------|---------------|
| `bin/serial_trap`    | Composite trapezoid    | (none)        |
| `bin/serial_simpson` | Composite Simpson 1/3  | `-DSIMPSON`   |

To build a single variant by hand:

```bash
gcc -O2 -Wall -Wextra -std=gnu11 -c src/integrand.c -o build/integrand.o
gcc -O2 -Wall -Wextra -std=gnu11 -DSIMPSON src/serial.c build/integrand.o -o bin/serial_simpson -lm
```

## Running

The number of subintervals `n` is given as the first command-line argument
(default: 1000):

```bash
./bin/serial_trap 1000000
./bin/serial_simpson 1000000      # n must be even for Simpson
make run                          # runs both variants with n = 1000
```

Each run prints one CSV line per integrand:

```
rule,integrand,n,result,abs_error,time_s
```

- `integrand`: `smooth` (sin x on [0, π]) or `heavy` (2.0 * x * cos(x * x) on [0, 10])
- `abs_error`: absolute error against the analytic value
- `time_s`: wall-clock time of the integration only (`CLOCK_MONOTONIC`)

To save the output, redirect it to a file:

```bash
./bin/serial_simpson 1000000 > results/my_run.csv
```

## Reproducing the experiments

```bash
make convergence     # same as: make && ./scripts/convergence.sh
```

This runs both rules for n = 2, 4, …, 2^26 and writes `results/convergence.csv`.

TODO:
Det som gir reproduserbarhet er at README oppgir:

hvilke moduler eller apt-pakker som trengs, med versjoner (f.eks. gcc 9.1, mpich 3.2)
make for å bygge
PBS-skriptene du brukte til kjøringene
requirements.txt for plottene


TODO:
plottene lages med python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt