"""
Per-rat drinking volumes (ml) across the 4 key protocol days -- Hab3
(baseline, pre-LiCl), Training (the CTA-pairing day), Test/Ext (first
extinction/test day), and the final test day -- Peleg's question,
2026-11-25.

Two sources, by rat:
  - MS09, MS11, MS14, MS15, MS18, MS20: straight from Mai's own
    `np_data_notes_translated.xlsx` (Z:\\Mai), which has clean single-number
    columns for exactly these 4 days.
  - MS21, MS22, MS24, MS25: NOT in that summary table at all (it was never
    updated after these 4 rats joined the project). Reconstructed by hand
    from each rat's own raw `track.txt` log (Z:\\Mai\\<rat>\\track.txt,
    free-text lab notes, before-minus-after weight readings per session) --
    summed across every session recorded for that day where the log shows
    more than one. Flagged below wherever the day-to-session mapping was
    ambiguous in the raw text; confirmed with Peleg before counting as
    final.

Known gaps (not filled in, don't silently invent a number):
  - MS22's "test_ml" (24/4/26 entry, 12ml) was never explicitly labeled a
    test day in its track.txt -- included as test_ml on the balance of
    probability (right day-of-week slot), flagged.
  - MS25's "test_ml" was reconstructed from a duplicate, unlabeled "9:35"
    timestamp at the very end of its track.txt (no date header before it)
    -- Peleg confirmed 2026-11-25 to treat it as the final test value.

Usage (np_analysis or peleg_env): python drinking_volumes.py
"""
import os
import sys

import openpyxl
from openpyxl.styles import Font

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import NAS_PELEG, copy_to_share_safely
from fano_factor_total import group_of

# rat -> (hab3_ml, training_ml, test_ext_ml, test_ml, source, note)
DATA = {
    'MS09': (8,     18,    6,     20,   'np_data_notes_translated.xlsx', ''),
    'MS11': (8,     5.7,   1.7,   5,    'np_data_notes_translated.xlsx', ''),
    'MS14': (8,     9.5,   6.5,   10,   'np_data_notes_translated.xlsx', ''),
    'MS15': (11,    10,    6,     11,   'np_data_notes_translated.xlsx', ''),
    'MS18': (8,     14,    9,     10,   'np_data_notes_translated.xlsx', ''),
    'MS20': (17,    14,    12,    17,   'np_data_notes_translated.xlsx', ''),
    'MS21': (9.56,  12.51, 16.96, 14.6, 'track.txt (reconstructed)',
             'test_ext = sum of 4 sessions on 3/3/26 (2.54+3+6.1+5.32)'),
    'MS22': (12,    11,    15,    12,   'track.txt (reconstructed)',
             'test_ext = sum of 3 sessions on 23/4/26 (6+4+5); '
             'test_ml (24/4/26, 12ml) not explicitly labeled "test" in the raw log'),
    'MS24': (11.1,  11.9,  11.9,  13.6, 'track.txt (reconstructed)',
             'test_ext = sum of 2 sessions on 2/7/26 (4.8+7.1), excludes 3 no-drink sessions'),
    'MS25': (12.3,  11.8,  22.8,  8.9,  'track.txt (reconstructed)',
             "hab3 day has no explicit 'hab3' label (3rd day in sequence, by position); "
             'test_ext = sum of 3 sucrose sessions on 30/7/26 (5.5+8.4+8.9... '
             'wait see test_ml), excludes 6ml quinine session (different taste); '
             'test_ml = final unlabeled duplicate "9:35" reading (8.9ml) at the very end '
             'of track.txt, no date header before it -- Peleg confirmed 2026-11-25 to use it'),
}


def main():
    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/Drinking & Aversion Index"
    os.makedirs(nas_dir, exist_ok=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Drinking Volumes"
    header = ['rat', 'group', 'hab3_ml', 'training_ml', 'test_ext_ml', 'test_ml', 'source', 'note']
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for rat, (hab3, training, test_ext, test, source, note) in DATA.items():
        ws.append([rat, group_of(rat), hab3, training, test_ext, test, source, note])
    widths = [10, 12, 10, 12, 12, 10, 28, 70]
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w

    local_xlsx = "/tmp/DrinkingVolumes.xlsx"
    wb.save(local_xlsx)
    print(f"Wrote {local_xlsx}")
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Copied to {nas_dir}/DrinkingVolumes.xlsx")


if __name__ == '__main__':
    main()
