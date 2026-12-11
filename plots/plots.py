#!/usr/bin/env python3
"""
Lager alle figurene til rapporten fra CSV-filene i results/.

Bruk (fra rotmappen i repoet):
    python3 plots/plots.py                 # leser results/, skriver figures/
    python3 plots/plots.py --results R --out F

Hver figur lages bare hvis CSV-filen den trenger finnes, så skriptet kan
kjøres allerede nå (bare serial.csv) og igjen når OpenMP/MPI-målingene er klare.

Forventede CSV-filer (header i første linje):
  serial.csv       rule,integrand,n,rep,result,rel_error,time_s
  omp.csv          scaling,rule,integrand,n,threads,schedule,chunk,rep,result,rel_error,time_s
  omp_threads.csv  scaling,rule,integrand,n,threads,schedule,chunk,rep,tid,time_s
  mpi.csv          scaling,rule,integrand,n,procs,rep,result,rel_error,time_s,...,dist
  mpi_ranks.csv    rule,integrand,n,procs,rep,rank,t_comp,t_reduce,dist
  (dist = block/cyclic; eldre filer uten dist-kolonne regnes som block)

Figurene lagres både som PDF (til LaTeX) og PNG (til forhåndsvisning).
"""
import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

# ---------------------------------------------------------------- stil ------
# Fast fargerekkefølge: samme serie har alltid samme farge i alle figurer.
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
GREY, INK, INK2 = "#9c9c9c", "#1f1f1f", "#6b6b6b"
SCHED_COLOR = {"static": BLUE, "dynamic": ORANGE, "guided": AQUA}
RULE_COLOR = {"trapezoid": BLUE, "simpson": ORANGE}
INTEGRAND_LABEL = {"smooth": "f(x) = exp(x) (uniform cost)",
                   "heavy": "g(x) = Taylor exp (increasing cost)"}

COL_W = 3.5       # én IEEE-spalte i tommer
FULL_W = 7.16     # hele sidebredden

plt.rcParams.update({
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
    "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
    "lines.linewidth": 1.5, "lines.markersize": 4.5,
    "legend.frameon": False, "savefig.bbox": "tight", "savefig.dpi": 300,
})


def save(fig, out, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out, f"{name}.{ext}"))
    plt.close(fig)
    print(f"  laget {name}.pdf/.png")


def load(results, name):
    path = os.path.join(results, name)
    if not os.path.exists(path):
        print(f"  hopper over figurer som trenger {name} (finnes ikke)")
        return None
    return pd.read_csv(path)


def with_dist(df):
    """Eldre MPI-filer mangler dist-kolonnen: de er blokkfordeling."""
    if "dist" not in df.columns:
        df = df.assign(dist="block")
    return df


def omp_scaling(df, scaling):
    """Velg strong/weak; eldre OpenMP-filer uten scaling-kolonne er strong."""
    if "scaling" not in df.columns:
        return df if scaling == "strong" else df.iloc[0:0]
    return df[df.scaling == scaling]


def chunk_label(c):
    """chunk = 0 betyr OpenMP sin standard chunk-størrelse."""
    return "default chunk" if int(c) == 0 else f"chunk {int(c)}"


def p90(x):
    return np.percentile(x, 90)


def summarize(df, keys):
    """Median og 90-persentil av tiden for hver konfigurasjon."""
    return (df.groupby(keys)["time_s"]
              .agg(median="median", p90=p90).reset_index())


def pow2_axis(ax, values):
    ax.set_xscale("log", base=2)
    ax.set_xticks(sorted(values))
    ax.set_xticklabels([str(v) for v in sorted(values)])
    ax.minorticks_off()


