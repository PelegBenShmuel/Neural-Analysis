"""
Sleep hours (within the common 16.20h window shared by all rats) vs.
Aversion Index (AI) -- Peleg's question, 2026-11-29: x = how many hours each
rat slept out of the time window common to all rats, y = AI.

Reuses two already-computed results, no new data:
  - Sleep hours: sleep_pct_common_window.py's compute_pct_per_rat() --
    pct_asleep x window_hours (the fixed ~16.20h common window, hours
    0.95-17.15 since each rat's own 9AM -- see that module's docstring for
    why this window and not the full 24h).
  - AI: sucrose_before_after_licl.py's DATA -- the lab's own published
    Aversion Index (Gerbi, Rahamim, Arieli, Worcel & Moran 2026, section
    2.5.3, Eq. 2): AI = 1 - (PostCTA/PreCTA) = 1 - after_ml/before_ml.

Rat set = the intersection of both sources' rats: RAT_KEYS (10 rats --
MS08/MS23 excluded from the project's neural analyses, but that exclusion
is about missing gc_bounds_um, nothing to do with sleep or drinking data)
x sucrose_before_after_licl's 12 rats -> 10 in common, MS08 drops out here
purely for lacking a sleep-state file.

MS23 is added back in separately (Peleg's request, 2026-11-29: "show it
too"), plotted as its own group -- its sleep-state file and LiCl time ARE
available (ANIMALS['MS23']), and its before/after drinking numbers are
clean/unambiguous in track.txt, but its real Experiment/Control assignment
is NOT known (np_data.xlsx's own group column for MS23 says "Group not
assigned yet (per LAB_NOTES.md)") -- so it must NOT fall through
group_of()'s "not in CONTROL_RATS -> Experiment" default, which would
silently mislabel it. Shown as a third, distinctly-colored "Unassigned"
category instead.

Usage (np_analysis): python plot_sleep_vs_aversion.py
"""
import sys
import os

import numpy as np
from scipy.stats import pearsonr
import openpyxl
from openpyxl.styles import Font
import matplotlib.pyplot as plt

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import ANIMALS, NAS_PELEG, copy_to_share_safely
from fano_factor_total import RAT_KEYS, group_of
from sleep_pct_common_window import compute_pct_per_rat, COMMON_START_H, COMMON_END_H
from training_day_sleep_state_extraction import load_states, training_day_window
from metric_sleep_trajectory import SLEEP_CODES
from sucrose_before_after_licl import DATA as DRINKING_DATA
from plot_fano_block_trend import SURFACE, PRIMARY_INK, SECONDARY_INK, MUTED_INK, GRIDLINE
from plot_metric_group_trend import GROUP_COLORS

PLOT_COLORS = dict(GROUP_COLORS)
PLOT_COLORS['Unassigned'] = '#8a8a8a'


def _sleep_hours_ms23():
    """MS23 isn't in RAT_KEYS (excluded from neural analyses for an unrelated
    reason, see module docstring) but DOES have a usable sleep-state file --
    same single-rat computation compute_pct_per_rat() does per RAT_KEYS entry."""
    cfg = ANIMALS['MS23']
    window_start_s, _window_end_s, _wh0, _wh1 = training_day_window(cfg, cfg['licl_time_s'])
    common_start_s = window_start_s + COMMON_START_H * 3600
    common_end_s = window_start_s + COMMON_END_H * 3600
    t, states, _bouts = load_states(cfg['mat_file'])
    dt = np.diff(t, append=t[-1])
    is_sleep = np.isin(states, SLEEP_CODES)
    mask = (t >= common_start_s) & (t < common_end_s)
    total_s = dt[mask].sum()
    sleep_s = dt[mask & is_sleep].sum()
    return 100 * sleep_s / total_s, total_s / 3600


