"""
Experiment vs. Control statistics for the normalized Block1-7 trend --
Anan Moran's explicit instruction, relayed by Peleg 2026-11-25: check
normality first, then use a (mixed) two-way ANOVA if normal, or
Kruskal-Wallis if not.

Reuses plot_metric_group_trend.py's own per-rat normalized values (no
recomputation). Per region (GC, S1):
  - Shapiro-Wilk on the fitted model's residuals (pooled across all
    (rat, block) rows -- n=42 for GC, n=56 for S1, same residuals the
    naive OLS and mixed ANOVA share since both fit the same group*block
    fixed-effects structure) -- this is the actual gate Anan asked for.
  - Naive two-way ANOVA: group (Experiment/Control) x block (1-7), on
    every (rat, block) normalized value, via statsmodels OLS. Kept for
    direct comparison against the mixed version below -- this is
    pseudoreplicated (treats each rat's 7 blocks as 7 independent
    observations; the project's own standing caution that rat is the
    true unit of replication, not the pooled observation, applies here
    too -- see project_neural_changes_training_day_2026_10 memory).
  - Proper two-way REPEATED-MEASURES (mixed) ANOVA, via pingouin's
    mixed_anova (between=group, within=block, subject=rat) -- this is
    what Peleg and Anan actually meant by "two-way repeated measures":
    it knows each rat's 7 blocks belong together, so it separates
    between-rat variance from within-rat residual variance instead of
    pooling them. Reports group, block, and group x block (interaction),
    plus a Greenhouse-Geisser-corrected p for block/interaction when
    Mauchly's sphericity test fails (common with only 7 repeated levels).
    This is the result to report when the Shapiro-Wilk gate passes.
  - Kruskal-Wallis per block: the non-parametric alternative -- used
    when the Shapiro-Wilk gate fails. With exactly 2 groups this is
    mathematically equivalent to a Mann-Whitney U per block -- 7
    independent tests per region, so this is reported per-block with an
    explicit multiple-comparisons caveat, not as one combined p-value
    (Kruskal-Wallis itself has no standard two-way/repeated-measures
    form -- this is the best available non-parametric fallback).

Usage (np_analysis): python group_trend_stats.py <fano|fr|cv>
"""
import sys
import os

import numpy as np
import pandas as pd
import openpyxl
from openpyxl.styles import Font
from scipy.stats import kruskal, shapiro
from statsmodels.formula.api import ols
from statsmodels.stats.anova import anova_lm
import pingouin as pg

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import copy_to_share_safely
from plot_metric_block_trend import METRIC_CONFIG, load_region_rows
from plot_metric_group_trend import normalized_per_rat


