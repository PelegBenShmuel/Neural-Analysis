"""
Sleep-epoch duration distribution, per rat -- Peleg's request, 2026-11-29.
One histogram panel per rat (common 16.20h window, same scope as
sleep_epochs_all_rats.py -- reuses find_sleep_epochs(), no recomputation of
the per-second logic), shared x-axis/bins across panels so shapes are
directly comparable; y-axis (count) left per-panel since total epoch count
varies a lot rat to rat (134-403).

Usage (np_analysis): python plot_sleep_epoch_distribution.py
"""
import sys
import os

import numpy as np
import matplotlib.pyplot as plt

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import ANIMALS, NAS_PELEG, copy_to_share_safely
from training_day_sleep_state_extraction import training_day_window
from sleep_pct_common_window import COMMON_START_H, COMMON_END_H
from sleep_epoch_detection import find_sleep_epochs
from fano_factor_total import RAT_KEYS, group_of
from plot_fano_block_trend import SURFACE, PRIMARY_INK, SECONDARY_INK, MUTED_INK, GRIDLINE
from plot_metric_group_trend import GROUP_COLORS

BIN_EDGES = np.arange(0, 42, 2)  # 0-40min, 2min bins -- covers MS24's 37.32min max


def main():
    fig, axes = plt.subplots(2, 5, figsize=(20, 8), sharex=True, sharey=True)
    fig.patch.set_facecolor(SURFACE)

    for ax, (rat, key) in zip(axes.flat, RAT_KEYS.items()):
        cfg = ANIMALS[key]
        window_start_s, _wend, _wh0, _wh1 = training_day_window(cfg, cfg['licl_time_s'])
        common_start_s = window_start_s + COMMON_START_H * 3600
        common_end_s = window_start_s + COMMON_END_H * 3600
        epochs = find_sleep_epochs(key, time_range_s=(common_start_s, common_end_s))
        durations = np.array([e['duration_min'] for e in epochs])

        group = group_of(rat)
        color = GROUP_COLORS[group]
        ax.set_facecolor(SURFACE)
        weights = np.full(len(durations), 1 / len(durations))
        ax.hist(durations, bins=BIN_EDGES, weights=weights, color=color, edgecolor=SURFACE,
                linewidth=0.8, zorder=3)
        ax.set_title(f"{rat} ({group}) — n={len(epochs)}", fontsize=11, color=PRIMARY_INK,
                     loc='left', fontweight='medium')
        ax.annotate(f"median={np.median(durations):.1f}min\nmax={durations.max():.1f}min",
                    xy=(0.97, 0.95), xycoords='axes fraction', ha='right', va='top',
                    fontsize=8.5, color=MUTED_INK)
        ax.tick_params(colors=MUTED_INK, labelsize=8.5)
        for spine in ('top', 'right'):
            ax.spines[spine].set_visible(False)
        for spine in ('left', 'bottom'):
            ax.spines[spine].set_color(GRIDLINE)
        ax.margins(x=0)

    for ax in axes[1, :]:
        ax.set_xlabel("epoch duration (min)", fontsize=9.5, color=SECONDARY_INK)
    for ax in axes[:, 0]:
        ax.set_ylabel("fraction of epochs", fontsize=9.5, color=SECONDARY_INK)
    axes[0, 0].yaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(xmax=1))

    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in GROUP_COLORS.values()]
    fig.legend(handles, GROUP_COLORS.keys(), loc='upper center', ncol=2, frameon=False,
               fontsize=11, labelcolor=SECONDARY_INK, bbox_to_anchor=(0.5, 1.02))
    fig.suptitle("Sleep-epoch duration distributions, per rat (common 16.20h window)",
                 fontsize=14, color=PRIMARY_INK, y=1.07, x=0.01, ha='left', fontweight='medium')
    fig.tight_layout()

    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/Sleep"
    os.makedirs(nas_dir, exist_ok=True)
    local_png = "/tmp/SleepEpochDuration_Distribution_AllRats.png"
    plt.savefig(local_png, dpi=150, facecolor=SURFACE, bbox_inches='tight')
    print(f"Wrote {local_png}")
    copy_to_share_safely(local_png, nas_dir)
    print(f"Copied to {nas_dir}/")


if __name__ == '__main__':
    main()
