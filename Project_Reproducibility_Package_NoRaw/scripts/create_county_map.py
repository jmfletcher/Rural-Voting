"""
create_county_map.py
=====================

This script generates a county‑level map illustrating the change in weighted
Republican vote share between the 1992 and 2020 U.S. presidential elections.
Each county is coloured according to whether it was rural or non‑rural in
2020 and the magnitude of the change relative to all other counties. Rural
counties are drawn in shades of red and non‑rural counties in shades of
blue; within each group, quintiles of the distribution of vote‑share change
determine the lightness or darkness of the colour. The resulting figure
highlights where Republican gains were greatest and how those gains
intersect with long‑run rural status.

Prerequisites
-------------
This script requires the following Python packages:

* ``pandas`` for data manipulation
* ``geopandas`` for spatial data handling
* ``matplotlib`` for plotting

These libraries are not included in the default execution environment of
the project but can be installed via ``pip install geopandas matplotlib``
if the system has access to the Python package index and the necessary
system dependencies for GeoPandas (GEOS/PROJ). The script has been
separated from the report so that users with suitable environments can
produce high‑quality maps themselves.

Usage
-----
Run the script from the root directory of the project. It reads the
harmonised county‑year dataset from ``data_clean/county_year_voting_merged.csv``
and the 2018 U.S. counties shapefile from ``shapefiles/cb_2018_us_county_500k.shp``.
It outputs a PNG file to ``out/figures/county_rep_share_change_rural_nonrural_quintile_map.png``.

Example::

    python scripts/create_county_map.py

"""

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


def main():
    """Generate and save the county‑level map of Republican vote share change."""
    # Paths to input data
    data_path = os.path.join('data_clean', 'county_year_voting_merged.csv')
    shapefile_path = os.path.join('shapefiles', 'cb_2018_us_county_500k.shp')

    # Output directory and file name
    out_dir = os.path.join('out', 'figures')
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, 'county_rep_share_change_rural_nonrural_quintile_map.png')

    # Load county shapefile
    counties = gpd.read_file(shapefile_path)

    # Read the voting dataset
    df = pd.read_csv(data_path)

    # Filter to presidential elections
    pres_df = df[df['office'] == 'presidential'].copy()

    # Use 1992 as the baseline year for early 1990s
    baseline_year = 1992

    # Extract weighted Republican vote share in baseline and 2020
    pres_subset = pres_df[pres_df['year'].isin([baseline_year, 2020])]
    pivot = pres_subset.pivot_table(index='county_fips', columns='year', values='rep_share')

    # Drop counties missing either year
    pivot = pivot.dropna(subset=[baseline_year, 2020])
    pivot['rep_share_change'] = pivot[2020] - pivot[baseline_year]

    # Determine rural status from 2020 observation
    # Rural counties are those coded as ``remained_rural`` or ``changed_to_rural``
    class_df = df[df['year'] == 2020][['county_fips', 'rural_category']].set_index('county_fips')
    pivot = pivot.join(class_df, how='left')
    pivot['is_rural'] = pivot['rural_category'].isin(['remained_rural', 'changed_to_rural'])

    # Calculate quintile assignments for the change distribution
    quintile_labels = [1, 2, 3, 4, 5]
    pivot['quintile'] = pd.qcut(pivot['rep_share_change'], q=5, labels=quintile_labels).astype(int)

    # Quantile break points (for legend)
    quantiles = pivot['rep_share_change'].quantile([0, 0.2, 0.4, 0.6, 0.8, 1.0]).to_list()
    ranges = [f"{quantiles[i]:.3f} to {quantiles[i+1]:.3f}" for i in range(5)]

    # Merge vote change and rural info into the GeoDataFrame
    pivot = pivot.reset_index()
    pivot['county_fips_str'] = pivot['county_fips'].astype(int).astype(str).str.zfill(5)
    counties = counties.merge(pivot, left_on='GEOID', right_on='county_fips_str', how='left')

    # Generate colour palettes: five reds for rural and five blues for non‑rural
    reds = plt.cm.Reds(np.linspace(0.4, 1.0, 5))
    blues = plt.cm.Blues(np.linspace(0.4, 1.0, 5))

    # Assign colour to each county
    colours = []
    for _, row in counties.iterrows():
        if pd.isna(row['quintile']):
            colours.append((0.9, 0.9, 0.9, 1))  # grey for counties with missing data
        else:
            idx = int(row['quintile']) - 1
            if row['is_rural']:
                colours.append(tuple(reds[idx]))
            else:
                colours.append(tuple(blues[idx]))
    counties['colour'] = colours

    # Create the figure
    # Use a larger figure size to make the continental U.S. map more legible.
    fig, ax = plt.subplots(1, 1, figsize=(16, 10))
    # Plot counties.  Exclude Alaska, Hawaii and other non‑contiguous territories to
    # maximise the size of the lower 48 states on the canvas.  These states are
    # identified by their two‑digit FIPS codes: 02 (Alaska), 15 (Hawaii), 60 (American
    # Samoa), 66 (Guam), 69 (Northern Mariana Islands), 72 (Puerto Rico) and 78
    # (U.S. Virgin Islands).  Removing them avoids a large white area on the
    # map and produces a more legible figure.
    non_contiguous = {'02', '15', '60', '66', '69', '72', '78'}
    contiguous_counties = counties[~counties['STATEFP'].isin(non_contiguous)].copy()

    contiguous_counties.plot(ax=ax, color=contiguous_counties['colour'], linewidth=0.1, edgecolor='none')

    # Overlay state boundaries to provide geographic context.  We dissolve the
    # contiguous counties by their state FIPS code to generate a single
    # geometry for each state and then plot the boundaries on top of the
    # coloured counties.  This avoids drawing an outline around every county
    # but still communicates state lines.
    states = contiguous_counties.dissolve(by='STATEFP')
    # Plot boundaries with a thin black line
    states.boundary.plot(ax=ax, linewidth=0.5, edgecolor='black')
    ax.set_title('Change in weighted Republican vote share (1992–2020) by county', fontsize=16)
    ax.axis('off')

    # Create custom legend patches with clearer labels and slightly larger font
    legend_patches = []
    for i in range(5):
        legend_patches.append(mpatches.Patch(color=reds[i], label=f"Rural Q{i+1}: {ranges[i]}"))
        legend_patches.append(mpatches.Patch(color=blues[i], label=f"Non‑rural Q{i+1}: {ranges[i]}"))
    ax.legend(handles=legend_patches, loc='lower left', bbox_to_anchor=(1.02, 0.05), fontsize=8, ncol=2,
              title='Quintiles (by rural status)')

    # Save the plot with higher DPI and larger figure size
    plt.tight_layout()
    fig.savefig(out_file, dpi=300, bbox_inches='tight')
    print(f"Saved map to {out_file}")


if __name__ == '__main__':
    main()