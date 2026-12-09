# Makefile for PARCO-Computing-2027

CC     := gcc
CFLAGS := -O2 -Wall -std=gnu11
LDLIBS := -lm

all: bin/serial_trap bin/serial_simpson bin/omp_trap bin/omp_simpson

bin/serial_trap: src/serial.c src/integrand.c | bin
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

bin/serial_simpson: src/serial.c src/integrand.c | bin
	$(CC) $(CFLAGS) -DSIMPSON $^ -o $@ $(LDLIBS)

bin/omp_trap: src/omp.c src/integrand.c | bin
	$(CC) $(CFLAGS) -fopenmp $^ -o $@ $(LDLIBS)

bin/omp_simpson: src/omp.c src/integrand.c | bin
	$(CC) $(CFLAGS) -fopenmp -DSIMPSON $^ -o $@ $(LDLIBS)

# MPI (bygges separat: make mpi)
MPICC := mpicc

mpi: bin/mpi_trap bin/mpi_simpson bin/mpi_trap_cyclic bin/mpi_simpson_cyclic

bin/mpi_trap: src/mpi.c src/integrand.c | bin
	$(MPICC) $(CFLAGS) $^ -o $@ $(LDLIBS)

bin/mpi_simpson: src/mpi.c src/integrand.c | bin
	$(MPICC) $(CFLAGS) -DSIMPSON $^ -o $@ $(LDLIBS)

# Syklisk fordeling: rank r tar punktene r, r+P, r+2P, ...
bin/mpi_trap_cyclic: src/mpi.c src/integrand.c | bin
	$(MPICC) $(CFLAGS) -DCYCLIC $^ -o $@ $(LDLIBS)

bin/mpi_simpson_cyclic: src/mpi.c src/integrand.c | bin
	$(MPICC) $(CFLAGS) -DCYCLIC -DSIMPSON $^ -o $@ $(LDLIBS)

bin:
	mkdir -p bin

clean:
	rm -rf bin

.PHONY: all mpi clean
