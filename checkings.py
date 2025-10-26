import geopandas as gpd
import os
import pandas as pd

# -----------------------------
# Paths
# -----------------------------
geojson_dir = r"C:\DOWNLOADS\Smart India Hackathon\fra_real_states\filtered_geojsons"
summary_csv_path = r"C:\DOWNLOADS\Smart India Hackathon\fra_summary_counts.csv"
combined_geojson_path = r"C:\DOWNLOADS\Smart India Hackathon\fra_combined.geojson"

# -----------------------------
# Read all GeoJSONs
# -----------------------------
geojson_files = [os.path.join(geojson_dir, f) for f in os.listdir(geojson_dir) if f.endswith(".geojson")]
gdf_list = []

for f in geojson_files:
    try:
        gdf = gpd.read_file(f)
        gdf_list.append(gdf)
    except Exception as e:
        print(f"[Warning] Could not read {f}: {e}")

if not gdf_list:
    print("No valid GeoJSONs found.")
    exit()

# -----------------------------
# Combine all GeoDataFrames
# -----------------------------
combined_gdf = pd.concat(gdf_list, ignore_index=True)

# -----------------------------
# Generate summary CSV
# -----------------------------
# Subdistricts per state
state_summary = combined_gdf.groupby('state')['subdistrict'].nunique().reset_index()
state_summary.rename(columns={'subdistrict': 'num_subdistricts'}, inplace=True)

# Claims per district (if you have claims in geometry, count geometries per district)
district_summary = combined_gdf.groupby(['state','district']).size().reset_index(name='num_claims')

# Merge both summaries for reporting
summary_df = pd.merge(district_summary, state_summary, on='state', how='left')

# Save CSV
summary_df.to_csv(summary_csv_path, index=False)
print(f"[Saved] Summary CSV: {summary_csv_path}")

# -----------------------------
# Generate combined GeoJSON (optional)
# -----------------------------
combined_gdf.to_file(combined_geojson_path, driver='GeoJSON')
print(f"[Saved] Combined GeoJSON: {combined_geojson_path}")

print("\nSummary per state/district:")
print(summary_df)