# ------------------------------------------------ Fig 1: konvergens ---------
def fig_convergence(results, out):
    df = load(results, "serial.csv")
    if df is None:
        return
    d = df[df.integrand == "smooth"].groupby(["rule", "n"])["rel_error"].first()
    fig, ax = plt.subplots(figsize=(COL_W, 2.4))
    for rule, label in (("trapezoid", "Trapezoid"), ("simpson", "Simpson")):
        s = d.loc[rule]
        ax.loglog(s.index, s.values, "o-", color=RULE_COLOR[rule], label=label)
    # referansehelninger O(h^2) og O(h^4), forankret i første punkt
    n_ref = np.array([d.loc["trapezoid"].index.min(), 1e5])
    for rule, order, txt in (("trapezoid", 2, r"$\propto n^{-2}$"),
                             ("simpson", 4, r"$\propto n^{-4}$")):
        e0 = d.loc[rule].iloc[0]
        nr = n_ref if order == 2 else np.array([n_ref[0], 3e3])
        ax.loglog(nr, e0 * (nr / nr[0]) ** (-order), "--", color=GREY, lw=1)
        ax.annotate(txt, (nr[-1], e0 * (nr[-1] / nr[0]) ** (-order)),
                    color=INK2, fontsize=7, xytext=(3, 0),
                    textcoords="offset points", va="center")
    ax.axhline(np.finfo(float).eps, color=GREY, lw=0.8, ls=":")
    ax.annotate("machine epsilon", (d.index.get_level_values(1).min(),
                np.finfo(float).eps), color=INK2, fontsize=7,
                xytext=(0, 3), textcoords="offset points")
    ax.set_xlabel("Number of subintervals n")
    ax.set_ylabel("Relative error")
    ax.legend(loc="upper right")
    save(fig, out, "fig1_convergence")


# ------------------------------------------- Fig 2: kostprofil for g -------
def taylor_terms(x):
    """Antall ledd g(x) bruker - samme løkke som src/integrand.c."""
    term, s, k = 1.0, 1.0, 1
    while term > 1e-17 * s:
        term *= x / k
        s += term
        k += 1
    return k - 1


def fig_cost_profile(out, a=0.0, b=20.0):
    x = np.linspace(a, b, 400)
    terms = [taylor_terms(v) for v in x]
    fig, ax = plt.subplots(figsize=(COL_W, 1.8))
    ax.plot(x, terms, color=ORANGE, label="g(x)")
    ax.axhline(1, color=BLUE, label="f(x) = exp(x): constant cost")
    # skraver hva siste av 4 blokker (static / MPI-blokk) får
    ax.axvspan(a + 0.75 * (b - a), b, color=GREY, alpha=0.15, lw=0)
    # ax.annotate("block of last\nthread/rank (p = 4)", (a + 0.875 * (b - a), 3),
    #            ha="center", fontsize=7, color=INK2)
    ax.set_xlabel("x")
    ax.set_ylabel("Taylor terms per call")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left")
    save(fig, out, "fig2_cost_profile")


# --------------------------------- Fig 3: OpenMP strong scaling ------------
def fig_omp_scaling(results, out, rule="trapezoid"):
    df = load(results, "omp.csv")
    if df is None:
        return
    df = omp_scaling(df, "strong")
    df = df[df.rule == rule]
    # beste chunk per schedule (eller ta med chunk i nøkkelen om du vil vise alle)
    s = summarize(df, ["integrand", "schedule", "chunk", "threads"])
    t1 = s[s.threads == 1].set_index(["integrand", "schedule", "chunk"])["median"]
    s["speedup"] = s.apply(lambda r: t1[(r.integrand, r.schedule, r.chunk)]
                           / r["median"], axis=1)
    best = (s.groupby(["integrand", "schedule", "chunk"])["speedup"].max()
             .reset_index().sort_values("speedup")
             .groupby(["integrand", "schedule"]).tail(1))
    s = s.merge(best[["integrand", "schedule", "chunk"]])

    threads = sorted(s.threads.unique())
    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 2.3), sharey=True)
    for ax, integrand in zip(axes, ["smooth", "heavy"]):
        ax.plot(threads, threads, "--", color=GREY, lw=1, label="Ideal")
        si = s[s.integrand == integrand]
        for sched in [x for x in SCHED_COLOR if x in set(si.schedule)]:
            g = si[si.schedule == sched].sort_values("threads")
            ax.plot(g.threads, g.speedup, "o-", color=SCHED_COLOR[sched],
                    label=f"{sched}, {chunk_label(g.chunk.iloc[0])}")
        ax.set_title(INTEGRAND_LABEL[integrand], loc="left")
        ax.set_xlabel("Number of threads")
        pow2_axis(ax, threads)
        ax.set_yscale("log", base=2)
        ax.set_yticks(threads)
        ax.set_yticklabels([str(v) for v in threads])
        ax.legend(loc="upper left")
    axes[0].set_ylabel(r"Speedup $T_1 / T_p$")
    save(fig, out, f"fig3_omp_speedup_{rule}")


