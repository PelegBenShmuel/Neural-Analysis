"""
Firing Rate 1 minute after a rat WAKES UP from a real, qualifying sleep
epoch -- Peleg's design, 2026-12-01, replacing the old 5min/75%-threshold
"sleep window" used by Window Compare (he explicitly didn't like reusing
that same window+threshold approach we'd already moved away from for
detecting sleep itself, see [[feedback_prefer_ground_truth_over_proxy]]).

Pipeline:
  1. Real sleep epochs via `find_sleep_epochs()` (sleep_epoch_detection.py)
     over the common 16.20h window, filtered to >=Nmin (Peleg's own
     example threshold today) -- no window/threshold arbitrariness in the
     sleep detection itself anymore.
  2. For each qualifying epoch, the point in time is its END (the moment
     the rat wakes up) -- the 1-minute window [epoch_end, epoch_end+60s]
     is when its post-wake Firing Rate is measured.
  3. Baseline = each region's population-mean Block 1 FR (already in
     FiringRateTotal.xlsx -- reused via block1_means_and_counts(), same
     "before learning" baseline convention as every other trajectory plot
     in this project). Y-axis is % change from that baseline (0% = no
     change from before learning).
  4. X-axis is EQUALLY SPACED (Peleg's request, 2026-12-01 -- real
     hours-since-LiCl are too unevenly spaced to read), tick labels show
     the real hour value. Includes the Block 1 baseline itself as point 0
     (0% by definition, also Peleg's request).

Split into `compute()` (the only part that reloads spike_times.npy/
spike_clusters.npy -- slow, ~1-2min) and `plot_from_saved()` (reads the
already-saved per-epoch xlsx + the CHEAP `load_taste_events_only` path for
Block 1's own timestamp -- no spike reload at all). Lesson learned the
hard way, same session: a pure plotting tweak (equal x-spacing, add the
baseline point) must never re-trigger a full spike reload just to get
Block 1's timestamp -- see [[feedback_no_script_duplication]]-adjacent
note in MS_buzcode_analysis.py's new `load_taste_events_only()`.

Usage (np_analysis):
  python fr_after_sleep_epoch.py [rat] [--epoch-min=N]           (full compute + plot)
  python fr_after_sleep_epoch.py [rat] --replot [--epoch-min=N]  (cheap: reread + replot only)
"""
import sys
import os

import numpy as np
import openpyxl
from openpyxl.styles import Font
import matplotlib.pyplot as plt

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import (ANIMALS, NAS_PELEG, assign_regions, copy_to_share_safely,
                                  derive_training_blocks, load_spike_sorted_data, load_taste_events_only)
from training_day_sleep_state_extraction import training_day_window
from training_day_response_phases import label_blocks
from sleep_pct_common_window import COMMON_START_H, COMMON_END_H
from sleep_epoch_detection import find_sleep_epochs
from firing_rate_total import firing_rate_of_window
from metric_sleep_trajectory import block1_means_and_counts
from fano_factor_total import RAT_KEYS
from plot_metric_block_trend import METRIC_CONFIG
from plot_fano_block_trend import SURFACE, PRIMARY_INK, SECONDARY_INK, MUTED_INK, GRIDLINE

POST_WAKE_WINDOW_S = 60  # 1 minute, Peleg's explicit request


def block1_baseline_point(rat, cfg, licl_time_s, baseline, baseline_counts):
    """Cheap -- only needs taste-event timestamps, never spike arrays."""
    _events_by_taste, all_events = load_taste_events_only(cfg)
    training_blocks = derive_training_blocks(all_events, licl_time_s)
    block_labels = label_blocks(training_blocks)
    block1_t0 = block_labels[0][1][0]
    block1_hour_since_licl = (block1_t0 - licl_time_s) / 3600

    rows = []
    for region in ('GC', 'S1'):
        if region in baseline:
            rows.append({
                'rat': rat, 'region': region, 'epoch_duration_min': None,
                'epoch_end_s': block1_t0, 'hour_since_licl': round(block1_hour_since_licl, 4),
                'n_units': baseline_counts[region], 'raw_fr_hz': round(baseline[region], 4),
                'pct_change_from_block1': 0.0,
            })
    return rows


