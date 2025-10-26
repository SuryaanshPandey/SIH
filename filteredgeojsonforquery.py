import geopandas as gpd
from shapely.geometry import shape, MultiPolygon, Polygon
import os
import json
import pandas as pd
from supabase import create_client

# -----------------------------
# Supabase credentials
# -----------------------------
url = "https://mdsvscnpexlresnxvzdf.supabase.co"
key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1kc3ZzY25wZXhscmVzbnh2emRmIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc1NzA3NTE1NiwiZXhwIjoyMDcyNjUxMTU2fQ.SDqpQEYWfxT4J5KVM8UaBfcdJsPuqFZUURRTN5PzIKg"
supabase = create_client(url, key)

# -----------------------------
# Output directory
# -----------------------------
output_dir = r"C:\DOWNLOADS\Smart India Hackathon\fra_real_states\filtered_geojsons"
os.makedirs(output_dir, exist_ok=True)

# -----------------------------
# Fetch all rows from Supabase
# -----------------------------
try:
    response = supabase.table("fra_claims").select(
        "state,district,subdistrict,geom"
    ).execute()
    data = response.data
except Exception as e:
    print("Error fetching data from Supabase:", e)
    data = []

if not data:
    print("No data found in Supabase.")
    exit()

# -----------------------------
# Convert to DataFrame
# -----------------------------
df = pd.DataFrame(data)

# -----------------------------
# Convert geom column to shapely geometry
# Handles None, dict, and JSON string
# Ensures MultiPolygon
# -----------------------------
def geom_from_geojson(g):
    if g is None:
        return None
    try:
        if isinstance(g, dict):
            geom = shape(g)
        elif isinstance(g, str):
            geom = shape(json.loads(g))
        else:
            return None

        if isinstance(geom, Polygon):
            return MultiPolygon([geom])
        elif isinstance(geom, MultiPolygon):
            return geom
        else:
            return None
    except Exception as e:
        print("Error parsing geometry:", e)
        return None

df['geometry'] = df['geom'].apply(geom_from_geojson)
invalid_rows = df['geometry'].isnull().sum()
if invalid_rows > 0:
    print(f"[Warning] Skipping {invalid_rows} rows with invalid geometry")
df = df[df['geometry'].notnull()].copy()
df.drop(columns=['geom'], inplace=True)

# -----------------------------
# Create GeoDataFrame
# -----------------------------
gdf = gpd.GeoDataFrame(df, geometry='geometry', crs="EPSG:4326")

# -----------------------------
# Save state, district, subdistrict GeoJSONs
# -----------------------------
for state in gdf['state'].unique():
    gdf_state = gdf[gdf['state'] == state].copy()
    safe_state_name = state.replace("/", "-")
    state_file = os.path.join(output_dir, f"{safe_state_name}_full.geojson")
    gdf_state.to_file(state_file, driver="GeoJSON")
    print(f"[Saved] {state_file}")

    # District-level GeoJSONs
    for district in gdf_state['district'].unique():
        gdf_district = gdf_state[gdf_state['district'] == district].copy()
        safe_district_name = district.replace("/", "-")
        district_file = os.path.join(output_dir, f"{safe_state_name}_{safe_district_name}.geojson")
        gdf_district.to_file(district_file, driver="GeoJSON")
        print(f"[Saved] {district_file}")

    # Subdistrict-level GeoJSONs
    for subdistrict in gdf_state['subdistrict'].unique():
        gdf_sub = gdf_state[gdf_state['subdistrict'] == subdistrict].copy()
        safe_sub_name = subdistrict.replace("/", "-")
        sub_file = os.path.join(output_dir, f"{safe_state_name}_{safe_sub_name}.geojson")
        gdf_sub.to_file(sub_file, driver="GeoJSON")
        print(f"[Saved] {sub_file}")

print("All state, district, and subdistrict GeoJSONs generated from Supabase.")