# ------------------------------- Fig 4: tid per tråd (lastbalanse) ---------
def fig_omp_per_thread(results, out, threads=None, integrand="heavy",
                       rule="trapezoid"):
    df = load(results, "omp_threads.csv")
    if df is None:
        return
    df = omp_scaling(df, "strong")
    df = df[(df.integrand == integrand) & (df.rule == rule)]
    threads = threads or df.threads.max()
    df = df[df.threads == threads]
    scheds = [x for x in ("static", "dynamic", "guided")
              if x in df.schedule.unique()]
    fig, axes = plt.subplots(1, len(scheds), figsize=(FULL_W, 1.9),
                             sharey=True)
    axes = np.atleast_1d(axes)
    for ax, sched in zip(axes, scheds):
        d = df[df.schedule == sched]
        chunk = d.chunk.min()
        d = d[d.chunk == chunk].groupby("tid")["time_s"].median()
        ax.bar(d.index, d.values, width=0.75, color=SCHED_COLOR[sched])
        imb = d.max() / d.mean()
        ax.axhline(d.mean(), color=INK2, lw=0.8, ls="--")
        ax.set_title(f"{sched}, {chunk_label(chunk)}\nmax/mean = {imb:.2f}",
                     loc="left")
        ax.set_xlabel("Thread ID")
        ax.set_xticks(d.index)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Time in loop (s)")
    save(fig, out, f"fig4_omp_per_thread_{integrand}")


# ------------------------------- Fig 8: OpenMP weak scaling ---------------
def fig_omp_weak(results, out, rule="trapezoid", schedule="static"):
    """Samme oppsett som fig 5 (MPI): (a) strong og (b) weak effektivitet."""
    df = load(results, "omp.csv")
    if df is None:
        return
    if "scaling" not in df.columns:
        df = df.assign(scaling="strong")
    df = df[(df.rule == rule) & (df.schedule == schedule)]
    if df.empty:
        print("  hopper over fig8 (ingen data for valgt rule/schedule)")
        return
    chunk = df.chunk.min()
    df = df[df.chunk == chunk]
    s = summarize(df, ["scaling", "integrand", "threads"])
    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 2.3))

    # (a) strong scaling: effektivitet = T1 / (p * Tp)
    ax = axes[0]
    st = s[s.scaling == "strong"]
    for integrand, color in (("smooth", BLUE), ("heavy", ORANGE)):
        g = st[st.integrand == integrand].sort_values("threads")
        if g.empty:
            continue
        t1 = g[g.threads == 1]["median"].iloc[0]
        ax.plot(g.threads, t1 / (g.threads * g["median"]), "o-", color=color,
                label=INTEGRAND_LABEL[integrand])
    ax.set_title("(a) Strong scaling, fixed n", loc="left")
    ax.set_ylabel(r"Efficiency $T_1 / (p\,T_p)$")

    # (b) weak scaling: effektivitet = T1 / Tp når n = n0 * p
    ax = axes[1]
    wk = s[s.scaling == "weak"]
    for integrand, color in (("smooth", BLUE), ("heavy", ORANGE)):
        g = wk[wk.integrand == integrand].sort_values("threads")
        if g.empty:
            continue
        t1 = g[g.threads == 1]["median"].iloc[0]
        ax.plot(g.threads, t1 / g["median"], "o-", color=color,
                label=INTEGRAND_LABEL[integrand])
    ax.set_title(r"(b) Weak scaling, $n = n_0 \cdot p$", loc="left")
    ax.set_ylabel(r"Efficiency $T_1 / T_p$")

    threads = sorted(s.threads.unique())
    for ax in axes:
        ax.axhline(1, color=GREY, lw=1, ls="--")
        ax.set_ylim(0, 1.15)
        ax.set_xlabel(f"Number of OpenMP threads p ({schedule}, "
                      f"{chunk_label(chunk)})")
        pow2_axis(ax, threads)
        ax.legend(loc="lower left")
    save(fig, out, f"fig8_omp_scaling_{rule}")


