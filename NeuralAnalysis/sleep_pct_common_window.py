"""
% sleep, Experiment vs. Control, over the exact time window that overlaps
across ALL 10 rats -- Peleg's question, 2026-11-25.

The Training day is nominally a fixed 9AM-to-9AM 24h window (see
training_day_window() in training_day_sleep_state_extraction.py), but two
rats' sleep-scored data doesn't cover the full 24h: MS24's recording starts
~0.95h after 9AM, and MS25's scored segment ends at 17.15h instead of 24h
(its continuation segment was never buzcode-scored -- see
project_cross_rat_fano_matrix_2026_11 memory). This script uses the single
common sub-window every rat actually has data for -- hours 0.95 to 17.15
since each rat's own 9AM, found 2026-11-25 by intersecting all 10 rats'
available ranges -- so every rat is compared over EXACTLY the same amount
of real time, not just the same nominal 24h clock window.

Simple 2-bar chart: group mean +/- SEM, Experiment vs. Control (Peleg's
request, 2026-11-25: a plainer version of the first, per-rat-dot plot).

Usage (np_analysis): python sleep_pct_common_window.py
"""
import sys
import os

import numpy as np
import openpyxl
from openpyxl.styles import Font
import matplotlib.pyplot as plt

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import ANIMALS, NAS_PELEG, copy_to_share_safely
from training_day_sleep_state_extraction import load_states, training_day_window
from fano_factor_total import RAT_KEYS, group_of
from metric_sleep_trajectory import SLEEP_CODES
from plot_fano_block_trend import SURFACE, PRIMARY_INK, SECONDARY_INK, MUTED_INK, GRIDLINE
from plot_metric_group_trend import GROUP_COLORS

# Found 2026-11-25 by intersecting all 10 rats' available hours-since-9AM
# ranges -- MS24 bounds the start (recording starts late), MS25 bounds the
# end (scored data stops early). Hardcoded here since finding it requires
# loading every rat's sleep states first; rerun that search if a rat's
# underlying sleep-state file ever changes.
COMMON_START_H = 0.95
COMMON_END_H = 17.15


def compute_pct_per_rat():
    results = {}
    for rat in RAT_KEYS:
        key = RAT_KEYS[rat]
        cfg = ANIMALS[key]
        licl_time_s = cfg['licl_time_s']
        window_start_s, _window_end_s, _wh0, _wh1 = training_day_window(cfg, licl_time_s)
        common_start_s = window_start_s + COMMON_START_H * 3600
        common_end_s = window_start_s + COMMON_END_H * 3600

        t, states, _bouts = load_states(cfg['mat_file'])
        dt = np.diff(t, append=t[-1])
        is_sleep = np.isin(states, SLEEP_CODES)

        mask = (t >= common_start_s) & (t < common_end_s)
        total_s = dt[mask].sum()
        sleep_s = dt[mask & is_sleep].sum()
        pct = 100 * sleep_s / total_s
        results[rat] = {'group': group_of(rat), 'pct_asleep': pct, 'window_hours': total_s / 3600}
        print(f"{rat} ({group_of(rat)}): {pct:.1f}% asleep over {total_s/3600:.2f}h (common window)")
    return results


def main():
    results = compute_pct_per_rat()

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.set_facecolor(SURFACE)

    groups = ['Experiment', 'Control']
    means, sems, ns = [], [], []
    for group in groups:
        vals = [results[r]['pct_asleep'] for r in RAT_KEYS if results[r]['group'] == group]
        means.append(np.mean(vals))
        sems.append(np.std(vals, ddof=1) / np.sqrt(len(vals)) if len(vals) > 1 else 0)
        ns.append(len(vals))

    bars = ax.bar(groups, means, yerr=sems, capsize=6,
                  color=[GROUP_COLORS[g] for g in groups], width=0.55, zorder=3)
    for bar, m, s in zip(bars, means, sems):
        ax.annotate(f"{m:.1f}%", (bar.get_x() + bar.get_width() / 2, m + s), xytext=(0, 8),
                    textcoords='offset points', ha='center', fontsize=12, color=PRIMARY_INK,
                    fontweight='medium')

    short_labels = {'Experiment': 'Exp', 'Control': 'Cont'}
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([f"{short_labels[g]}\n(n={n} rats)" for g, n in zip(groups, ns)],
                        fontsize=11.5, color=SECONDARY_INK)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% sleep", fontsize=10.5, color=SECONDARY_INK)
    ax.set_title(f"% sleep, Experiment vs. Control — common {COMMON_END_H - COMMON_START_H:.2f}h window",
                 fontsize=12.5, color=PRIMARY_INK, pad=14, loc='left', fontweight='medium')
    ax.tick_params(colors=MUTED_INK)
    for spine in ('top', 'right'):
        ax.spines[spine].set_visible(False)
    for spine in ('left', 'bottom'):
        ax.spines[spine].set_color(GRIDLINE)
    fig.tight_layout()

    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/Sleep"
    local_path = "/tmp/SleepPct_CommonWindow_ExperimentVsControl.png"
    plt.savefig(local_path, dpi=150, facecolor=SURFACE, bbox_inches='tight')
    print(f"\nWrote {local_path}")
    os.makedirs(nas_dir, exist_ok=True)
    copy_to_share_safely(local_path, nas_dir)
    print(f"Copied to {nas_dir}/")

    local_xlsx = "/tmp/SleepPct_CommonWindow.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Per Rat"
    header = ['rat', 'group', 'pct_asleep', 'window_hours', 'common_start_h_since_9am', 'common_end_h_since_9am']
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for rat in RAT_KEYS:
        r = results[rat]
        ws.append([rat, r['group'], round(r['pct_asleep'], 2), round(r['window_hours'], 2),
                   COMMON_START_H, COMMON_END_H])
    for col_idx, field in enumerate(header, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(14, len(field) + 2)
    wb.save(local_xlsx)
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Wrote {nas_dir}/SleepPct_CommonWindow.xlsx")


if __name__ == '__main__':
    main()
