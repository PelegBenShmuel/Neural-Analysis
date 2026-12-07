"""
Is there a sleep-timing pattern SHARED across rats, aligned on hours since
LiCl -- Peleg's question, 2026-11-29 ("האם משהו קורה משותף לשינה"): not
"how much" or "how fragmented" sleep is per rat, but WHEN, across the
cohort -- do rats tend to sleep at similar times relative to the LiCl
injection, or is timing essentially independent rat to rat?

Method: per rat, the per-second is_sleep series (forward-filled undefined,
same as sleep_epoch_detection.py) re-expressed on a common "hours since
LiCl" axis (not hours-since-9AM -- LiCl itself lands at a slightly
different hour-since-9AM per rat, 1.25-1.98h, so aligning on LiCl is the
fair common clock for this specific question). Binned into 15-min bins;
each rat contributes its own mean fraction-asleep per bin (NaN where that
rat has no data at that offset -- rats don't all span the same
since-LiCl range). The cohort line is the mean across rats that HAVE data
in a given bin (n_rats_with_data tracked and plotted alongside, since it
drops off at the edges).

Usage (np_analysis): python sleep_timing_common_pattern.py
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
from sleep_pct_common_window import COMMON_START_H, COMMON_END_H
from sleep_epoch_detection import forward_fill_undefined
from metric_sleep_trajectory import SLEEP_CODES
from fano_factor_total import RAT_KEYS, group_of
from plot_fano_block_trend import SURFACE, PRIMARY_INK, SECONDARY_INK, MUTED_INK, GRIDLINE
from plot_metric_group_trend import GROUP_COLORS

BIN_MIN = 15
BIN_H = BIN_MIN / 60
# Range in hours-SINCE-LICL, covering every rat's common-window span once
# re-expressed relative to its own LiCl time (common window is 0.95-17.15h
# since 9AM; LiCl lands 1.25-1.98h since 9AM -> common window spans roughly
# -1.0h to +15.9h since LiCl, rat to rat -- padded slightly).
GRID_START_H, GRID_END_H = -1.5, 16.5


def main():
    bin_edges = np.arange(GRID_START_H, GRID_END_H + BIN_H, BIN_H)
    bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
    n_bins = len(bin_centers)

    per_rat_frac = {}  # rat -> array (n_bins,) of fraction-asleep, NaN if no data
    for rat, key in RAT_KEYS.items():
        cfg = ANIMALS[key]
        licl_time_s = cfg['licl_time_s']
        window_start_s, _wend, _wh0, _wh1 = training_day_window(cfg, licl_time_s)
        common_start_s = window_start_s + COMMON_START_H * 3600
        common_end_s = window_start_s + COMMON_END_H * 3600

        t, states, _bouts = load_states(cfg['mat_file'])
        mask = (t >= common_start_s) & (t < common_end_s)
        t, states = t[mask], states[mask]
        states_filled = forward_fill_undefined(states)
        is_sleep = np.isin(states_filled, SLEEP_CODES)
        t_since_licl_h = (t - licl_time_s) / 3600

        frac = np.full(n_bins, np.nan)
        for i in range(n_bins):
            bin_mask = (t_since_licl_h >= bin_edges[i]) & (t_since_licl_h < bin_edges[i + 1])
            if bin_mask.sum() > 0:
                frac[i] = is_sleep[bin_mask].mean()
        per_rat_frac[rat] = frac

    matrix = np.array([per_rat_frac[rat] for rat in RAT_KEYS])  # (n_rats, n_bins)
    cohort_mean = np.nanmean(matrix, axis=0)

    exp_rats = [r for r in RAT_KEYS if group_of(r) == 'Experiment']
    ctrl_rats = [r for r in RAT_KEYS if group_of(r) == 'Control']
    exp_mean = np.nanmean(np.array([per_rat_frac[r] for r in exp_rats]), axis=0)
    ctrl_mean = np.nanmean(np.array([per_rat_frac[r] for r in ctrl_rats]), axis=0)

    fig, ax1 = plt.subplots(figsize=(13, 6.5))
    fig.patch.set_facecolor(SURFACE)
    ax1.set_facecolor(SURFACE)

    ax1.plot(bin_centers, cohort_mean, color=PRIMARY_INK, linewidth=2.5, zorder=4,
              label='All rats (mean)')
    ax1.plot(bin_centers, exp_mean, color=GROUP_COLORS['Experiment'], linewidth=2, zorder=3,
              label='Experiment (mean)')
    ax1.plot(bin_centers, ctrl_mean, color=GROUP_COLORS['Control'], linewidth=2, zorder=3,
              label='Control (mean)')
    ax1.axvline(0, color=MUTED_INK, linewidth=1, linestyle='--', zorder=1)
    ax1.annotate('LiCl', xy=(0, 1.0), xytext=(0.1, 0.97), textcoords=('data', 'axes fraction'),
                 fontsize=9, color=MUTED_INK)
    ax1.set_ylabel("fraction of time asleep\n(15-min bins)", fontsize=10.5, color=SECONDARY_INK)
    ax1.set_xlabel("hours since LiCl", fontsize=10.5, color=SECONDARY_INK)
    ax1.set_title("Sleep timing relative to LiCl — shared across rats?",
                  fontsize=13, color=PRIMARY_INK, loc='left', fontweight='medium', pad=12)
    ax1.legend(frameon=False, fontsize=10, labelcolor=SECONDARY_INK, loc='upper right')
    ax1.tick_params(colors=MUTED_INK)
    ax1.margins(x=0)
    for spine in ('top', 'right'):
        ax1.spines[spine].set_visible(False)
    for spine in ('left', 'bottom'):
        ax1.spines[spine].set_color(GRIDLINE)

    fig.tight_layout()

    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/Sleep"
    os.makedirs(nas_dir, exist_ok=True)
    local_png = "/tmp/SleepTiming_CommonPattern.png"
    plt.savefig(local_png, dpi=150, facecolor=SURFACE, bbox_inches='tight')
    print(f"Wrote {local_png}")
    copy_to_share_safely(local_png, nas_dir)
    print(f"Copied to {nas_dir}/")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sleep Timing"
    header = ['hours_since_licl', 'all_rats_mean', 'experiment_mean', 'control_mean'] + list(RAT_KEYS)
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for i, h in enumerate(bin_centers):
        row = [round(h, 3), _nan_to_none(cohort_mean[i]), _nan_to_none(exp_mean[i]),
               _nan_to_none(ctrl_mean[i])]
        row += [_nan_to_none(per_rat_frac[rat][i]) for rat in RAT_KEYS]
        ws.append(row)
    for col_idx, field in enumerate(header, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(12, len(field) + 2)

    local_xlsx = "/tmp/SleepTiming_CommonPattern.xlsx"
    wb.save(local_xlsx)
    print(f"Wrote {local_xlsx}")
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Copied to {nas_dir}/SleepTiming_CommonPattern.xlsx")


def _nan_to_none(x):
    return None if np.isnan(x) else round(float(x), 4)


if __name__ == '__main__':
    main()
