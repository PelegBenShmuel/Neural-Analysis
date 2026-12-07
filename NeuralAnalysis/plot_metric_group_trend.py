"""
Experiment vs. Control group-average trend across the 7 Training-day
blocks -- Peleg's request, 2026-11-25: "the normalized trend, but with the
Control average vs. the Experiment average" instead of one line per rat.

Reuses plot_metric_block_trend.py's own per-rat normalized values (% of
each rat's own Block 1) -- no recomputation -- then averages ACROSS RATS
within each group (rat is the unit of replication here, not the pooled
unit/neuron, per the project's standing pseudoreplication caution: see
project_neural_changes_training_day_2026_10 memory). Two lines per region
panel (GC | S1): Experiment vs. Control, mean +/- SEM across that group's
rats at each block.

Includes EVERY rat with at least 1 unit in that region (min_units=1),
unlike plot_metric_block_trend.py's own per-rat plot which only shows
rats with >=MIN_UNITS_TO_DISPLAY (15) -- Peleg's explicit request,
2026-11-25: a rat's single-unit noise washes out in the group average
anyway, so there's no reason to drop it here the way there is for a
plot that shows each rat as its own line.

Usage (peleg_env is enough): python plot_metric_group_trend.py <fano|fr|cv>
"""
import sys
import os

import numpy as np
import openpyxl
from openpyxl.styles import Font
import matplotlib.pyplot as plt

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import copy_to_share_safely
from plot_metric_block_trend import METRIC_CONFIG, load_region_rows
from plot_fano_block_trend import SURFACE, PRIMARY_INK, SECONDARY_INK, MUTED_INK, GRIDLINE

GROUP_COLORS = {'Experiment': '#c0392b', 'Control': '#2d8659'}


def load_stats_annotation(metric_cfg, region):
    """Reads the already-saved Group Trend stats sheets (written by
    group_trend_stats.py) and builds a short annotation string for this
    region, following Anan's normality-gate rule, 2026-11-25 (normal ->
    Mixed ANOVA, else Kruskal-Wallis). Returns None if those sheets don't
    exist yet (stats not run for this metric) -- the plot still works
    without an annotation in that case."""
    xlsx_path = f"{metric_cfg['xlsx_dir']}/{metric_cfg['xlsx_name']}"
    wb = openpyxl.load_workbook(xlsx_path, data_only=True, read_only=True)
    if "Group Trend Normality Gate" not in wb.sheetnames:
        return None

    def read_sheet(name):
        ws = wb[name]
        rows = list(ws.iter_rows(values_only=True))
        header, data = rows[0], rows[1:]
        idx = {n: i for i, n in enumerate(header)}
        return idx, data

    idx, data = read_sheet("Group Trend Normality Gate")
    recommended = next((r[idx['recommended_test']] for r in data if r[idx['region']] == region), None)
    if recommended is None:
        return None

    if recommended == 'Mixed ANOVA':
        idx2, data2 = read_sheet("Group Trend Mixed ANOVA")
        p_by_source = {r[idx2['source']]: r[idx2['p_value']] for r in data2 if r[idx2['region']] == region}
        group_p, inter_p = p_by_source.get('group'), p_by_source.get('Interaction')
        if group_p is None or inter_p is None:
            return None
        return f"Mixed ANOVA: group p={group_p:.3g}, interaction p={inter_p:.3g}"
    else:
        idx2, data2 = read_sheet("Group Trend Kruskal-Wallis")
        p_values = [r[idx2['p_value']] for r in data2 if r[idx2['region']] == region]
        if not p_values:
            return None
        return f"Kruskal-Wallis per block: min p={min(p_values):.3g} (n=7 blocks, uncorrected)"


def normalized_per_rat(by_rat):
    """{rat: {'group', 'blocks': [block1 vals, ...]}} -> {rat: (group, [7 normalized block means])}."""
    out = {}
    for rat, entry in by_rat.items():
        means = [np.mean(v) if v else np.nan for v in entry['blocks']]
        baseline = means[0]
        if not baseline or np.isnan(baseline):
            print(f"[SKIP] {rat}: no valid Block 1 mean to normalize against")
            continue
        out[rat] = (entry['group'], [100 * m / baseline for m in means])
    return out