# ---------------------------- Fig 5: MPI strong + weak scaling -------------
def fig_mpi_scaling(results, out, rule="trapezoid"):
    df = load(results, "mpi.csv")
    if df is None:
        return
    df = with_dist(df)
    df = df[(df.rule == rule) & (df.dist == "block")]   # baseline
    s = summarize(df, ["scaling", "integrand", "procs"])
    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 2.3))

    # (a) strong scaling: effektivitet = T1 / (p * Tp)
    ax = axes[0]
    st = s[s.scaling == "strong"]
    for integrand, color in (("smooth", BLUE), ("heavy", ORANGE)):
        g = st[st.integrand == integrand].sort_values("procs")
        if g.empty:
            continue
        t1 = g[g.procs == 1]["median"].iloc[0]
        eff = t1 / (g.procs * g["median"])
        ax.plot(g.procs, eff, "o-", color=color,
                label=INTEGRAND_LABEL[integrand])
    ax.set_title("(a) Strong scaling, fixed n", loc="left")
    ax.set_ylabel(r"Efficiency $T_1 / (p\,T_p)$")

    # (b) weak scaling: effektivitet = T1 / Tp når n = n0 * p
    ax = axes[1]
    wk = s[s.scaling == "weak"]
    for integrand, color in (("smooth", BLUE), ("heavy", ORANGE)):
        g = wk[wk.integrand == integrand].sort_values("procs")
        if g.empty:
            continue
        t1 = g[g.procs == 1]["median"].iloc[0]
        ax.plot(g.procs, t1 / g["median"], "o-", color=color,
                label=INTEGRAND_LABEL[integrand])
    ax.set_title(r"(b) Weak scaling, $n = n_0 \cdot p$", loc="left")
    ax.set_ylabel(r"Efficiency $T_1 / T_p$")

    procs = sorted(s.procs.unique())
    for ax in axes:
        ax.axhline(1, color=GREY, lw=1, ls="--")
        ax.set_ylim(0, 1.15)
        ax.set_xlabel("Number of MPI processes p")
        pow2_axis(ax, procs)
        ax.legend(loc="lower left")
    save(fig, out, f"fig5_mpi_scaling_{rule}")


# ------------------------- Fig 6: MPI tidsfordeling (hvorfor) --------------
def fig_mpi_breakdown(results, out, integrand="heavy", rule="trapezoid"):
    df = load(results, "mpi_ranks.csv")
    if df is None:
        return
    df = with_dist(df)
    df = df[(df.integrand == integrand) & (df.rule == rule) & (df.dist == "block")]
    # per (p, rep): snitt-beregning, ventetid pga ubalanse, og reduksjon
    per_rep = df.groupby(["procs", "rep"]).agg(
        comp_mean=("t_comp", "mean"), comp_max=("t_comp", "max"),
        reduce=("t_reduce", "min")).reset_index()
    # min(t_reduce) ≈ selve reduksjonen; resten av ventingen er ubalanse
    per_rep["imbalance"] = per_rep.comp_max - per_rep.comp_mean
    m = per_rep.groupby("procs")[["comp_mean", "imbalance", "reduce"]].median()
    total = m.sum(axis=1)
    frac = m.div(total, axis=0) * 100

    fig, ax = plt.subplots(figsize=(COL_W, 2.2))
    x = np.arange(len(frac))
    bottom = np.zeros(len(frac))
    parts = (("comp_mean", "Compute (mean)", BLUE),
             ("imbalance", "Wait (imbalance)", ORANGE),
             ("reduce", "MPI_Reduce", AQUA))
    for col, label, color in parts:
        ax.bar(x, frac[col], bottom=bottom, width=0.7, color=color,
               label=label, edgecolor="white", linewidth=1)
        bottom += frac[col].values
    ax.set_xticks(x)
    ax.set_xticklabels(frac.index)
    ax.set_xlabel("Number of MPI processes p")
    ax.set_ylabel("Share of runtime (%)")
    ax.set_ylim(0, 100)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=3)
    save(fig, out, f"fig6_mpi_breakdown_{integrand}")


# ----------------------- Fig 7: MPI blokk vs syklisk fordeling -------------
def fig_mpi_dist(results, out, rule="trapezoid"):
    df = load(results, "mpi.csv")
    if df is None:
        return
    df = with_dist(df)
    df = df[(df.rule == rule) & (df.scaling == "strong")]
    if df.dist.nunique() < 2:
        print("  hopper over fig7 (trenger både block og cyclic i mpi.csv)")
        return
    s = summarize(df, ["dist", "integrand", "procs"])
    fig, ax = plt.subplots(figsize=(COL_W, 2.3))
    for dist, color in (("block", BLUE), ("cyclic", ORANGE)):
        for integrand, ls in (("heavy", "-"), ("smooth", "--")):
            g = s[(s.dist == dist) & (s.integrand == integrand)].sort_values("procs")
            if g.empty or (g.procs == 1).sum() == 0:
                continue
            t1 = g[g.procs == 1]["median"].iloc[0]
            ax.plot(g.procs, t1 / (g.procs * g["median"]), "o", ls=ls,
                    color=color, label=f"{dist}, {integrand}")
    ax.axhline(1, color=GREY, lw=1, ls="--")
    ax.set_ylim(0, 1.15)
    ax.set_xlabel("Number of MPI processes p")
    ax.set_ylabel(r"Efficiency $T_1 / (p\,T_p)$")
    pow2_axis(ax, sorted(s.procs.unique()))
    ax.legend(loc="lower left")
    save(fig, out, f"fig7_mpi_block_vs_cyclic_{rule}")

