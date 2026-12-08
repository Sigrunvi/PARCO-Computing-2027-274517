#!/usr/bin/env bash
# Kjører MPI-versjonene for ulike prosessantall (sterk skalering, fast N),
# med oppvarming + gjentakelser, og lagrer målinger i results/mpi.csv.
#
# Bruk (fra rotmappen i repoet):
#   ./scripts/run_mpi.sh
#   PROCS="1 2 4 8 16 32" REPS=10 ./scripts/run_mpi.sh

set -euo pipefail

N=${N:-100000000}
PROCS=${PROCS:-"1 2 4 8 16 32"}
REPS=${REPS:-5}
OUT=${OUT:-results/mpi.csv}

# Under PBS: bruk nodene jobben fikk tildelt
HOSTS=""
[ -n "${PBS_NODEFILE:-}" ] && HOSTS="-hostfile $PBS_NODEFILE"

make -s mpi
mkdir -p "$(dirname "$OUT")"

META="${OUT%.csv}_meta.txt"
{
  echo "date:     $(date -Iseconds)"
  echo "host:     $(hostname)"
  echo "nodes:    $( [ -n "${PBS_NODEFILE:-}" ] && sort -u "$PBS_NODEFILE" | tr '\n' ' ' || echo local)"
  echo "commit:   $(git rev-parse --short HEAD 2>/dev/null || echo unknown)$(git diff --quiet 2>/dev/null || echo ' (uncommitted changes)')"
  echo "compiler: $(mpicc --version | head -n1)"
  echo "mpi:      $(mpirun --version 2>&1 | head -n1)"
  echo "n:        $N"
  echo "procs:    $PROCS"
  echo "reps:     $REPS (+1 warm-up, not saved)"
} > "$META"

echo "rule,integrand,n,procs,rep,result,rel_error,time_s,tmin_s,tmax_s" > "$OUT"

for p in $PROCS; do
  for rule in trap simpson; do
    bin=./bin/mpi_$rule
    mpirun $HOSTS -np "$p" "$bin" "$N" > /dev/null          # oppvarming
    for rep in $(seq 1 "$REPS"); do
      # mpi skriver: rule,integrand,procs,n,result,rel_error,time_s,tmin_s,tmax_s
      mpirun $HOSTS -np "$p" "$bin" "$N" \
        | awk -F, -v r="$rep" 'BEGIN{OFS=","} {print $1,$2,$4,$3,r,$5,$6,$7,$8,$9}' >> "$OUT"
    done
  done
  echo "  ferdig: procs=$p"
done

echo "Lagret $(($(wc -l < "$OUT") - 1)) målinger i $OUT  (metadata: $META)"