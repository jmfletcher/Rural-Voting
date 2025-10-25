"""
Statistical Analysis Script
===========================

This script performs descriptive and inferential statistical analyses on the
county‑level voting panel produced by the data manager.  It computes
weighted Republican vote shares across a variety of groupings and
estimates linear regression models to examine how Republican support has
changed over time by rurality category.

Outputs
-------
* ``out/tables/T2_descriptive_statistics.csv`` – summary statistics of
  weighted Republican vote shares by office, rurality category and
  decade/region.
* ``out/tables/T3_regression_results.csv`` – coefficient estimates
  from OLS regressions of Republican vote share on year and rurality.
* ``validation_log.txt`` – log file documenting steps taken in this
  analysis.

"""

import pandas as pd
import numpy as np
import statsmodels.api as sm
import statsmodels.formula.api as smf
from pathlib import Path

# Paths
HERE = Path(__file__).resolve().parent
DATA_CLEAN = HERE.parent / 'data_clean'
OUTPUT_TABLES = HERE.parent / 'out' / 'tables'
DOCS = HERE.parent / 'docs'

def weighted_mean(data: pd.DataFrame, value_col: str, weight_col: str) -> float:
    """Compute weighted mean, ignoring missing values."""
    d = data[value_col]
    w = data[weight_col]
    mask = d.notna() & w.notna()
    if mask.sum() == 0:
        return np.nan
    return np.average(d[mask], weights=w[mask])


def compute_descriptive_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Compute descriptive statistics.

    Returns a long table with columns describing the grouping and the
    weighted Republican share.
    """
    results = []
    # Overall by office and rural_category
    for office, g_office in df.groupby('office'):
        for cat, g_cat in g_office.groupby('rural_category'):
            mean_share = weighted_mean(g_cat, 'rep_share', 'votes_total')
            results.append({
                'grouping': 'overall',
                'office': office,
                'category': cat,
                'period_or_region': 'all',
                'weighted_rep_share': mean_share
            })
    # By decade
    df['decade'] = (df['year'] // 10) * 10
    for (office, cat, decade), group in df.groupby(['office', 'rural_category', 'decade']):
        mean_share = weighted_mean(group, 'rep_share', 'votes_total')
        results.append({
            'grouping': 'decade',
            'office': office,
            'category': cat,
            'period_or_region': int(decade),
            'weighted_rep_share': mean_share
        })
    # By region
    for (office, cat, region), group in df.groupby(['office', 'rural_category', 'census_region']):
        mean_share = weighted_mean(group, 'rep_share', 'votes_total')
        results.append({
            'grouping': 'region',
            'office': office,
            'category': cat,
            'period_or_region': region,
            'weighted_rep_share': mean_share
        })
    return pd.DataFrame(results)


def run_regressions(df: pd.DataFrame) -> pd.DataFrame:
    """Run OLS regressions for each office.

    The dependent variable is Republican vote share.  The model is:

        rep_share ~ year + C(rural_category) + year:C(rural_category)

    weighted by total votes.  Returns a DataFrame of coefficients and
    p‑values.
    """
    records = []
    for office, d in df.groupby('office'):
        # Drop missing categories or missing shares
        d_mod = d.dropna(subset=['rep_share', 'votes_total', 'rural_category'])
        # Convert year to numeric
        d_mod['year_centered'] = d_mod['year'] - d_mod['year'].mean()
        # Fit weighted least squares
        formula = 'rep_share ~ year_centered + C(rural_category) + year_centered:C(rural_category)'
        # Use weights to adjust heteroscedasticity
        wls_model = smf.wls(formula, data=d_mod, weights=d_mod['votes_total'])
        fit = wls_model.fit()
        # Extract results
        for param, value in fit.params.items():
            pval = fit.pvalues.get(param, np.nan)
            records.append({
                'office': office,
                'term': param,
                'estimate': value,
                'p_value': pval
            })
    return pd.DataFrame(records)


def main():
    # Load merged data
    merged_path = DATA_CLEAN / 'county_year_voting_merged.csv'
    df = pd.read_csv(merged_path)
    # Compute descriptive stats
    desc = compute_descriptive_stats(df)
    desc_path = OUTPUT_TABLES / 'T2_descriptive_statistics.csv'
    desc.to_csv(desc_path, index=False)
    # Run regressions
    regs = run_regressions(df)
    reg_path = OUTPUT_TABLES / 'T3_regression_results.csv'
    regs.to_csv(reg_path, index=False)
    # Write validation log
    log_path = HERE.parent / 'validation_log.txt'
    with open(log_path, 'w') as log:
        log.write('Analysis completed successfully.\n')
        log.write(f'{len(df)} rows processed.\n')
        log.write(f'Descriptive statistics written to {desc_path}.\n')
        log.write(f'Regression results written to {reg_path}.\n')
    print(f"Descriptive statistics saved to {desc_path}")
    print(f"Regression results saved to {reg_path}")
    print(f"Validation log saved to {log_path}")


if __name__ == '__main__':
    main()