# ------------------ Fig 9: metning ved liten n (strong scaling) -------------
def _small_runs(results, kind, col):
    """Strong-scaling-data for f (smooth, trapes) for alle n: results/small/
    <kind>_n*.csv pluss hovedkjøringen med n = 1e8 (results/<kind>.csv)."""
    import glob
    frames = [pd.read_csv(f) for f in
              sorted(glob.glob(os.path.join(results, "small", f"{kind}_n*.csv")))]
    main = os.path.join(results, f"{kind}.csv")
    if os.path.exists(main):
        frames.append(pd.read_csv(main))
    if not frames:
        return None
    df = pd.concat(frames, ignore_index=True)
    if "scaling" in df.columns:
        df = df[df.scaling == "strong"]
    if kind == "omp":
        df = df[df.schedule == "static"]
    else:
        df = with_dist(df)
        df = df[df.dist == "block"]
    df = df[(df.rule == "trapezoid") & (df.integrand == "smooth")]
    return df.groupby(["n", col])["time_s"].agg(["median", "min", "max"]).reset_index()


def fig_small_n(results, out):
    """Efficiency mot p for flere n. Søylene: min-max over repetisjonene."""
    panels = [("omp", "threads", "Number of threads p", "(a) OpenMP, static"),
              ("mpi", "procs", "Number of MPI processes p", "(b) MPI, block")]
    data = [(_small_runs(results, k, c), c, xl, t) for k, c, xl, t in panels]
    data = [d for d in data if d[0] is not None and d[0].n.nunique() > 1]
    if not data:
        print("  hopper over fig9 (trenger results/small/*.csv)")
        return
    markers = ["o", "s", "^", "D", "v", "P"]
    colors = [BLUE, ORANGE, AQUA, YELLOW, INK2, INK]
    fig, axes = plt.subplots(1, len(data), figsize=(FULL_W if len(data) > 1 else COL_W, 2.3),
                             squeeze=False)
    for ax, (s, col, xlabel, title) in zip(axes[0], data):
        for i, n in enumerate(sorted(s.n.unique())):
            g = s[s.n == n].sort_values(col)
            if (g[col] == 1).sum() == 0:
                continue
            t1 = g[g[col] == 1]["median"].iloc[0]
            p = g[col].values
            eff = t1 / (p * g["median"].values)
            lo = eff - t1 / (p * g["max"].values)     # tregeste kjøring
            hi = t1 / (p * g["min"].values) - eff     # raskeste kjøring
            ax.errorbar(p, eff, yerr=[lo, hi], marker=markers[i % 6],
                        color=colors[i % 6], capsize=2, lw=1.2,
                        label=rf"$n = 10^{{{int(round(np.log10(n)))}}}$")
        ax.axhline(1, color=GREY, lw=1, ls="--", label="Ideal")
        ax.set_ylim(0, 1.15)
        ax.set_xlabel(xlabel)
        ax.set_title(title + r", $f(x)=e^x$, strong scaling", loc="left")
        pow2_axis(ax, sorted(s[col].unique()))
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=6)
    axes[0][0].set_ylabel(r"Efficiency $T_1 / (p\,T_p)$")
    save(fig, out, "fig9_small_n_saturation")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="figures")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    fig_convergence(args.results, args.out)
    fig_cost_profile(args.out)
    # fig_omp_scaling(args.results, args.out)
    fig_omp_per_thread(args.results, args.out, rule="simpson")
    # fig_mpi_scaling(args.results, args.out)
    fig_mpi_breakdown(args.results, args.out, rule="simpson")
    fig_mpi_dist(args.results, args.out, rule="simpson")
    fig_omp_scaling(args.results, args.out, rule="simpson")
    fig_mpi_scaling(args.results, args.out, rule="simpson")
    # fig_omp_weak(args.results, args.out)
    fig_omp_weak(args.results, args.out, rule="simpson")
    fig_small_n(args.results, args.out)

if __name__ == "__main__":
    main()