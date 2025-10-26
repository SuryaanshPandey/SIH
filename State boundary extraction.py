import geopandas as gpd
import os
import requests
import zipfile

# Folder to save data
output_folder = r"C:\DOWNLOADS\Smart India Hackathon\fra_real_states\output"
os.makedirs(output_folder, exist_ok=True)

# GADM India (level 3 = subdistricts / mandals)
gadm_url = "https://geodata.ucdavis.edu/gadm/gadm4.1/shp/gadm41_IND_shp.zip"
zip_path = os.path.join(output_folder, "gadm41_IND_shp.zip")

# Step 1: Download if not already present
if not os.path.exists(zip_path):
    print("Downloading GADM India level 3 (subdistricts)...")
    r = requests.get(gadm_url)
    with open(zip_path, "wb") as f:
        f.write(r.content)
    print("Download complete")

# Step 2: Extract zip
extract_folder = os.path.join(output_folder, "gadm_india_shp")
if not os.path.exists(extract_folder):
    os.makedirs(extract_folder, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_folder)
    print("Extracted GADM shapefiles")

# Step 3: Load shapefile
shp_path = os.path.join(extract_folder, "gadm41_IND_3.shp")  # Level 3 = subdistricts
gdf = gpd.read_file(shp_path)

print("Columns available:", gdf.columns.tolist())
print("Total subdistricts in India:", len(gdf))

# Step 4: Filter target states
target_states = ["Madhya Pradesh", "Telangana", "Odisha", "Tripura"]

for state in target_states:
    state_subdistricts = gdf[gdf["NAME_1"] == state]  # NAME_1 = state
    if len(state_subdistricts) > 0:
        out_path = os.path.join(output_folder, f"{state}_subdistricts.geojson")
        state_subdistricts.to_file(out_path, driver="GeoJSON")
        print(f"Saved {len(state_subdistricts)} subdistricts for {state} -> {out_path}")
    else:
        print(f"No subdistricts found for {state}")

print("Extraction complete! All 4 states saved as subdistrict-level GeoJSONs.")
