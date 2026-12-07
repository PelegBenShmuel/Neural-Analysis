"""
Natural sleep-epoch summary across all rats, common window -- Peleg's
request, 2026-11-29. Reuses `find_sleep_epochs()` from
sleep_epoch_detection.py (no recomputation of the per-second logic) over
the project's established common 16.20h window (0.95h-17.15h since each
rat's own 9AM -- see sleep_pct_common_window.py), which in wall-clock terms
is roughly 9:57AM to 2:09AM the next day.

Usage (np_analysis): python sleep_epochs_all_rats.py
"""
import sys
import os

import numpy as np
import openpyxl
from openpyxl.styles import Font

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import ANIMALS, NAS_PELEG, copy_to_share_safely
from training_day_sleep_state_extraction import training_day_window
from sleep_pct_common_window import COMMON_START_H, COMMON_END_H
from sleep_epoch_detection import find_sleep_epochs
from fano_factor_total import RAT_KEYS, group_of

CUTOFFS = [10, 20, 30]


def main():
    window_total_min = (COMMON_END_H - COMMON_START_H) * 60
    rows = []
    for rat, key in RAT_KEYS.items():
        cfg = ANIMALS[key]
        window_start_s, _wend, _wh0, _wh1 = training_day_window(cfg, cfg['licl_time_s'])
        common_start_s = window_start_s + COMMON_START_H * 3600
        common_end_s = window_start_s + COMMON_END_H * 3600

        epochs = find_sleep_epochs(key, time_range_s=(common_start_s, common_end_s))
        durations = np.array([e['duration_min'] for e in epochs])

        row = {
            'rat': rat, 'group': group_of(rat),
            'n_epochs': len(epochs),
            'sleep_min': round(durations.sum(), 1),
            'sleep_h': round(durations.sum() / 60, 2),
            'pct_of_window': round(100 * durations.sum() / window_total_min, 1),
            'mean_epoch_min': round(durations.mean(), 2),
            'median_epoch_min': round(float(np.median(durations)), 2),
            'max_epoch_min': round(durations.max(), 2),
        }
        for c in CUTOFFS:
            row[f'n_epochs_ge_{c}min'] = int((durations >= c).sum())
        rows.append(row)
        print(f"{rat}: {row}")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sleep Epochs"
    header = (['rat', 'group', 'n_epochs', 'sleep_min', 'sleep_h', 'pct_of_window',
               'mean_epoch_min', 'median_epoch_min', 'max_epoch_min']
              + [f'n_epochs_ge_{c}min' for c in CUTOFFS])
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append([row[h] for h in header])
    for col_idx, field in enumerate(header, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(14, len(field) + 2)

    ws2 = wb.create_sheet("Window Info")
    ws2.append(['common_start_h_since_9am', 'common_end_h_since_9am', 'window_duration_h',
                'wall_clock_start', 'wall_clock_end'])
    for cell in ws2[1]:
        cell.font = Font(bold=True)
    ws2.append([COMMON_START_H, COMMON_END_H, round(window_total_min / 60, 2),
                '9:57 AM', '2:09 AM (next day)'])
    ws2.column_dimensions['A'].width = 24
    ws2.column_dimensions['B'].width = 24
    ws2.column_dimensions['C'].width = 20
    ws2.column_dimensions['D'].width = 18
    ws2.column_dimensions['E'].width = 20

    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/Sleep"
    os.makedirs(nas_dir, exist_ok=True)
    local_xlsx = "/tmp/SleepEpochs_AllRats.xlsx"
    wb.save(local_xlsx)
    print(f"\nWrote {local_xlsx}")
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Copied to {nas_dir}/SleepEpochs_AllRats.xlsx")


if __name__ == '__main__':
    main()
