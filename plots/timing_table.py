#!/usr/bin/env python3
"""Tabeller med absolutte kjøretider (median av repetisjonene)
fra results/mpi.csv og results/omp.csv.

Bruk:  python3 plots/timing_table.py results --latex
"""
import sys
from pathlib import Path
import pandas as pd

RULE = {"simpson": "Simpson"}
#RULE = {"trapezoid": "Trapezoid", "simpson": "Simpson"}
FUNC = {"smooth": "f", "heavy": "g"}


def median_table(df, col):
    """Én rad per måling (label), én kolonne per verdi av col (procs/threads).
    Returnerer median-tidene og den største relative spredningen (max-min)/median."""
    g = df.groupby(["label", col])["time_s"]
    med = g.median().unstack(col)
    spread = ((g.max() - g.min()) / g.median()).max()
    return med, spread


def to_latex(table, prefix):
    """Enkel LaTeX-tabell (booktabs) uten ekstra avhengigheter."""
    cols = list(table.columns)
    lines = [r"\begin{tabular}{l" + "r" * len(cols) + "}", r"\toprule",
             " & ".join([""] + [f"${prefix}={c}$" for c in cols]) + r" \\", r"\midrule"]
    for label, row in table.iterrows():
        lines.append(" & ".join([label] + [f"{t:.3g}" for t in row]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def main():
    # 1. Argumenter: hvor ligger CSV-filene, og skal utskriften være LaTeX?
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    resdir = Path(args[0]) if args else Path("results")
    latex = "--latex" in sys.argv

    # 2. Les MPI-tidene. Bruk bare strong scaling hvis filen også har weak.
    mpi = pd.read_csv(resdir / "mpi.csv")
    if "scaling" in mpi.columns:
        mpi = mpi[mpi.scaling == "strong"]
    dist = mpi["dist"] if "dist" in mpi.columns else "block"
    mpi["label"] = mpi.rule.map(RULE) + ", " + mpi.integrand.map(FUNC) + " (" + dist + ")"

    # 3. Les OpenMP-tidene. Hver schedule (static/dynamic/guided) blir en egen rad.
    omp = pd.read_csv(resdir / "omp.csv")
    omp["label"] = omp.rule.map(RULE) + ", " + omp.integrand.map(FUNC) + " (" + omp.schedule + ")"

    # 4. Lag de to tabellene: median tid i sekunder for hver p / hvert trådantall.
    jobs = [("MPI", mpi, "procs", "p"), ("OpenMP", omp, "threads", "t")]
    for name, df, col, prefix in jobs:
        table, spread = median_table(df, col)
        print(f"\n% {name}, n = {df.n.iloc[0]:.0e}: median time [s] over "
              f"{df.rep.nunique()} reps; max spread (max-min)/median = {spread:.0%}")
        print(to_latex(table, prefix) if latex else table.to_string(float_format="%.3g"))


if __name__ == "__main__":
    main()