def compute(rat, epoch_min):
    """The slow path -- reloads spike_times.npy/spike_clusters.npy. Only
    run this when the per-epoch FR values themselves need (re)computing."""
    metric_cfg = METRIC_CONFIG['fr']
    key = RAT_KEYS[rat]
    cfg = ANIMALS[key]
    licl_time_s = cfg['licl_time_s']

    window_start_s, _wend, _wh0, _wh1 = training_day_window(cfg, licl_time_s)
    common_start_s = window_start_s + COMMON_START_H * 3600
    common_end_s = window_start_s + COMMON_END_H * 3600
    epochs = find_sleep_epochs(key, time_range_s=(common_start_s, common_end_s))
    qualifying = [e for e in epochs if e['duration_min'] >= epoch_min]
    print(f"{rat}: {len(qualifying)} qualifying sleep epochs >= {epoch_min}min "
          f"(of {len(epochs)} total)")

    baseline, baseline_counts = block1_means_and_counts(metric_cfg, rat)

    (spike_times_samples, spike_clusters, sample_rate, good_clusters,
     _events_by_taste, _all_events) = load_spike_sorted_data(cfg)
    region_by_cluster = assign_regions(good_clusters, cfg, label_undefined=True)

    detail_rows = block1_baseline_point(rat, cfg, licl_time_s, baseline, baseline_counts)
    for epoch in qualifying:
        win_start = epoch['end_s']
        win_end = win_start + POST_WAKE_WINDOW_S
        values = {'GC': [], 'S1': []}
        for cid in good_clusters:
            region = region_by_cluster[cid]
            if region not in values:
                continue
            spikes = spike_times_samples[spike_clusters == cid] / sample_rate
            val = firing_rate_of_window(spikes, win_start, win_end)
            if val is not None:
                values[region].append(val)
        for region, vals in values.items():
            if vals and region in baseline and baseline[region]:
                raw_mean = np.mean(vals)
                pct_change = 100 * (raw_mean / baseline[region] - 1)
                hour_since_licl = (win_start - licl_time_s) / 3600
                detail_rows.append({
                    'rat': rat, 'region': region, 'epoch_duration_min': round(epoch['duration_min'], 2),
                    'epoch_end_s': win_start, 'hour_since_licl': round(hour_since_licl, 4),
                    'n_units': len(vals), 'raw_fr_hz': round(raw_mean, 4),
                    'pct_change_from_block1': round(pct_change, 4),
                })
    return detail_rows


def load_saved_rows(rat, nas_dir):
    local_xlsx = f"/tmp/FR_AfterSleepEpoch_{rat}_read.xlsx"
    import shutil
    shutil.copy(f"{nas_dir}/FR_AfterSleepEpoch_{rat}.xlsx", local_xlsx)
    wb = openpyxl.load_workbook(local_xlsx, data_only=True)
    ws = wb["FR After Sleep Epoch"]
    rows = list(ws.iter_rows(values_only=True))
    header, data = rows[0], rows[1:]
    idx = {name: i for i, name in enumerate(header)}
    return [{k: r[i] for k, i in idx.items()} for r in data]


