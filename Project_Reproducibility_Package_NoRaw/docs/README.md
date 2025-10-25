# Project Reproducibility Package

This repository contains data, code and documentation for the project **“Differences in voting patterns between rural, urban and suburban voters, 1960–present.”**  The package is organised according to a reproducible workflow with separate agents responsible for research, data collection, analysis, visualization and reporting.

## Directory Structure

| Directory | Contents |
|----------|---------|
| `data_raw/` | Raw input files, including county‑level election returns and rurality codes. |
| `data_clean/` | Harmonised datasets produced by the data manager (e.g., `county_year_voting_merged.csv`). |
| `out/tables/` | CSV tables with descriptive statistics and regression results. |
| `out/figures/` | PNG figures summarising weighted Republican vote shares by rurality category. |
| `scripts/` | Python scripts used to clean the data (`data_manager_20251025.py`), perform statistical analysis (`analysis_20251025.py`) and generate visualisations (`maps_20251025.py`). |
| `docs/` | Reports, literature summaries, bibliographic files and this README. |

## Reproducing the Analysis

1. **Install dependencies** – The scripts require Python 3 with the packages `pandas`, `numpy`, `statsmodels` and `matplotlib`.  All are available in the environment used to run this project.

2. **Data preparation** – Run the data manager script:

   ```bash
   python3 scripts/data_manager_20251025.py
   ```

   This ingests the raw election files in `data_raw/`, standardises FIPS codes, merges the data with RUCC rurality classifications, assigns rurality transition categories, adds census region labels and writes the harmonised dataset to `data_clean/county_year_voting_merged.csv`.  It also produces summary counts of rural categories (`out/tables/T1_rural_category_counts.csv`) and logs data issues to `docs/data_issues_report.md`.

3. **Statistical analysis** – Run the analysis script:

   ```bash
   python3 scripts/analysis_20251025.py
   ```

   This computes weighted Republican vote shares by office, rurality category, decade and region, saving the results as `out/tables/T2_descriptive_statistics.csv`.  It also fits weighted OLS models of vote share on year and rurality and saves coefficients and p‑values as `out/tables/T3_regression_results.csv`.  A validation log is appended to `validation_log.txt`.

4. **Visualisation** – Generate figures:

   ```bash
   python3 scripts/maps_20251025.py
   ```

   The script produces line plots of weighted Republican vote share over time for each office and rurality category, saving them in `out/figures/`.

## Notes and Limitations

* The RUCC classifications begin in 1970.  For years prior to 1970 the earliest available classification for each county is applied.
* Geospatial maps of voting patterns were not produced because geospatial libraries (e.g., geopandas, shapely) were unavailable in the execution environment.  Instead, the visualisation script provides trend plots summarising temporal patterns.
* Rurality categories are derived from the USDA’s rural–urban continuum codes.  The categories “remained rural,” “remained non‑rural,” “changed to rural,” “changed to non‑rural” and “mixed” capture transitions between rural and non‑rural statuses from 1960 to 2020.

## References

See `docs/references_endnote.enw` for complete bibliographic details.  Key sources include Brown and Mettler (2024) on sequential polarization【974262247746760†L520-L533】, Johnson and Scala (2022) on the rural–urban continuum【133967092277480†L58-L73】 and Cramer (2016) on rural consciousness【402909316358068†L109-L123】.