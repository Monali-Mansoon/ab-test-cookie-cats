"""Cookie Cats A/B test: does moving the first gate from level 30 to level 40 change retention?

Usage:
    python scripts/analysis.py                      # reads the cookie_cats table from PostgreSQL
    python scripts/analysis.py --csv data/raw/cookie_cats.csv   # or straight from a CSV file

Prints every result, saves charts to results/ and all numbers to results/summary.json.
Control = gate_30 (the original game). Treatment = gate_40.
All differences are treatment minus control (gate_40 - gate_30), in percentage points (pp).
"""
import argparse
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402
from statsmodels.stats.power import NormalIndPower  # noqa: E402
from statsmodels.stats.proportion import (  # noqa: E402
    confint_proportions_2indep, proportion_effectsize, proportions_ztest)

ALPHA = 0.05
CONTROL, TREATMENT = "gate_30", "gate_40"
N_BOOT = 10_000
RESULTS = "results"
rng = np.random.default_rng(42)
summary = {}


def section(title):
    print(f"\n== {title} ==")


def load(csv_path):
    if csv_path:
        df = pd.read_csv(csv_path)
        for col in ["retention_1", "retention_7"]:
            df[col] = df[col].astype(str).str.lower().map({"true": True, "false": False, "1": True, "0": False})
        return df, None
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL
    password = os.environ.get("PG_PASSWORD")
    if not password:
        sys.exit("PG_PASSWORD is not set (or pass --csv path/to/cookie_cats.csv).")
    engine = create_engine(URL.create("postgresql+psycopg2", username="postgres", password=password,
                                      host="localhost", port=5432, database="abtest"))
    return pd.read_sql("select * from cookie_cats", engine), engine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default=None)
    args = parser.parse_args()
    os.makedirs(RESULTS, exist_ok=True)

    df, engine = load(args.csv)

    # 1. Data quality ---------------------------------------------------------------
    section("1. Data quality")
    print(f"rows: {len(df):,} | unique players: {df.userid.nunique():,}")
    print("missing values:", int(df.isna().sum().sum()))
    print("groups:", sorted(df.version.unique()))
    assert df.userid.is_unique, "duplicate players found: investigate before analysing"
    assert set(df.version) == {CONTROL, TREATMENT}, "unexpected group names"
    max_rounds = int(df.sum_gamerounds.max())
    p999 = float(df.sum_gamerounds.quantile(0.999))
    print(f"game rounds: median {df.sum_gamerounds.median():.0f}, 99.9th pct {p999:.0f}, max {max_rounds:,}")
    summary.update(players=len(df), max_rounds=max_rounds, rounds_p999=p999)

    # 2. Sample ratio mismatch -----------------------------------------------------
    section("2. Sample ratio mismatch (designed split 50/50)")
    counts = df.version.value_counts().reindex([CONTROL, TREATMENT])
    chi2, p_srm = stats.chisquare(counts.values)
    print(counts.to_string())
    print(f"control share {counts[CONTROL] / counts.sum():.2%} | chi-square {chi2:.2f}, p = {p_srm:.4f}")
    print("SRM flag:" , "YES: split is not 50/50; report it as a caveat" if p_srm < 0.01 else "no")
    summary.update(n_control=int(counts[CONTROL]), n_treatment=int(counts[TREATMENT]),
                   srm_chi2=round(chi2, 2), srm_p=round(p_srm, 4))

    # 3. Metrics by group ----------------------------------------------------------
    section("3. Metrics by group")
    g = df.groupby("version").agg(players=("userid", "size"),
                                  retention_1=("retention_1", "mean"),
                                  retention_7=("retention_7", "mean"),
                                  mean_rounds=("sum_gamerounds", "mean"),
                                  median_rounds=("sum_gamerounds", "median")).reindex([CONTROL, TREATMENT])
    print(g.round(4).to_string())
    if engine is not None:  # cross-check: SQL and pandas must agree
        with open(os.path.join("sql", "02_metrics_by_group.sql")) as f:
            sql_metrics = pd.read_sql(f.read(), engine).set_index("version").reindex([CONTROL, TREATMENT])
        assert np.allclose(sql_metrics.retention_7_rate.astype(float), g.retention_7, atol=1e-4)
        print("SQL query 02 matches pandas: OK")

    # 4. Power: what effect could this test detect? --------------------------------
    section("4. Power analysis")
    power = NormalIndPower()
    n_min = int(counts.min())
    h = power.solve_power(nobs1=n_min, alpha=ALPHA, power=0.8, ratio=1)
    base7 = g.loc[CONTROL, "retention_7"]
    # convert Cohen's h back to a drop in percentage points from the control rate
    mde7 = base7 - np.sin(np.arcsin(np.sqrt(base7)) - h / 2) ** 2
    n_for_1pp = power.solve_power(effect_size=abs(proportion_effectsize(base7, base7 - 0.01)),
                                  alpha=ALPHA, power=0.8, ratio=1)
    print(f"with {n_min:,} players per group, 80% power, alpha 0.05:")
    print(f"  smallest detectable change in day-7 retention: {100 * mde7:.2f} pp")
    print(f"  players per group needed to detect a 1 pp drop: {n_for_1pp:,.0f}")
    summary.update(mde_retention_7_pp=round(100 * mde7, 2), n_needed_1pp=int(round(n_for_1pp)))

    # 5. Frequentist tests: two-proportion z-test + 95% CI --------------------------
    section("5. Two-proportion z-tests (gate_40 minus gate_30)")
    tests = {}
    for metric in ["retention_7", "retention_1"]:
        x = df.groupby("version")[metric].sum().reindex([CONTROL, TREATMENT]).values
        n = counts.values
        p_c, p_t = x / n
        z, p = proportions_ztest(count=[x[1], x[0]], nobs=[n[1], n[0]])
        lo, hi = confint_proportions_2indep(x[1], n[1], x[0], n[0], method="wald", compare="diff")
        diff = p_t - p_c
        tests[metric] = dict(control=p_c, treatment=p_t, diff_pp=100 * diff, rel_lift=diff / p_c,
                             z=z, p=p, ci_pp=(100 * lo, 100 * hi))
        print(f"{metric}: {p_c:.2%} -> {p_t:.2%} | diff {100 * diff:+.2f} pp "
              f"(95% CI {100 * lo:+.2f} to {100 * hi:+.2f}) | relative {diff / p_c:+.1%} | z = {z:.2f}, p = {p:.4f}")
    # Holm correction across the two retention metrics
    reject, p_adj, _, _ = multipletests([tests[m]["p"] for m in tests], alpha=ALPHA, method="holm")
    for (m, r), pa in zip(zip(tests, reject), p_adj):
        tests[m]["p_holm"] = pa
        print(f"  {m}: Holm-adjusted p = {pa:.4f} -> {'significant' if r else 'not significant'}")

    # 6. Bootstrap ----------------------------------------------------------------
    section(f"6. Bootstrap ({N_BOOT:,} resamples)")
    boot = {}
    for metric in ["retention_7", "retention_1"]:
        p_c, p_t = tests[metric]["control"], tests[metric]["treatment"]
        # resampling a 0/1 column with replacement = drawing a binomial count
        bc = rng.binomial(counts[CONTROL], p_c, N_BOOT) / counts[CONTROL]
        bt = rng.binomial(counts[TREATMENT], p_t, N_BOOT) / counts[TREATMENT]
        d = 100 * (bt - bc)
        boot[metric] = d
        lo, hi = np.percentile(d, [2.5, 97.5])
        tests[metric]["boot_ci_pp"] = (lo, hi)
        tests[metric]["prob_treatment_worse"] = float((d < 0).mean())
        print(f"{metric}: 95% bootstrap CI {lo:+.2f} to {hi:+.2f} pp | "
              f"share of resamples where gate_40 is worse: {(d < 0).mean():.1%}")

    # 7. Bayesian view ----------------------------------------------------------------
    section("7. Bayesian (Beta-Binomial, flat prior)")
    for metric in ["retention_7", "retention_1"]:
        x = df.groupby("version")[metric].sum().reindex([CONTROL, TREATMENT])
        post_c = rng.beta(1 + x[CONTROL], 1 + counts[CONTROL] - x[CONTROL], 200_000)
        post_t = rng.beta(1 + x[TREATMENT], 1 + counts[TREATMENT] - x[TREATMENT], 200_000)
        prob = float((post_c > post_t).mean())
        loss = float(100 * np.maximum(post_c - post_t, 0).mean())   # expected loss of choosing gate_40
        tests[metric]["prob_control_better"] = prob
        tests[metric]["expected_loss_pp"] = loss
        print(f"{metric}: P(gate_30 has higher retention) = {prob:.1%} | "
              f"expected loss if we ship gate_40 = {loss:.2f} pp")

    # 8. Guardrail: engagement (game rounds) -----------------------------------------
    section("8. Guardrail: game rounds played")
    capped = df.sum_gamerounds.clip(upper=p999)
    rc = capped[df.version == CONTROL].values
    rt = capped[df.version == TREATMENT].values
    u, p_mw = stats.mannwhitneyu(rt, rc, alternative="two-sided")
    means = []
    for _ in range(20):           # 20 x 100 = 2,000 resamples, in chunks to save memory
        means.append(rng.choice(rt, (100, len(rt))).mean(1) - rng.choice(rc, (100, len(rc))).mean(1))
    md = np.concatenate(means)
    lo, hi = np.percentile(md, [2.5, 97.5])
    print(f"mean rounds (capped at 99.9th pct {p999:.0f}): {rc.mean():.1f} vs {rt.mean():.1f} | "
          f"diff {rt.mean() - rc.mean():+.2f} (95% bootstrap CI {lo:+.2f} to {hi:+.2f})")
    print(f"median rounds: {np.median(rc):.0f} vs {np.median(rt):.0f} | Mann-Whitney p = {p_mw:.4f}")
    summary["guardrail_rounds"] = dict(mean_control=round(rc.mean(), 2), mean_treatment=round(rt.mean(), 2),
                                       diff=round(rt.mean() - rc.mean(), 2), ci=(round(lo, 2), round(hi, 2)),
                                       mann_whitney_p=round(p_mw, 4))

    # 9. Decision ------------------------------------------------------------------
    section("9. Decision")
    t7 = tests["retention_7"]
    if t7["p"] < ALPHA and t7["diff_pp"] < 0:
        decision = "Keep the gate at level 30: gate_40 significantly lowers day-7 retention."
    elif t7["p"] < ALPHA and t7["diff_pp"] > 0:
        decision = "Move the gate to level 40: it significantly raises day-7 retention."
    else:
        decision = "No significant difference in day-7 retention: keep the current gate (level 30)."
    print(decision)
    summary["decision"] = decision
    summary["tests"] = {m: {k: (round(v, 6) if isinstance(v, float) else
                                [round(float(a), 4) for a in v] if isinstance(v, tuple) else v)
                            for k, v in t.items()} for m, t in tests.items()}

    # 10. Charts --------------------------------------------------------------------
    charts(g, tests, boot, df, p999)
    with open(os.path.join(RESULTS, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2, default=float)
    print(f"\nCharts and summary.json saved in {RESULTS}/")


def charts(g, tests, boot, df, p999):
    blue, orange = "#2a6fdb", "#e8833a"
    # a) retention by group with 95% CIs
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    for ax, metric, title in zip(axes, ["retention_1", "retention_7"], ["Day-1 retention", "Day-7 retention"]):
        rates, errs = [], []
        for v in [CONTROL, TREATMENT]:
            p = g.loc[v, metric]
            n = g.loc[v, "players"]
            rates.append(100 * p)
            errs.append(100 * 1.96 * np.sqrt(p * (1 - p) / n))
        x = [0, 1]
        for i, (r, e, c) in enumerate(zip(rates, errs, [blue, orange])):
            ax.errorbar(i, r, yerr=e, fmt="o", ms=10, capsize=8, lw=2, color=c)
            ax.text(i + 0.1, r, f"{r:.2f}%", va="center", fontsize=10)
        ax.set_xticks(x, ["gate_30\n(control)", "gate_40\n(treatment)"])
        ax.set_xlim(-0.5, 1.6)
        pval = tests[metric]["p"]
        ax.set_title(f"{title} ({'p < 0.001' if pval < 0.001 else f'p = {pval:.3f}'})")
        ax.set_ylabel("% of players (dot = rate, bar = 95% CI)")
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Retention by group (y-axis zoomed in to show the gap)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "retention_by_group.png"), dpi=150)
    plt.close(fig)

    # b) bootstrap distribution of the difference
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for metric, color, label in [("retention_1", blue, "Day-1"), ("retention_7", orange, "Day-7")]:
        ax.hist(boot[metric], bins=60, alpha=0.6, color=color, label=f"{label} retention")
    ax.axvline(0, color="black", lw=1, ls="--")
    ax.set_xlabel("gate_40 minus gate_30 (percentage points)")
    ax.set_ylabel("bootstrap resamples")
    ax.set_title("Bootstrap distribution of the retention difference")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "bootstrap_difference.png"), dpi=150)
    plt.close(fig)

    # c) game rounds distribution
    fig, ax = plt.subplots(figsize=(8, 3.8))
    bins = np.arange(0, 102, 2)
    for v, color in [(CONTROL, blue), (TREATMENT, orange)]:
        ax.hist(df.loc[df.version == v, "sum_gamerounds"].clip(upper=100), bins=bins, alpha=0.55,
                color=color, label=v, density=True)
    for gate in (30, 40):
        ax.axvline(gate, color="grey", lw=1, ls=":")
        ax.text(gate + 0.5, ax.get_ylim()[1] * 0.9, f"level {gate}", fontsize=8, color="grey")
    ax.set_xlabel("game rounds played in the first 14 days (last bar = 100 or more)")
    ax.set_ylabel("share of players")
    ax.set_title("How much players played, by group")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "game_rounds_distribution.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