def main():
    args = sys.argv[1:]
    metric = args[0] if args else 'fano'
    if metric not in METRIC_CONFIG:
        raise SystemExit(f"Unknown metric '{metric}'. Known: {list(METRIC_CONFIG)}")
    metric_cfg = METRIC_CONFIG[metric]

    anova_rows = []
    mixed_rows = []
    kw_rows = []
    normality_rows = []
    for region in ('GC', 'S1'):
        by_rat = load_region_rows(metric_cfg, region, min_units=1)
        per_rat = normalized_per_rat(by_rat)

        long_rows = []
        for rat, (group, vals) in per_rat.items():
            for block_i, v in enumerate(vals, start=1):
                if not np.isnan(v):
                    long_rows.append({'rat': rat, 'group': group, 'block': block_i, 'value': v})
        df = pd.DataFrame(long_rows)

        print(f"\n=== {region} ({metric_cfg['display_name']}) ===")
        n_exp = df[df.group == 'Experiment'].rat.nunique()
        n_ctrl = df[df.group == 'Control'].rat.nunique()
        print(f"Rats: Experiment n={n_exp}, Control n={n_ctrl}")

        # Two-way ANOVA -- group x block, on every (rat, block) normalized
        # value. Pseudoreplicated (see module docstring) -- read with that
        # in mind, especially with Control n=2-3.
        model = ols('value ~ C(group) * C(block)', data=df).fit()

        # Normality gate Anan asked for, 2026-11-25: Shapiro-Wilk on the
        # fitted model's residuals (same fixed-effects structure the naive
        # and mixed ANOVA both share) -- decides which result below to
        # actually trust/report.
        shap_stat, shap_p = shapiro(model.resid)
        is_normal = shap_p > 0.05
        recommended = "Mixed ANOVA" if is_normal else "Kruskal-Wallis"
        print(f"\nShapiro-Wilk on model residuals (n={len(model.resid)}): "
              f"W={shap_stat:.3f}, p={shap_p:.4f} -> {'normal' if is_normal else 'NOT normal'} "
              f"-> use {recommended}")
        normality_rows.append({'region': region, 'n_residuals': len(model.resid), 'W': shap_stat,
                                'p_value': shap_p, 'normal': is_normal, 'recommended_test': recommended})

        table = anova_lm(model, typ=2)
        print("\nNaive two-way ANOVA (group x block, pseudoreplicated -- see caveat above):")
        print(table)
        for source in table.index:
            if source == 'Residual':
                continue
            anova_rows.append({
                'region': region, 'source': source,
                'F': table.loc[source, 'F'], 'p_value': table.loc[source, 'PR(>F)'],
            })

        # Proper two-way repeated-measures (mixed) ANOVA -- rat as subject,
        # block as the within-subject factor, group as the between-subject
        # factor. This is the version that actually knows a rat's 7 blocks
        # belong together.
        mixed = pg.mixed_anova(data=df, dv='value', within='block', between='group', subject='rat')
        print("\nTwo-way REPEATED-MEASURES (mixed) ANOVA (rat as subject):")
        print(mixed.to_string())
        for _, row in mixed.iterrows():
            mixed_rows.append({
                'region': region, 'source': row['Source'], 'F': row['F'], 'p_value': row['p_unc'],
                'p_GG_corrected': row.get('p_GG_corr', np.nan),
                'sphericity_ok': row.get('sphericity', np.nan),
            })

        # Kruskal-Wallis per block (= Mann-Whitney U with exactly 2 groups).
        # Block 1 skipped -- it's the normalization anchor, so every rat's
        # own value there is exactly 100% by construction (not just
        # approximately: x/x is always exactly 1.0 in IEEE754). Comparing
        # groups at block 1 is meaningless -- there is no real variance to
        # test. Found 2026-11-25 when this crashed outright for CV
        # ("All numbers are identical in kruskal"); for Fano/FR it happened
        # not to crash only because of an incidental floating-point rounding
        # mismatch in the (100 * m) / baseline computation for one or two
        # rats -- that "H" was never a real finding either, just rounding
        # noise, so it's correctly excluded here too, not just patched to
        # avoid the crash.
        print("\nKruskal-Wallis per block (Experiment vs Control; Block 1 skipped, always ~100%):")
        for block_i in range(2, 8):
            block_df = df[df.block == block_i]
            exp_vals = block_df[block_df.group == 'Experiment'].value.values
            ctrl_vals = block_df[block_df.group == 'Control'].value.values
            if len(exp_vals) < 1 or len(ctrl_vals) < 1:
                continue
            stat, p = kruskal(exp_vals, ctrl_vals)
            note = "significant (p<0.05)" if p < 0.05 else ""
            print(f"  Block {block_i}: H={stat:.3f}, p={p:.4g} {note}")
            kw_rows.append({'region': region, 'block_index': block_i, 'n_experiment': len(exp_vals),
                             'n_control': len(ctrl_vals), 'H_statistic': stat, 'p_value': p, 'note': note})

    print("\n=== Final recommendation (Anan's rule: normal -> Mixed ANOVA, else Kruskal-Wallis) ===")
    for row in normality_rows:
        print(f"  {row['region']}: {'normal' if row['normal'] else 'NOT normal'} "
              f"(Shapiro p={row['p_value']:.4f}) -> use {row['recommended_test']}")

    print("\nCaveats: (1) the naive two-way ANOVA pools each rat's 7 blocks as if independent -- "
          "true pseudoreplication, kept only for comparison against the mixed version; "
          "(2) the per-block Kruskal-Wallis runs 7 tests per region (14 total) with no "
          "multiple-comparisons correction; (3) Control n=2-3 rats is small for any of these "
          "tests' assumptions, including the mixed ANOVA's and the Shapiro-Wilk gate itself. "
          "Read all of this as exploratory.")

    xlsx_path = f"{metric_cfg['xlsx_dir']}/{metric_cfg['xlsx_name']}"
    wb = openpyxl.load_workbook(xlsx_path)
    for sheet_name, rows, header in [
        ("Group Trend Normality Gate", normality_rows,
         ['region', 'n_residuals', 'W', 'p_value', 'normal', 'recommended_test']),
        ("Group Trend Two-way ANOVA", anova_rows, ['region', 'source', 'F', 'p_value']),
        ("Group Trend Mixed ANOVA", mixed_rows,
         ['region', 'source', 'F', 'p_value', 'p_GG_corrected', 'sphericity_ok']),
        ("Group Trend Kruskal-Wallis", kw_rows,
         ['region', 'block_index', 'n_experiment', 'n_control', 'H_statistic', 'p_value', 'note']),
    ]:
        if sheet_name in wb.sheetnames:
            del wb[sheet_name]
        ws = wb.create_sheet(sheet_name)
        ws.append(header)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append([None if (isinstance(row[f], float) and np.isnan(row[f]))
                       else (round(row[f], 6) if isinstance(row[f], float) else row[f])
                       for f in header])
        for col_idx, field in enumerate(header, start=1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(14, len(field) + 2)

    local_xlsx = f"/tmp/{metric_cfg['xlsx_name']}"
    wb.save(local_xlsx)
    copy_to_share_safely(local_xlsx, metric_cfg['xlsx_dir'])
    print(f"\nAdded 'Group Trend Normality Gate', 'Group Trend Two-way ANOVA', "
          f"'Group Trend Mixed ANOVA', and 'Group Trend Kruskal-Wallis' sheets to {xlsx_path}")


if __name__ == '__main__':
    main()
