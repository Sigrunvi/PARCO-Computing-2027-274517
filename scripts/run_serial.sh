#!/usr/bin/env bash
# Kjører den serielle versjonen for mange N, med oppvarming + gjentakelser,
# og lagrer alle målinger i results/serial.csv.
#
# Bruk (fra rotmappen i repoet):
#   ./scripts/run_serial.sh            # standard: N opp til 1e8, 5 gjentakelser
#   REPS=10 MAX_N=10000000 ./scripts/run_serial.sh

set -euo pipefail

COMMIT="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
git diff --quiet HEAD -- . ':(top,exclude)results' 2>/dev/null || COMMIT="$COMMIT (uncommitted changes)"

REPS=${REPS:-5}              # antall målinger per N (etter oppvarming)
MAX_N=${MAX_N:-100000000}    # største N
OUT=${OUT:-results/serial.csv}

make -s all
mkdir -p "$(dirname "$OUT")"

# Metadata, så resultatene kan reproduseres
META="${OUT%.csv}_meta.txt"
{
  echo "date:     $(date -Iseconds)"
  echo "host:     $(hostname)"
  echo "commit:   $(git rev-parse --short HEAD 2>/dev/null || echo unknown)$(git diff --quiet 2>/dev/null || echo ' (uncommitted changes)')"
  echo "compiler: $(gcc --version | head -n1)"
  echo "cpu:      $(lscpu 2>/dev/null | grep 'Model name' | sed 's/Model name:[[:space:]]*//' || sysctl -n machdep.cpu.brand_string 2>/dev/null || echo unknown)"
  echo "reps:     $REPS (+1 warm-up, not saved)"
} > "$META"

echo "rule,integrand,n,rep,result,rel_error,time_s" > "$OUT"

# N-verdier i 1-2-5-rekkefølge: 10, 20, 50, 100, 200, 500, ...
for exp in $(seq 1 9); do
  for m in 1 2 5; do
    n=$(( m * 10**exp ))
    (( n > MAX_N )) && break 2
    for rule in trap simpson; do
      bin=./bin/serial_$rule
      "$bin" "$n" > /dev/null                      # oppvarming
      for rep in $(seq 1 "$REPS"); do
        # serial skriver: rule,integrand,n,result,rel_error,time_s
        "$bin" "$n" | awk -F, -v r="$rep" 'BEGIN{OFS=","} {print $1,$2,$3,r,$4,$5,$6}' >> "$OUT"
      done
    done
    echo "  ferdig: n=$n"
  done
done

echo "Lagret $(($(wc -l < "$OUT") - 1)) målinger i $OUT  (metadata: $META)"