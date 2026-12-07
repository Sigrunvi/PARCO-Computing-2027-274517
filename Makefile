# Makefile for PARCO-Computing-2027

CC      := gcc
CFLAGS  := -O2 -Wall -Wextra -std=gnu11
LDLIBS  := -lm

SRC_DIR := src
BIN_DIR := bin
OBJ_DIR := build

# Felles kode som deles av alle program
COMMON_SRC := $(SRC_DIR)/integrand.c
COMMON_OBJ := $(OBJ_DIR)/integrand.o

# Program som skal bygges
TARGETS := $(BIN_DIR)/serial_trap $(BIN_DIR)/serial_simpson

$(BIN_DIR)/serial_trap: $(OBJ_DIR)/serial_trap.o $(COMMON_OBJ) | $(BIN_DIR)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

$(BIN_DIR)/serial_simpson: $(OBJ_DIR)/serial_simpson.o $(COMMON_OBJ) | $(BIN_DIR)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)


.PHONY: all clean run debug

all: $(TARGETS)

# Samme kildefil, to objektfiler: én med og én uten -DSIMPSON
$(OBJ_DIR)/serial_trap.o: $(SRC_DIR)/serial.c $(SRC_DIR)/integrand.h | $(OBJ_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(OBJ_DIR)/serial_simpson.o: $(SRC_DIR)/serial.c $(SRC_DIR)/integrand.h | $(OBJ_DIR)
	$(CC) $(CFLAGS) -DSIMPSON -c $< -o $@

# Generell regel: .c -> .o (avhenger også av headeren)
$(OBJ_DIR)/%.o: $(SRC_DIR)/%.c $(SRC_DIR)/integrand.h | $(OBJ_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BIN_DIR) $(OBJ_DIR):
	mkdir -p $@

run: $(TARGETS)
	./$(BIN_DIR)/serial_trap 1000
	./$(BIN_DIR)/serial_simpson 1000

debug: CFLAGS := -O0 -g -Wall -Wextra -std=gnu11
debug: clean all

clean:
	rm -rf $(BIN_DIR) $(OBJ_DIR)