def save_and_plot(rat, epoch_min, detail_rows, nas_dir):
    points = {'GC': [], 'S1': []}
    for row in detail_rows:
        points[row['region']].append((row['hour_since_licl'], row['pct_change_from_block1']))

    for region in ('GC', 'S1'):
        pts = sorted(points[region])
        if not pts:
            print(f"[SKIP] {rat} {region}: no qualifying points")
            continue
        real_hours, ys = zip(*pts)
        xs = list(range(len(pts)))  # equal spacing on the plot -- Peleg's request,
        # 2026-12-01: real hours-since-LiCl are too unevenly spaced to read;
        # tick LABELS still show the real hour value, only the plotted
        # position is now evenly spaced.

        fig, ax = plt.subplots(figsize=(8, 6))
        ax.set_facecolor(SURFACE)
        ax.axhline(0, color=GRIDLINE, linewidth=1, zorder=1)
        ax.scatter(xs, ys, s=80, color=PRIMARY_INK, zorder=3, edgecolors=SURFACE, linewidths=0.8)
        ax.plot(xs, ys, color=MUTED_INK, linewidth=1, alpha=0.5, zorder=2)
        ax.set_xticks(xs)
        ax.set_xticklabels([f"{h:.2f}" for h in real_hours], fontsize=9.5)
        ax.set_xlabel("hours since LiCl", fontsize=11, color=SECONDARY_INK)
        ax.set_ylabel("Firing Rate % change from Block 1 baseline", fontsize=11, color=SECONDARY_INK)
        ax.set_title(f"{rat} ({region}): FR 1min after waking from a >={epoch_min:.0f}min sleep epoch",
                     fontsize=12.5, color=PRIMARY_INK, loc='left', fontweight='medium', pad=12)
        ax.tick_params(colors=MUTED_INK)
        ax.margins(x=0.05)
        for spine in ('top', 'right'):
            ax.spines[spine].set_visible(False)
        for spine in ('left', 'bottom'):
            ax.spines[spine].set_color(GRIDLINE)
        fig.tight_layout()

        local_png = f"/tmp/FR_AfterSleepEpoch_{rat}_{region}.png"
        plt.savefig(local_png, dpi=150, facecolor=SURFACE, bbox_inches='tight')
        plt.close(fig)
        print(f"Wrote {local_png}")
        copy_to_share_safely(local_png, nas_dir)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "FR After Sleep Epoch"
    header = ['rat', 'region', 'epoch_duration_min', 'epoch_end_s', 'hour_since_licl',
              'n_units', 'raw_fr_hz', 'pct_change_from_block1']
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in sorted(detail_rows, key=lambda r: (r['region'], r['hour_since_licl'])):
        ws.append([row[h] for h in header])
    for col_idx, field in enumerate(header, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(14, len(field) + 2)
    local_xlsx = f"/tmp/FR_AfterSleepEpoch_{rat}.xlsx"
    wb.save(local_xlsx)
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Wrote {nas_dir}/FR_AfterSleepEpoch_{rat}.xlsx")


def main():
    args = sys.argv[1:]
    rat = 'MS09'
    epoch_min = 10
    replot = False
    for a in args:
        if a.startswith('--epoch-min='):
            epoch_min = float(a.split('=')[1])
        elif a == '--replot':
            replot = True
        else:
            rat = a

    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/FR After Sleep Epoch"
    os.makedirs(nas_dir, exist_ok=True)

    if replot:
        # Cheap path: reread the already-computed per-epoch values, only
        # refresh the Block 1 baseline point (also cheap -- event timestamps
        # only). No spike reload.
        metric_cfg = METRIC_CONFIG['fr']
        key = RAT_KEYS[rat]
        cfg = ANIMALS[key]
        licl_time_s = cfg['licl_time_s']
        baseline, baseline_counts = block1_means_and_counts(metric_cfg, rat)
        saved_rows = [r for r in load_saved_rows(rat, nas_dir) if r['epoch_duration_min'] is not None]
        baseline_rows = block1_baseline_point(rat, cfg, licl_time_s, baseline, baseline_counts)
        detail_rows = baseline_rows + saved_rows
    else:
        detail_rows = compute(rat, epoch_min)

    save_and_plot(rat, epoch_min, detail_rows, nas_dir)


if __name__ == '__main__':
    main()
