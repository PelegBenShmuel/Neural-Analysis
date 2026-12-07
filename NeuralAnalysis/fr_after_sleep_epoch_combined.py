"""
Combined cross-rat view of fr_after_sleep_epoch.py -- Peleg's request,
2026-12-01: one line per rat, per region (GC/S1 separate plots, standing
rule), FR % change from Block 1 after waking from each qualifying sleep
epoch.

X-axis is EPOCH INDEX (0 = Block 1 baseline, 1/2/3... = that rat's 1st/2nd/
3rd... qualifying sleep epoch in chronological order) -- NOT real
hours-since-LiCl, because each rat's epochs land at different real times;
an epoch-index axis is the only way to overlay rats meaningfully on one
plot. Rats have different epoch counts (3-15 at the >=10min threshold), so
lines stop at different x positions -- that's real, not a gap to fill.

Reads every rat's already-saved `FR_AfterSleepEpoch_<rat>.xlsx` (cheap, no
spike reload -- those are produced by fr_after_sleep_epoch.py's compute()
path, run once per rat).

Usage (np_analysis): python fr_after_sleep_epoch_combined.py [--epoch-min=N]
"""
import sys
import os

import openpyxl
from openpyxl.styles import Font
import matplotlib.pyplot as plt

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import NAS_PELEG, copy_to_share_safely
from fano_factor_total import RAT_KEYS, group_of
from fr_after_sleep_epoch import load_saved_rows
from plot_fano_block_trend import RAT_COLORS, SURFACE, PRIMARY_INK, SECONDARY_INK, MUTED_INK, GRIDLINE

assert len(RAT_COLORS) >= len(RAT_KEYS), "RAT_COLORS too short for RAT_KEYS -- see feedback_positional_zip_colors"
RAT_COLOR_MAP = dict(zip(RAT_KEYS, RAT_COLORS))  # stable per-rat color, never positional


def main():
    epoch_min = 10
    for a in sys.argv[1:]:
        if a.startswith('--epoch-min='):
            epoch_min = float(a.split('=')[1])

    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/FR After Sleep Epoch"

    per_rat_region_points = {}  # rat -> region -> sorted [(epoch_index, pct_change)]
    for rat in RAT_KEYS:
        try:
            rows = load_saved_rows(rat, nas_dir)
        except FileNotFoundError:
            print(f"[SKIP] {rat}: no saved FR_AfterSleepEpoch_{rat}.xlsx yet")
            continue
        by_region = {'GC': [], 'S1': []}
        for r in rows:
            by_region[r['region']].append((r['hour_since_licl'], r['pct_change_from_block1']))
        points = {}
        for region, pts in by_region.items():
            pts_sorted = sorted(pts)  # chronological order -> epoch index
            points[region] = [(i, h, v) for i, (h, v) in enumerate(pts_sorted)]
        per_rat_region_points[rat] = points

    for region in ('GC', 'S1'):
        fig, ax = plt.subplots(figsize=(10, 7))
        ax.set_facecolor(SURFACE)
        ax.axhline(0, color=GRIDLINE, linewidth=1.2, linestyle='--', zorder=1)

        handles, labels = [], []
        for rat in RAT_KEYS:
            if rat not in per_rat_region_points or region not in per_rat_region_points[rat]:
                continue
            pts = per_rat_region_points[rat][region]
            if not pts:
                continue
            xs, _hs, ys = zip(*pts)
            group = group_of(rat)
            linestyle = '-' if group == 'Experiment' else '--'
            line, = ax.plot(xs, ys, color=RAT_COLOR_MAP[rat], linestyle=linestyle,
                             marker='o', markersize=5, linewidth=1.8, label=f"{rat} ({group})")
            handles.append(line)
            labels.append(f"{rat} ({group})")

        ax.set_xlabel("sleep-epoch index (0 = Block 1 baseline)", fontsize=11, color=SECONDARY_INK)
        ax.set_ylabel("Firing Rate % change from Block 1 baseline", fontsize=11, color=SECONDARY_INK)
        ax.set_title(f"FR 1min after waking from a >={epoch_min:.0f}min sleep epoch — {region}, all rats",
                     fontsize=13, color=PRIMARY_INK, loc='left', fontweight='medium', pad=12)
        ax.legend(handles, labels, frameon=False, fontsize=9, labelcolor=SECONDARY_INK,
                  loc='center left', bbox_to_anchor=(1.01, 0.5))
        ax.tick_params(colors=MUTED_INK)
        ax.margins(x=0.03)
        for spine in ('top', 'right'):
            ax.spines[spine].set_visible(False)
        for spine in ('left', 'bottom'):
            ax.spines[spine].set_color(GRIDLINE)
        fig.tight_layout()

        local_png = f"/tmp/FR_AfterSleepEpoch_AllRats_{region}.png"
        plt.savefig(local_png, dpi=150, facecolor=SURFACE, bbox_inches='tight')
        plt.close(fig)
        print(f"Wrote {local_png}")
        copy_to_share_safely(local_png, nas_dir)

    # Combined underlying data, all rats -- standing rule, always save the
    # numbers behind a plot, not just the PNG.
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "FR After Sleep Epoch (All Rats)"
    header = ['rat', 'group', 'region', 'epoch_index', 'hour_since_licl', 'pct_change_from_block1']
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for rat in RAT_KEYS:
        if rat not in per_rat_region_points:
            continue
        for region in ('GC', 'S1'):
            for epoch_index, hour_since_licl, pct_change in per_rat_region_points[rat].get(region, []):
                ws.append([rat, group_of(rat), region, epoch_index, round(hour_since_licl, 4),
                           round(pct_change, 4)])
    for col_idx, field in enumerate(header, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(14, len(field) + 2)
    local_xlsx = "/tmp/FR_AfterSleepEpoch_AllRats.xlsx"
    wb.save(local_xlsx)
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Wrote {nas_dir}/FR_AfterSleepEpoch_AllRats.xlsx")


if __name__ == '__main__':
    main()
