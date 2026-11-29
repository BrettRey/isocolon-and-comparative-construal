#!/usr/bin/env python3
"""Plot the saved synthetic Jev fits without reading corpus codes or rerunning Stan."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter


HERE = Path(__file__).resolve().parent
STAGES = ("control", "main", "mismatch", "transport")
DESIGNS = ("D1", "D2", "D3", "D4")
DESIGN_LABELS = {
    "D1": "200 pairs",
    "D2": "+ Jev extension",
    "D3": "+ antithesis\nrewrites",
    "D4": "+ both sets\nof rewrites",
}
COLOR = {"D1": "#57697C", "D2": "#0072B2", "D3": "#00836A", "D4": "#B84700"}
MODES = ("eqpool", "freepool", "dep0.2pool", "dep-0.2pool")
MODE_LABELS = {
    "eqpool": "Equal slopes", "freepool": "Separate slopes",
    "dep0.2pool": "Originals +0.2", "dep-0.2pool": "Originals −0.2",
}
MODE_COLOR = dict(zip(MODES, (COLOR["D2"], COLOR["D3"], "#805790", COLOR["D4"])))
WORLDS = {
    "J2": "Form response differs by group",
    "J3": "Jev accuracy differs by group",
    "J4": "Weaker form response to edits",
    "J5": "True β differs by group",
    "J6": "Form affects Q4 only for oppositions",
    "J1weak": "Weak antonym separation",
    "J1strong": "Strong antonym separation",
}
INK = "#192B3B"
MUTED = "#495E71"
GRID = "#DFE6ED"


def read_draws():
    frames = [pd.read_csv(HERE / "results" / f"formtest_jev_{stage}_draws.tsv", sep="\t")
              for stage in STAGES]
    draws = pd.concat(frames, ignore_index=True)
    keys = ["stage", "world", "beta", "design", "mode", "draw"]
    expected = dict(zip(STAGES, (200, 320, 420, 180)))
    if draws.groupby("stage").size().to_dict() != expected or draws.duplicated(keys).any():
        raise ValueError("Unexpected simulation grid")
    required = ["beta_est", "beta_sd", "beta_lo50", "beta_hi50", "beta_lo95", "beta_hi95"]
    if not np.isfinite(draws[required]).all().all() or (draws.beta_sd <= 0).any():
        raise ValueError("Missing or invalid fit summaries")
    draws["truth"] = draws.beta.where(draws.world.ne("J5"), 0.375)
    draws["error"] = draws.beta_est - draws.truth
    draws["z"] = draws.error / draws.beta_sd
    return draws


def page(pdf, title, subtitle, footer, rows=1, cols=1, **kwargs):
    fig, axes = plt.subplots(rows, cols, figsize=(12, 7.2), squeeze=False, **kwargs)
    fig.subplots_adjust(left=0.09, right=0.956, bottom=0.153, top=0.778, wspace=0.28, hspace=0.35)
    fig.text(0.047, 0.947, title, fontsize=23, weight="bold", color=INK, va="top")
    fig.text(0.047, 0.873, subtitle, fontsize=11, color=MUTED, va="top")
    fig.text(0.047, 0.055, footer, fontsize=9.1, color=MUTED, va="center")
    fig.text(0.951, 0.055, f"{pdf.get_pagecount() + 1:02d}", fontsize=9.1, color=MUTED, ha="right")
    return fig, axes.ravel()


def save(pdf, fig):
    pdf.savefig(fig)
    plt.close(fig)


def select(draws, stage, world, beta=0, design=None, mode="eqpool"):
    rows = draws[(draws.stage == stage) & (draws.world == world)
                 & (draws.beta == beta) & (draws["mode"] == mode)]
    return rows if design is None else rows[rows.design == design]


def grid(ax, axis="x"):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, linewidth=0.75)


def refs(ax, values, vertical=True):
    line = ax.axvline if vertical else ax.axhline
    for value in values:
        line(value, ls="--", lw=1, color="#738599", zorder=1)


def design_legend(fig, designs, y=0.816):
    handles = [
        Line2D([], [], marker="o", ls="", color=COLOR[d], label=DESIGN_LABELS[d].replace("\n", " "))
        for d in designs
    ]
    fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.041, y), ncol=len(designs),
               frameon=False, handletextpad=0.4, columnspacing=1.7)


def overview(pdf, draws):
    fig, axes = page(pdf, "Bias and precision in three simulations",
                     "Each point averages 20 simulated samples with a true β of zero.",
                     "β measures the association between balance and conventional opposition. Lower on the page means a narrower posterior.",
                     cols=3, sharex=True, sharey=True)
    fig.subplots_adjust(top=0.745)
    picks = (("main", "J1", "Equal form slopes"), ("mismatch", "J4", "Weaker response to edits"),
             ("mismatch", "J6", "Q4 sensitivity only for oppositions"))
    for ax, (stage, world, title) in zip(axes, picks):
        means = select(draws, stage, world).groupby("design")[["error", "beta_sd"]].mean()
        seq = ["D1", "D2", "D4"]
        ax.plot(means.loc[seq, "error"], means.loc[seq, "beta_sd"], color="#A4B4C2", lw=1.4, zorder=2)
        for design in seq:
            ax.scatter(*means.loc[design], s=64, color=COLOR[design], zorder=3)
        refs(ax, [0])
        grid(ax, "both")
        ax.set(title=title, xlabel="Mean β error", xlim=(-0.23, 1.06), ylim=(0.235, 0.515))
    axes[0].set_ylabel("Mean posterior SD of β")
    design_legend(fig, ("D1", "D2", "D4"))
    save(pdf, fig)


def strips(ax, groups, colors):
    for x, (values, color) in enumerate(zip(groups, colors)):
        jitter = np.linspace(-0.15, 0.15, len(values))
        ax.scatter(x + jitter, values, s=16, color=color, alpha=0.52, linewidths=0)
        ax.hlines(np.mean(values), x - 0.24, x + 0.24, color=color, linewidth=2.5)
    ax.set_xlim(-0.55, len(groups) - 0.45)


def control(pdf, draws):
    fig, axes = page(pdf, "The positive control",
                     "Posterior mean minus true β, divided by the posterior SD, in the matched simulations.",
                     "Each dot is one simulated sample. Thick bars mark means. Dashed lines mark zero and ±1 posterior SD.",
                     cols=2, sharey=True)
    for ax, beta in zip(axes, (0, 0.75)):
        groups = [select(draws, "control", "P0", beta, d).z.to_numpy() for d in DESIGNS]
        strips(ax, groups, [COLOR[d] for d in DESIGNS])
        ax.set_xticks(range(4), [DESIGN_LABELS[d] for d in DESIGNS])
        refs(ax, [-1, 0, 1], vertical=False)
        grid(ax, "y")
        ax.set_title(f"True β = {beta:g}")
    axes[0].set_ylabel("Error in posterior SD units")
    save(pdf, fig)


def bias_and_sd(pdf, draws):
    fig, axes = page(pdf, "Form sensitivity with rounded Jev reports",
                     "Both simulations round and clip Jev’s reports. J0 has zero form sensitivity and J1 has equal within- and between-pair slopes.",
                     "Bias bars show ±1 Monte Carlo SE. Posterior SD is averaged over 20 draws per cell.",
                     cols=2)
    fig.subplots_adjust(left=0.235, wspace=0.34)
    settings = [("J0", 0), ("J0", 0.75), ("J1", 0), ("J1", 0.75)]
    for i, (world, beta) in enumerate(settings):
        for j, design in enumerate(DESIGNS):
            s = select(draws, "main", world, beta, design)
            y = i + (j - 1.5) * 0.16
            axes[0].errorbar(s.error.mean(), y, xerr=s.error.sem(), fmt="o", ms=4.8,
                             color=COLOR[design], elinewidth=1.25)
            axes[1].scatter(s.beta_sd.mean(), y, s=26, color=COLOR[design])
    for ax in axes:
        ax.set_yticks(range(4), [f"{w}   /   True β = {b:g}" for w, b in settings])
        ax.set_ylim(3.5, -0.5)
        grid(ax)
    axes[1].tick_params(labelleft=False)
    axes[0].set_xlabel("Mean β error")
    axes[1].set_xlabel("Mean posterior SD of β")
    refs(axes[0], [0])
    design_legend(fig, DESIGNS)
    save(pdf, fig)


def mismatch_bias(pdf, draws):
    fig, (ax,) = page(pdf, "Bias under seven departures from the fitted model",
                      "Each scenario changes one feature of the synthetic generator. The same three designs are fitted to each draw.",
                      "Bars show ±1 Monte Carlo SE. The true mean β is 0.375 for J5 and zero for the other scenarios.")
    fig.subplots_adjust(left=0.309)
    for i, world in enumerate(WORLDS):
        for j, design in enumerate(("D1", "D2", "D4")):
            s = select(draws, "mismatch", world, design=design)
            ax.errorbar(s.error.mean(), i + (j - 1) * 0.19, xerr=s.error.sem(),
                        fmt="o", ms=5, color=COLOR[design], elinewidth=1.4)
    ax.set_yticks(range(len(WORLDS)), WORLDS.values())
    ax.set(ylim=(len(WORLDS) - 0.5, -0.5), xlabel="Mean β error")
    refs(ax, [0])
    grid(ax)
    design_legend(fig, ("D1", "D2", "D4"))
    save(pdf, fig)


def wilson(k, n):
    rate = k / n
    z = 1.959964
    center = (rate + z**2 / (2*n)) / (1 + z**2 / n)
    half = z * np.sqrt((rate * (1 - rate) + z**2 / (4*n)) / n) / (1 + z**2 / n)
    return max(0, center - half), min(1, center + half)


def coverage(pdf, draws):
    fig, axes = page(pdf, "How often do the intervals cover?",
                     "Coverage is the share of simulated samples whose posterior interval includes the true mean β.",
                     "Thin bars show 95% Wilson intervals for Monte Carlo uncertainty from 20 draws per cell.",
                     cols=2)
    fig.subplots_adjust(left=0.304, top=0.745, wspace=0.17)
    for ax, nominal in zip(axes, (50, 95)):
        for i, world in enumerate(WORLDS):
            for j, design in enumerate(("D1", "D2", "D4")):
                s = select(draws, "mismatch", world, design=design)
                k = ((s[f"beta_lo{nominal}"] <= s.truth) & (s.truth <= s[f"beta_hi{nominal}"])).sum()
                lo, hi = wilson(k, len(s))
                y = i + (j - 1) * 0.18
                ax.hlines(y, lo, hi, color=COLOR[design], lw=1.15)
                ax.scatter(k / len(s), y, s=19, color=COLOR[design], zorder=3)
        ax.set_yticks(range(len(WORLDS)), WORLDS.values())
        ax.set(ylim=(len(WORLDS) - 0.5, -0.5), xlim=(-0.035, 1.035),
               title=f"Nominal {nominal}% intervals", xlabel="Observed coverage")
        ax.set_xticks(np.linspace(0, 1, 5))
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        refs(ax, [nominal / 100])
        grid(ax)
    axes[1].tick_params(labelleft=False)
    design_legend(fig, ("D1", "D2", "D4"), y=0.82)
    save(pdf, fig)


def precision(pdf, draws):
    fig, (ax,) = page(pdf, "How much precision did the extra pairs add?",
                      "For each simulated sample, divide the posterior SD by the SD from fitting the same 200-pair subset.",
                      "Each dot is one matched draw. Thick ticks mark mean ratios. A ratio of 0.7 means the posterior SD is 30% smaller.")
    fig.subplots_adjust(left=0.309)
    for i, world in enumerate(WORLDS):
        samples = select(draws, "mismatch", world).pivot(index="seed", columns="design", values="beta_sd")
        for design, offset in (("D2", -0.155), ("D4", 0.155)):
            ratio = samples[design] / samples.D1
            y = i + offset
            ax.scatter(ratio, y + np.linspace(-0.08, 0.08, len(ratio)), s=12, color=COLOR[design], alpha=0.50)
            ax.vlines(ratio.mean(), y - 0.12, y + 0.12, color=COLOR[design], lw=2.4)
    ax.set_yticks(range(len(WORLDS)), WORLDS.values())
    ax.set(ylim=(len(WORLDS) - 0.5, -0.5), xlabel="Posterior SD relative to the 200-pair fit")
    refs(ax, [1])
    grid(ax)
    design_legend(fig, ("D2", "D4"))
    save(pdf, fig)


def forests(pdf, title, subtitle, footer, panels):
    fig, axes = page(pdf, title, subtitle, footer, cols=len(panels), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.097, wspace=0.13)
    reference = panels[0][2].sort_values("beta_est").set_index("draw")
    ordered_draws = reference.index
    positions = np.arange(1, len(ordered_draws) + 1)
    for ax, (label, color, s) in zip(axes, panels):
        s = s.set_index("draw").loc[ordered_draws]
        if not s.seed.equals(reference.seed):
            raise ValueError("Forest plot panels use different simulated samples")
        hit = (s.beta_lo95 <= 0) & (s.beta_hi95 >= 0)
        interval_color = np.where(hit, color, "#BB3152")
        ax.hlines(positions, s.beta_lo95, s.beta_hi95, color=interval_color, alpha=0.45, lw=1)
        ax.hlines(positions, s.beta_lo50, s.beta_hi50, color=interval_color, lw=2)
        ax.scatter(s.beta_est, positions, c=interval_color, s=11, zorder=3)
        refs(ax, [0])
        grid(ax)
        ax.set(title=f"{label}\n{hit.sum()}/{len(s)} cover zero", xlabel="Estimated β", ylim=(0, len(s) + 1))
        ax.set_yticks([1, 5, 10, 15, 20])
    axes[0].set_ylabel("Matched simulation, sorted by left panel")
    save(pdf, fig)


def transport_offsets(pdf, draws):
    fig, axes = page(pdf, "What changes when the slopes differ?",
                     "Each fit includes the Jev extension and both sets of rewrites. The true β is zero in each simulation.",
                     "Bars show ±1 Monte Carlo SE. Fixed offsets are original-passage slope minus rewrite slope.",
                     cols=2, sharey=True)
    fig.subplots_adjust(bottom=0.177)
    for ax, (world, base_stage, title) in zip(axes, (
        ("J1", "main", "Equal slopes in the generator"),
        ("J4", "mismatch", "Weaker response to rewrites in the generator"),
    )):
        order = ["dep-0.2pool", "eqpool", "dep0.2pool", "freepool"]
        groups = [select(draws, base_stage if mode == "eqpool" else "transport",
                         world, design="D4", mode=mode).error for mode in order]
        means = np.array([series.mean() for series in groups])
        ax.plot(range(3), means[:3], color="#A4B4C2", lw=1.4)
        for i, (mode, series) in enumerate(zip(order, groups)):
            ax.errorbar(i, means[i], yerr=series.sem(), fmt="o", ms=6, color=MODE_COLOR[mode], capsize=2.4)
            ax.annotate(f"{means[i]:+.2f}" if abs(means[i]) >= 0.005 else "0.00",
                        (i, means[i]), xytext=(0, 11), textcoords="offset points", ha="center", fontsize=9)
        refs(ax, [0], vertical=False)
        grid(ax, "y")
        ax.set_xticks(range(4), ["−0.2", "0", "+0.2", "Estimated\nseparately"])
        ax.set(xlabel="Slope offset in the fit", title=title, xlim=(-0.5, 3.5), ylim=(-0.26, 0.61))
    axes[0].set_ylabel("Mean β error")
    save(pdf, fig)


def group_effects(pdf, draws):
    fig, axes = page(pdf, "What the average β can hide",
                     "J5 generates different associations for the two relation groups. The estimated mean gives each group equal weight.",
                     "Each dot is a posterior mean from one simulated sample. Dashed lines mark the generating values.",
                     cols=3, sharey=True)
    seq = ("D1", "D2", "D4")
    for ax, (label, column, truth) in zip(axes, (
        ("Antithesis", "betaA_est", 0.75), ("Contrast, concession and others", "betaC_est", 0),
        ("Equal-weight mean", "beta_est", 0.375),
    )):
        strips(ax, [select(draws, "mismatch", "J5", design=d)[column] for d in seq],
               [COLOR[d] for d in seq])
        refs(ax, [truth], vertical=False)
        grid(ax, "y")
        ax.set_xticks(range(3), [DESIGN_LABELS[d].replace("+ ", "") for d in seq])
        ax.set_title(label)
    axes[0].set_ylabel("Posterior mean β")
    save(pdf, fig)


def slope_pairs(pdf, draws):
    fig, axes = page(pdf, "What the rewrites constrain",
                     "J4 simulated a weaker within-pair response to balance. Points are Jev’s fitted form slopes for Q4.",
                     "Dashed guides mark the generator’s latent slopes, 0.1 within pairs and 0.3 across originals.",
                     cols=2, sharex=True, sharey=True)
    fig.subplots_adjust(top=0.745)
    modes = ("eqpool", "freepool", "dep0.2pool")
    for ax, (label, suffix) in zip(axes, (("Antithesis", "a"), ("Contrast, concession and others", "c"))):
        for mode in modes:
            s = select(draws, "mismatch" if mode == "eqpool" else "transport", "J4", design="D4", mode=mode)
            ax.scatter(s[f"w4{suffix}_est"], s[f"b4{suffix}_est"], color=MODE_COLOR[mode], alpha=0.64, s=26)
        refs(ax, [0.1])
        refs(ax, [0.3], vertical=False)
        grid(ax, "both")
        ax.set(title=label, xlabel="Within-pair slope")
    axes[0].set_ylabel("Slope across original passages")
    fig.legend(handles=[Line2D([], [], color=MODE_COLOR[m], marker="o", ls="", label=MODE_LABELS[m]) for m in modes],
               loc="center left", bbox_to_anchor=(0.041, 0.816), frameon=False, ncol=3)
    save(pdf, fig)


def sampling(pdf, draws):
    fig, axes = page(pdf, "Sampler diagnostics",
                     "Each dot is one fit. The full screen returned 1,120 fits across four stages.",
                     "The right panel uses the stages with target diagnostics. The other plots include all fits.",
                     cols=2)
    fig.subplots_adjust(left=0.14, wspace=0.37)
    for i, stage in enumerate(STAGES):
        s = draws[draws.stage == stage]
        c = COLOR[DESIGNS[i]]
        jitter = np.random.default_rng(i).uniform(-0.24, 0.24, len(s))
        axes[0].scatter(s.rhat - 1, i + jitter, s=9, color=c, alpha=0.45, linewidths=0)
        right = s.dropna(subset=["rhat_target", "min_ess_target"])
        axes[1].scatter(right.min_ess_target, right.rhat_target - 1, s=12, color=c,
                        alpha=0.48, label=stage.title(), linewidths=0)
    axes[0].set_yticks(range(4), [f"{s.title()}   ({int(draws[draws.stage == s].ndiv.sum())} div.)" for s in STAGES])
    axes[0].set(ylim=(3.55, -0.55), xlabel="Maximum R-hat − 1", title="All monitored parameters")
    axes[0].set_xscale("symlog", linthresh=0.004)
    axes[0].set_xticks([-0.01, 0, 0.01, 0.1], ["−0.01", "0", "0.01", "0.10"])
    refs(axes[0], [0.01])
    grid(axes[0])
    axes[1].set(xlabel="Minimum ESS across target parameters", ylabel="Maximum target R-hat − 1",
                title="Target parameters", xscale="log")
    axes[1].set_yscale("symlog", linthresh=0.004)
    axes[1].set_yticks([-0.005, 0, 0.01, 0.05], ["−0.005", "0", "0.01", "0.05"])
    axes[1].legend(frameon=False, loc="upper right", fontsize=8.5, markerscale=1.4)
    refs(axes[1], [0.01], vertical=False)
    grid(axes[1], "both")
    save(pdf, fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Multipage PDF path")
    args = parser.parse_args()
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK,
        "axes.edgecolor": "#A7B6C4", "axes.spines.top": False, "axes.spines.right": False,
        "axes.titleweight": "medium", "axes.titlelocation": "left", "axes.titlepad": 11,
        "axes.titlesize": 11, "xtick.color": MUTED, "ytick.color": MUTED, "pdf.fonttype": 42,
    })
    draws = read_draws()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(args.output, metadata={"Title": "Isocolon | Jev simulation diagnostics",
                                         "Subject": "Diagnostic plots for synthetic fits"}) as pdf:
        overview(pdf, draws)
        control(pdf, draws)
        bias_and_sd(pdf, draws)
        mismatch_bias(pdf, draws)
        coverage(pdf, draws)
        precision(pdf, draws)
        j4 = [(MODE_LABELS[m], MODE_COLOR[m], select(draws, "mismatch" if m == "eqpool" else "transport",
                                                   "J4", design="D4", mode=m)) for m in MODES]
        forests(pdf, "Can separate slopes recover the null effect?",
                "J4 generates a weaker response to edits than to differences between original passages.",
                "Dot = posterior mean. Thick line = 50% interval. Thin line = 95% interval. Pink marks intervals that miss zero.",
                j4)
        transport_offsets(pdf, draws)
        j6 = [(DESIGN_LABELS[d].replace("\n", " "), COLOR[d], select(draws, "mismatch", "J6", design=d))
              for d in ("D1", "D2", "D4")]
        forests(pdf, "When the Q4 bias depends on opposition",
                "J6 makes balance affect Jev’s conventional-opposition report only on pairs with a genuine opposition.",
                "Dot = posterior mean. Thick line = 50% interval. Thin line = 95% interval. Pink marks intervals that miss zero.",
                j6)
        group_effects(pdf, draws)
        slope_pairs(pdf, draws)
        sampling(pdf, draws)
        print(f"{pdf.get_pagecount()} pages from {len(draws):,} synthetic fits")


if __name__ == "__main__":
    main()
