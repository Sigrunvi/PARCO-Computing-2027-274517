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

bin:
	mkdir -p bin

clean:
	rm -rf bin

.PHONY: all clean
