#!/usr/bin/env bash
# Kjører MPI-versjonene for ulike prosessantall: sterk skalering (fast N)
# og svak skalering (n = N0 * p),
# med oppvarming + gjentakelser, og lagrer målinger i results/mpi.csv.
# Både blokkfordeling (baseline) og syklisk fordeling kjøres; kolonnen
# "dist" (block/cyclic) skiller dem.
#
# Bruk (fra rotmappen i repoet):
#   ./scripts/run_mpi.sh
#   PROCS="1 2 4 8 16 32" REPS=10 N0=10000000 ./scripts/run_mpi.sh
#   DISTS="cyclic" ./scripts/run_mpi.sh      # bare syklisk

set -euo pipefail

COMMIT="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
git diff --quiet HEAD -- . ':(top,exclude)results' 2>/dev/null || COMMIT="$COMMIT (uncommitted changes)"

N=${N:-100000000}          # strong: fast n
N0=${N0:-10000000}         # weak: n per prosess (partall for Simpson)
PROCS=${PROCS:-"1 2 4 8 16 32"}
REPS=${REPS:-5}
DISTS=${DISTS:-"block cyclic"}
OUT=${OUT:-results/mpi.csv}
RANKS="${OUT%.csv}_ranks.csv"
MPI_BIND=${MPI_BIND:-"-bind-to core"}   # pin one rank per core (MPICH/Hydra)
export OMP_NUM_THREADS=1                # pure MPI: no extra threads per rank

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
  echo "n:        strong=$N  weak=$N0*p"
  echo "procs:    $PROCS"
  echo "dists:    $DISTS"
  echo "reps:     $REPS (+1 warm-up, not saved)"
  echo "binding:  $MPI_BIND"
  echo "cflags:   $(make -n -B bin/mpi_trap 2>/dev/null | grep -m1 -- "-o bin")"
  echo "modules:  ${LOADEDMODULES:-none}"
  echo "job:      ${PBS_JOBID:-none}"
} > "$META"

echo "scaling,rule,integrand,n,procs,rep,result,rel_error,time_s,tmin_s,tmax_s,dist" > "$OUT"
echo "rule,integrand,n,procs,rep,rank,t_comp,t_reduce,dist" > "$RANKS"

run() {   # $1=scaling $2=procs $3=n
  local scaling=$1 p=$2 n=$3
  for dist in $DISTS; do
  for rule in simpson; do
  #for rule in trap simpson; do
    bin=./bin/mpi_$rule
    [ "$dist" = cyclic ] && bin=./bin/mpi_${rule}_cyclic
    mpirun $HOSTS $MPI_BIND -np "$p" "$bin" "$n" > /dev/null          # oppvarming
    for rep in $(seq 1 "$REPS"); do
      # mpi skriver: rule,integrand,procs,n,result,rel_error,time_s,tmin_s,tmax_s
      # pluss per-rank linjer: R,rule,integrand,n,procs,rank,t_comp,t_reduce
      mpirun $HOSTS $MPI_BIND -np "$p" "$bin" "$n" \
        | awk -F, -v s="$scaling" -v r="$rep" -v d="$dist" -v rf="$RANKS" 'BEGIN{OFS=","}
            $1=="R" { if (s=="strong") print $2,$3,$4,$5,r,$6,$7,$8,d >> rf; next }
                    { print s,$1,$2,$4,$3,r,$5,$6,$7,$8,$9,d }' >> "$OUT"
    done
  done
  done
}

for p in $PROCS; do
  run strong "$p" "$N"
  run weak   "$p" "$((N0 * p))"
  echo "  ferdig: procs=$p"
done

echo "Lagret $(($(wc -l < "$OUT") - 1)) målinger i $OUT og $(($(wc -l < "$RANKS") - 1)) i $RANKS  (metadata: $META)"