def main():
    args = sys.argv[1:]
    metric = args[0] if args else 'fano'
    if metric not in METRIC_CONFIG:
        raise SystemExit(f"Unknown metric '{metric}'. Known: {list(METRIC_CONFIG)}")
    metric_cfg = METRIC_CONFIG[metric]

    fig, (ax_gc, ax_s1) = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
    data_rows = []
    for ax, region in [(ax_gc, 'GC'), (ax_s1, 'S1')]:
        ax.set_facecolor(SURFACE)
        ax.margins(x=0)
        for i in range(1, 7):
            ax.axvline(i + 0.5, color=GRIDLINE, linewidth=0.8, zorder=1)
        ax.axhline(100, color=GRIDLINE, linewidth=1.2, linestyle='--', zorder=1)

        by_rat = load_region_rows(metric_cfg, region, min_units=1)
        per_rat = normalized_per_rat(by_rat)

        blocks_x = np.arange(1, 8)
        for group, color in GROUP_COLORS.items():
            group_rats = [rat for rat, (g, _vals) in per_rat.items() if g == group]
            if not group_rats:
                continue
            per_block = np.array([per_rat[rat][1] for rat in group_rats])  # shape (n_rats, 7)
            means = np.nanmean(per_block, axis=0)
            n_rats = per_block.shape[0]
            sems = (np.nanstd(per_block, axis=0, ddof=1) / np.sqrt(n_rats)
                    if n_rats > 1 else np.zeros(7))
            ax.errorbar(blocks_x, means, yerr=sems, color=color, marker='o', markersize=7,
                        linewidth=2.4, capsize=4, label=f"{group} (n={n_rats} rats)", zorder=3)
            for i in range(7):
                data_rows.append({'region': region, 'block_index': i + 1, 'group': group,
                                   'n_rats': n_rats, 'mean_pct_of_block1': means[i],
                                   'sem_pct_of_block1': sems[i]})

        ax.set_xticks(blocks_x)
        ax.set_xlabel("Training-day block", fontsize=10.5, color=SECONDARY_INK)
        ax.set_title(region, fontsize=12, color=PRIMARY_INK, pad=14, loc='left', fontweight='medium')
        ax.tick_params(colors=MUTED_INK)
        for spine in ('top', 'right'):
            ax.spines[spine].set_visible(False)
        for spine in ('left', 'bottom'):
            ax.spines[spine].set_color(GRIDLINE)
        ax.legend(frameon=False, fontsize=9.5, labelcolor=SECONDARY_INK, loc='best')

        annotation = load_stats_annotation(metric_cfg, region)
        if annotation:
            ax.text(0.02, 0.02, annotation, transform=ax.transAxes, fontsize=9,
                     color=MUTED_INK, ha='left', va='bottom')

    ax_gc.set_ylabel(f"{metric_cfg['display_name']} (% of Block 1, mean ± SEM across rats)",
                      fontsize=10.5, color=SECONDARY_INK)
    fig.suptitle(f"{metric_cfg['display_name']} across Training-day blocks — "
                 f"Experiment vs. Control group average",
                 fontsize=13, color=PRIMARY_INK, x=0.02, ha='left', fontweight='medium')
    fig.tight_layout(rect=[0, 0, 1, 0.94])

    local_path = f"/tmp/{metric_cfg['out_prefix']}_GroupTrend_Normalized.png"
    plt.savefig(local_path, dpi=150, facecolor=SURFACE, bbox_inches='tight')
    print(f"Wrote {local_path}")
    os.makedirs(metric_cfg['xlsx_dir'], exist_ok=True)
    copy_to_share_safely(local_path, metric_cfg['xlsx_dir'])
    print(f"Copied to {metric_cfg['xlsx_dir']}/")

    xlsx_path = f"{metric_cfg['xlsx_dir']}/{metric_cfg['xlsx_name']}"
    wb = openpyxl.load_workbook(xlsx_path)
    sheet_name = "Group Trend Normalized"
    if sheet_name in wb.sheetnames:
        del wb[sheet_name]
    ws = wb.create_sheet(sheet_name)
    header = ['region', 'block_index', 'group', 'n_rats', 'mean_pct_of_block1', 'sem_pct_of_block1']
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in data_rows:
        ws.append([row['region'], row['block_index'], row['group'], row['n_rats'],
                   round(float(row['mean_pct_of_block1']), 4), round(float(row['sem_pct_of_block1']), 4)])
    for col_idx, field in enumerate(header, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(14, len(field) + 2)

    local_xlsx = f"/tmp/{metric_cfg['xlsx_name']}"
    wb.save(local_xlsx)
    copy_to_share_safely(local_xlsx, metric_cfg['xlsx_dir'])
    print(f"Added '{sheet_name}' sheet to {xlsx_path}")


if __name__ == '__main__':
    main()