def main():
    sleep_results = compute_pct_per_rat()

    rows = []
    for rat in RAT_KEYS:
        if rat not in DRINKING_DATA:
            print(f"[SKIP] {rat}: no AI data")
            continue
        before, after, _source, _note = DRINKING_DATA[rat]
        ai = 1 - after / before
        pct_asleep = sleep_results[rat]['pct_asleep']
        window_hours = sleep_results[rat]['window_hours']
        sleep_hours = window_hours * pct_asleep / 100
        rows.append({'rat': rat, 'group': group_of(rat), 'sleep_hours': sleep_hours,
                     'pct_asleep': pct_asleep, 'AI': ai})

    # MS23, added back per Peleg's request 2026-11-29 -- real group unknown,
    # see module docstring; never route this through group_of().
    ms23_before, ms23_after, _source, _note = DRINKING_DATA['MS23']
    ms23_pct_asleep, ms23_window_hours = _sleep_hours_ms23()
    rows.append({'rat': 'MS23', 'group': 'Unassigned',
                 'sleep_hours': ms23_window_hours * ms23_pct_asleep / 100,
                 'pct_asleep': ms23_pct_asleep, 'AI': 1 - ms23_after / ms23_before})

    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/Drinking & Aversion Index"
    os.makedirs(nas_dir, exist_ok=True)

    # One plot per group (Peleg's request, 2026-11-29), each with its own
    # correlation -- MS23 (Unassigned) is in neither.
    stats_by_group = {}
    for group, out_name in [('Experiment', 'SleepHours_vs_AversionIndex_Experiment.png'),
                             ('Control', 'SleepHours_vs_AversionIndex_Control.png')]:
        group_rows = [r for r in rows if r['group'] == group]
        sleep_h = np.array([r['sleep_hours'] for r in group_rows])
        ai_vals = np.array([r['AI'] for r in group_rows])
        r_val, p_val = pearsonr(sleep_h, ai_vals)
        stats_by_group[group] = (r_val, p_val, len(group_rows))
        print(f"{group}: Pearson r={r_val:.3f}, p={p_val:.4f}, n={len(group_rows)}")

        fig, ax = plt.subplots(figsize=(7, 6))
        ax.set_facecolor(SURFACE)

        color = PLOT_COLORS[group]
        for row in group_rows:
            ax.scatter(row['sleep_hours'], row['AI'], s=90, color=color, zorder=3,
                       edgecolors=PRIMARY_INK, linewidths=0.6)
            ax.annotate(row['rat'], (row['sleep_hours'], row['AI']), xytext=(6, 4),
                        textcoords='offset points', fontsize=9, color=SECONDARY_INK)

        ax.annotate(f"Pearson r={r_val:.2f}, p={p_val:.3f} (n={len(group_rows)})",
                    xy=(0.02, 0.02), xycoords='axes fraction', fontsize=10, color=MUTED_INK)

        ax.set_xlabel(f"Sleep (hours, common {COMMON_END_H - COMMON_START_H:.2f}h window)",
                      fontsize=11, color=SECONDARY_INK)
        ax.set_ylabel("Aversion Index (AI)", fontsize=11, color=SECONDARY_INK)
        ax.set_title(f"Sleep vs. Aversion Index — {group}", fontsize=12.5, color=PRIMARY_INK,
                     pad=14, loc='left', fontweight='medium')
        ax.tick_params(colors=MUTED_INK)
        for spine in ('top', 'right'):
            ax.spines[spine].set_visible(False)
        for spine in ('left', 'bottom'):
            ax.spines[spine].set_color(GRIDLINE)
        ax.grid(True, color=GRIDLINE, linewidth=0.6, zorder=0)
        fig.tight_layout()

        local_png = f"/tmp/{out_name}"
        plt.savefig(local_png, dpi=150, facecolor=SURFACE, bbox_inches='tight')
        plt.close(fig)
        print(f"Wrote {local_png}")
        copy_to_share_safely(local_png, nas_dir)
        print(f"Copied to {nas_dir}/")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sleep vs AI"
    header = ['rat', 'group', 'sleep_hours', 'pct_asleep', 'AI']
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append([row['rat'], row['group'], round(row['sleep_hours'], 3),
                   round(row['pct_asleep'], 2), round(row['AI'], 3)])
    ws.append([])
    for group, (r_val, p_val, n) in stats_by_group.items():
        ws.append([f'Pearson r ({group})', round(r_val, 4), 'p_value', round(p_val, 4), f'n={n}'])
    for col_idx, field in enumerate(header, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(14, len(field) + 2)
    local_xlsx = "/tmp/SleepHours_vs_AversionIndex.xlsx"
    wb.save(local_xlsx)
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Wrote {nas_dir}/SleepHours_vs_AversionIndex.xlsx")


if __name__ == '__main__':
    main()
