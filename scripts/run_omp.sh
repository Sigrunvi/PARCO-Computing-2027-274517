#!/usr/bin/env bash
# Kjører OpenMP-versjonene for ulike trådantall og schedules: sterk skalering
# (fast N) og svak skalering (n = N0 * p), med oppvarming + gjentakelser,
# og lagrer alle målinger i results/omp.csv (kolonnen "scaling" skiller dem).
#
# Bruk (fra rotmappen i repoet):
#   ./scripts/run_omp.sh                       # standard: N=1e8, 1-8 tråder, 5 gjentakelser
#   THREADS="1 2 4 8 16 32" REPS=10 ./scripts/run_omp.sh

set -euo pipefail

COMMIT="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
git diff --quiet HEAD -- . ':(top,exclude)results' 2>/dev/null || COMMIT="$COMMIT (uncommitted changes)"

N=${N:-100000000}                                      # fast N (sterk skalering)
N0=${N0:-10000000}                                     # svak: n per tråd (partall for Simpson)
SCALINGS=${SCALINGS:-"strong weak"}
THREADS=${THREADS:-"1 2 4 8 16"}                       # trådantall
SCHEDULES=${SCHEDULES:-"static dynamic,1000 guided"}   # OMP_SCHEDULE-verdier
REPS=${REPS:-5}                                        # antall målinger (etter oppvarming)
OUT=${OUT:-results/omp.csv}
TOUT=${TOUT:-results/omp_threads.csv}                # tid per tråd
export OMP_PROC_BIND=${OMP_PROC_BIND:-close}
export OMP_PLACES=${OMP_PLACES:-cores}

make -s all
mkdir -p "$(dirname "$OUT")"

# Metadata, så resultatene kan reproduseres
META="${OUT%.csv}_meta.txt"
{
  echo "date:      $(date -Iseconds)"
  echo "host:      $(hostname)"
  echo "commit:    $(git rev-parse --short HEAD 2>/dev/null || echo unknown)$(git diff --quiet 2>/dev/null || echo ' (uncommitted changes)')"
  echo "compiler:  $(gcc --version | head -n1)"
  echo "cpu:       $(lscpu 2>/dev/null | grep 'Model name' | sed 's/Model name:[[:space:]]*//' || sysctl -n machdep.cpu.brand_string 2>/dev/null || echo unknown)"
  echo "cores:     $(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo unknown)"
  echo "n:         strong=$N  weak=$N0*p"
  echo "scalings:  $SCALINGS"
  echo "threads:   $THREADS"
  echo "schedules: $SCHEDULES"
  echo "reps:      $REPS (+1 warm-up, not saved)"
  echo "omp_proc_bind: $OMP_PROC_BIND"
  echo "omp_places:    $OMP_PLACES"
  echo "cflags:    $(make -n -B bin/omp_trap 2>/dev/null | grep -m1 -- "-o bin")"
  echo "modules:   ${LOADEDMODULES:-none}"
  echo "job:       ${PBS_JOBID:-none}"
} > "$META"

echo "scaling,rule,integrand,n,threads,schedule,chunk,rep,result,rel_error,time_s,tmin_s,tmax_s" > "$OUT"
echo "scaling,rule,integrand,n,threads,schedule,chunk,rep,tid,time_s" > "$TOUT"

for scaling in $SCALINGS; do
for s in $SCHEDULES; do
  for p in $THREADS; do
    n=$N; [ "$scaling" = weak ] && n=$((N0 * p))
    for rule in simpson; do
    #for rule in trap simpson; do
      bin=./bin/omp_$rule
      export OMP_NUM_THREADS="$p" OMP_SCHEDULE="$s"
      sched=${s%%,*}; chunk=${s#*,}; [ "$chunk" = "$s" ] && chunk=0
      "$bin" "$n" > /dev/null 2>&1                         # oppvarming
      for rep in $(seq 1 "$REPS"); do
        # omp skriver: rule,integrand,threads,n,result,rel_error,time_s,tmin_s,tmax_s
        # stderr: rule,integrand,threads,n,tid,time_s  -> omp_threads.csv
        "$bin" "$n" 2> >(awk -F, -v sc="$scaling" -v s="$sched" -v c="$chunk" -v r="$rep" 'BEGIN{OFS=","} {print sc,$1,$2,$4,$3,s,c,r,$5,$6}' >> "$TOUT") \
          | awk -F, -v sc="$scaling" -v s="$sched" -v c="$chunk" -v r="$rep" 'BEGIN{OFS=","} {print sc,$1,$2,$4,$3,s,c,r,$5,$6,$7,$8,$9}' >> "$OUT"
      done
    done
    echo "  ferdig: $scaling schedule=$s threads=$p"
  done
done
done

echo "Lagret $(($(wc -l < "$OUT") - 1)) målinger i $OUT  (metadata: $META, per tråd: $TOUT)"