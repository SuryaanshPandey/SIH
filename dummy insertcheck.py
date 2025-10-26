import geopandas as gpd
import os
from shapely.geometry import MultiPolygon, Polygon
import pandas as pd
from supabase import create_client
import json

# -----------------------------
# Supabase credentials
# -----------------------------
url = "https://mdsvscnpexlresnxvzdf.supabase.co"
key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1kc3ZzY25wZXhscmVzbnh2emRmIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc1NzA3NTE1NiwiZXhwIjoyMDcyNjUxMTU2fQ.SDqpQEYWfxT4J5KVM8UaBfcdJsPuqFZUURRTN5PzIKg"
supabase = create_client(url, key)

# -----------------------------
# GeoJSON files directory
# -----------------------------
geojson_dir = r"C:\DOWNLOADS\Smart India Hackathon\fra_real_states\output"
geojson_files = [f for f in os.listdir(geojson_dir) if f.endswith(".geojson")]

# -----------------------------
# Fetch existing subdistricts from Supabase
# -----------------------------
try:
    response = supabase.table("fra_claims").select("state,district,subdistrict").execute()
    supabase_data = response.data
except Exception as e:
    print("Error fetching data from Supabase:", e)
    supabase_data = []

supabase_df = pd.DataFrame(supabase_data)
if not supabase_df.empty:
    supabase_df["state"] = supabase_df["state"].astype(str)
    supabase_df["district"] = supabase_df["district"].astype(str)
    supabase_df["subdistrict"] = supabase_df["subdistrict"].astype(str)
else:
    supabase_df = pd.DataFrame(columns=["state","district","subdistrict"])
    print("No data found in Supabase!")

# -----------------------------
# Process each GeoJSON
# -----------------------------
inserted_records = []

for file in geojson_files:
    path = os.path.join(geojson_dir, file)
    gdf = gpd.read_file(path)
    
    # Use human-readable columns
    human_cols = ["NAME_1", "NAME_2", "NAME_3"]
    if not all(col in gdf.columns for col in human_cols):
        print(f"[WARNING] Human-readable columns missing in {file}, skipping.")
        continue
    
    for _, row in gdf.iterrows():
        state = str(row["NAME_1"])
        district = str(row["NAME_2"])
        subdistrict = str(row["NAME_3"])
        
        exists = (
            (supabase_df["state"] == state) &
            (supabase_df["district"] == district) &
            (supabase_df["subdistrict"] == subdistrict)
        ).any()
        
        if not exists:
            geom = row["geometry"]
            # Ensure MultiPolygon
            if isinstance(geom, Polygon):
                geom = MultiPolygon([geom])
            elif geom.geom_type != "MultiPolygon":
                geom = MultiPolygon([geom])
            
            feature = {
                "state": state,
                "district": district,
                "subdistrict": subdistrict,
                "geom": json.dumps(geom.__geo_interface__)
            }
            
            try:
                supabase.table("fra_claims").insert(feature).execute()
                inserted_records.append((state, district, subdistrict))
            except Exception as e:
                print(f"Error inserting {state}-{district}-{subdistrict}:", e)

# -----------------------------
# Report results
# -----------------------------
if inserted_records:
    print(f"\nTotal subdistricts inserted: {len(inserted_records)}")
    inserted_df = pd.DataFrame(inserted_records, columns=["state","district","subdistrict"])
    print(inserted_df)
    
    # Optional CSV
    csv_path = r"C:\DOWNLOADS\Smart India Hackathon\fra_inserted_subdistricts.csv"
    inserted_df.to_csv(csv_path, index=False)
    print(f"Inserted subdistricts CSV saved: {csv_path}")
else:
    print("\nNo new subdistricts needed insertion. All are present in Supabase.")
