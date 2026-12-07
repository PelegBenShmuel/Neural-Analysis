"""
Sucrose intake, single session immediately BEFORE the LiCl injection vs. the
single FIRST session immediately AFTER it -- Peleg's question, 2026-11-29:
did each rat drink more or less sugar right after the LiCl pairing?

No index/ratio computed here at first (Peleg initially rejected a derived
aversion metric earlier in this session, so this started as just the two raw
ml numbers and the direction). Since then, found 2026-11-29 in Gerbi,
Rahamim, Arieli, Worcel & Moran (2026), "Sex differences in taste neophobia
and conditioned aversion across fluid administration methods", Frontiers in
Behavioral Neuroscience, section 2.5.3, Equation 2 -- this lab's own
published Aversion Index:
    AI = 1 - (PostCTA / PreCTA)
where PostCTA = consumption on Day 5 (post-conditioning test day) and
PreCTA = consumption on Day 4 (pre-conditioning, before LiCl) -- exactly the
"after"/"before" pair already extracted here, so AI = 1 - after_ml/before_ml
per rat, no further normalization (no /2). Higher AI = stronger aversion.
Peleg asked (2026-11-29) to add this to the saved file.

"Before" = training_ml: the pre-injection voluntary sucrose-drinking reading
on Training day (Hab3 is water-only -- sucrose is introduced for the first
time on Training day, so there is no earlier sucrose baseline to use).
"After" = the single earliest voluntary sucrose-drinking reading recorded
strictly after the LiCl injection -- NOT a sum across the later
extinction-criterion sessions (that's test_ext_ml, used for a different
question earlier this session).

Two sources, by rat:
  - MS08, MS09, MS11, MS14, MS15, MS18, MS20: `Z:\\Mai\\np_data.xlsx`
    (Sheet1) -- training_ml/training_ml_time for "before"; test_ext_ml for
    "after" where its time column shows a single timestamp (not a summed
    multi-session total).
  - MS21, MS22, MS24, MS25: not usably in np_data.xlsx for this purpose --
    "after" value reconstructed from each rat's own raw `track.txt`
    (Z:\\Mai\\<rat>\\track.txt), taking the first sucrose reading strictly
    after the LiCl line, confirmed no other voluntary-drinking entry falls
    in between.

Known gaps/flags (not resolved, don't silently pick one):
  - MS14: no test_ext_ml_time recorded in np_data.xlsx, so it isn't fully
    confirmed this is really the first post-injection session (could be
    later/summed).
  - MS18: track.txt notes the recording froze mid-drinking-session that day,
    restarted, ran an IOC session, then "continued with additional ext
    drinking at 11:30" -- unclear whether the logged 9.00ml is only the
    pre-freeze partial reading or includes the 11:30 continuation too.

Usage (np_analysis or peleg_env): python sucrose_before_after_licl.py
"""
import os
import sys

import openpyxl
from openpyxl.styles import Font

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import NAS_PELEG, copy_to_share_safely
from fano_factor_total import group_of

# rat -> (before_ml, after_ml, source, note)
DATA = {
    'MS08': (14.00, 0.10, 'np_data.xlsx', ''),
    'MS09': (18.00, 6.00, 'np_data.xlsx', ''),
    'MS11': (5.70,  1.70, 'np_data.xlsx', ''),
    'MS14': (9.50,  6.50, 'np_data.xlsx',
             'no test_ext_ml_time recorded -- not fully confirmed this is the first '
             'post-injection session, not a later/summed one'),
    'MS15': (10.00, 6.00, 'np_data.xlsx', ''),
    'MS18': (14.00, 9.00, 'np_data.xlsx + track.txt',
             'recording froze mid-drinking-session that day, restarted, ran an IOC '
             'session, then "continued with additional ext drinking at 11:30" -- unclear '
             'if the logged 9.00ml is the pre-freeze partial reading alone or includes '
             'the 11:30 continuation'),
    'MS20': (14.00, 12.00, 'np_data.xlsx', ''),
    'MS21': (12.51, 2.54, 'track.txt (reconstructed)',
             '3/3/26 "s 9:47 ... = 2.54ml" (rec ~48:52) -- first voluntary reading after '
             'injection (rec ~25:23); confirmed nothing in between'),
    'MS22': (11.00, 6.00, 'track.txt (reconstructed)',
             '23/4/26 "test: suc: 57.25-51.1 = 6" -- first of 3 readings logged that day'),
    'MS24': (11.90, 4.80, 'track.txt (reconstructed)',
             '2/7/26 "text & ext: suc: 58.98-54.13 = 4.8ml"'),
    'MS25': (11.80, 5.50, 'track.txt (reconstructed)',
             '30/7/26 "test: suc(9:35): 66.68-61.18 = 5.5ml"'),
    'MS23': (9.00, 4.00, 'track.txt (reconstructed)',
             '14/5/26 "test & ext: suc: 59.45-55.31 = 4" -- first of 2 readings that day, '
             'clean/unambiguous. GROUP NOT ASSIGNED -- np_data.xlsx itself flags '
             '"Group not assigned yet (per LAB_NOTES.md)"; excluded from project RAT_KEYS '
             'for an unrelated reason (no gc_bounds_um), so group_of() would wrongly '
             'default it to Experiment -- do not use that default for this rat.'),
}


def main():
    nas_dir = f"{NAS_PELEG}/CrossRatAnalysis/Drinking & Aversion Index"
    os.makedirs(nas_dir, exist_ok=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sucrose Before-After LiCl"
    header = ['rat', 'group', 'before_ml', 'after_ml', 'direction', 'pct_change', 'AI', 'source', 'note']
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for rat, (before, after, source, note) in DATA.items():
        direction = 'less' if after < before else ('more' if after > before else 'same')
        pct_change = round(100 * (after - before) / before, 1)
        ai = round(1 - after / before, 3)
        # MS23 has no real group assignment (np_data.xlsx itself says so) --
        # group_of()'s "not in CONTROL_RATS -> Experiment" fallback would be
        # silently wrong here, so special-case it rather than call group_of().
        group = 'Unassigned' if rat == 'MS23' else group_of(rat)
        ws.append([rat, group, before, after, direction, pct_change, ai, source, note])
    widths = [10, 12, 11, 11, 11, 12, 8, 28, 80]
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w

    ws_ai = wb.create_sheet("AI Formula Source")
    ai_lines = [
        "AI = 1 - (PostCTA / PreCTA)",
        "PostCTA = consumption on Day 5 (post-conditioning test day) = 'after_ml' here",
        "PreCTA = consumption on Day 4 (pre-conditioning, before LiCl) = 'before_ml' here",
        "Higher AI = stronger aversion. No further normalization (no /2).",
        "",
        "Source: Gerbi R, Rahamim O, Arieli E, Worcel A, Moran A (2026),",
        "\"Sex differences in taste neophobia and conditioned aversion across",
        "fluid administration methods\", Frontiers in Behavioral Neuroscience,",
        "10.3389/fnbeh.2026.1761664, section 2.5.3, Equation 2.",
    ]
    for line in ai_lines:
        ws_ai.append([line])
    ws_ai.column_dimensions['A'].width = 90

    local_xlsx = "/tmp/SucroseBeforeAfterLiCl.xlsx"
    wb.save(local_xlsx)
    print(f"Wrote {local_xlsx}")
    copy_to_share_safely(local_xlsx, nas_dir)
    print(f"Copied to {nas_dir}/SucroseBeforeAfterLiCl.xlsx")


if __name__ == '__main__':
    main()
