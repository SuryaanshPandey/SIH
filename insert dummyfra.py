import geopandas as gpd
import os
from shapely.geometry import MultiPolygon, Polygon, Point
import pandas as pd
from supabase import create_client
import json
import random
from datetime import datetime, timedelta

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
# Config for dummy claims
# -----------------------------
CLAIMS_PER_SUBDISTRICT = 3
CLAIM_TYPES = ["Individual", "Community", "Forest Rights Group"]
STATUSES = ["Pending", "Approved", "Rejected"]

# -----------------------------
# Helper functions
# -----------------------------
def generate_dummy_claim():
    claim_amount = random.randint(5000, 50000)
    status = random.choice(STATUSES)
    approved_amount = 0
    if status == "Approved":
        approved_amount = random.randint(int(claim_amount * 0.5), claim_amount)
    return {
        "claimant_name": f"Person {random.randint(1000,9999)}",
        "claim_type": random.choice(CLAIM_TYPES),
        "claim_amount": claim_amount,
        "approved_amount": approved_amount,
        "status": status,
        "claim_date": (datetime.now() - timedelta(days=random.randint(0, 365))).strftime("%Y-%m-%d"),
    }

def random_polygon_within(geom, max_buffer=0.01):
    """Generate a small random polygon inside a given polygon."""
    for _ in range(100):
        minx, miny, maxx, maxy = geom.bounds
        rand_x = random.uniform(minx, maxx)
        rand_y = random.uniform(miny, maxy)
        point = Point(rand_x, rand_y)
        if geom.contains(point):
            small_poly = point.buffer(random.uniform(0.001, max_buffer))
            result = small_poly.intersection(geom)
            if not result.is_empty:
                return result
    return geom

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
if supabase_df.empty:
    supabase_df = pd.DataFrame(columns=["state","district","subdistrict"])

# -----------------------------
# Process each GeoJSON
# -----------------------------
inserted_subdistricts = []
inserted_claims = []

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
        
        geom = row["geometry"]
        # Ensure MultiPolygon
        if isinstance(geom, Polygon):
            geom = MultiPolygon([geom])
        elif geom.geom_type != "MultiPolygon":
            geom = MultiPolygon([geom])
        
        # Insert subdistrict if missing
        if not exists:
            feature = {
                "state": state,
                "district": district,
                "subdistrict": subdistrict,
                "geom": json.dumps(geom.__geo_interface__)
            }
            try:
                supabase.table("fra_claims").insert(feature).execute()
                inserted_subdistricts.append((state, district, subdistrict))
            except Exception as e:
                print(f"Error inserting subdistrict {state}-{district}-{subdistrict}:", e)
        
        # Insert dummy claims for this subdistrict
        for _ in range(CLAIMS_PER_SUBDISTRICT):
            chosen_poly = random.choice(geom.geoms) if geom.geom_type == "MultiPolygon" else geom
            claim_geom = random_polygon_within(chosen_poly)
            if claim_geom.geom_type == "Polygon":
                claim_geom = MultiPolygon([claim_geom])
            elif claim_geom.geom_type != "MultiPolygon":
                claim_geom = MultiPolygon([claim_geom])
            
            claim_data = generate_dummy_claim()
            claim_feature = {
                "state": state,
                "district": district,
                "subdistrict": subdistrict,
                "geom": json.dumps(claim_geom.__geo_interface__),
                **claim_data
            }
            try:
                supabase.table("fra_claims").insert(claim_feature).execute()
                inserted_claims.append({
                    "state": state,
                    "district": district,
                    "subdistrict": subdistrict,
                    **claim_data
                })
            except Exception as e:
                print(f"Error inserting claim for {state}-{district}-{subdistrict}:", e)

# -----------------------------
# Report results
# -----------------------------
print(f"\nTotal new subdistricts inserted: {len(inserted_subdistricts)}")
print(f"Total dummy claims inserted: {len(inserted_claims)}")

# -----------------------------
# Save inserted claims to CSV
# -----------------------------
if inserted_claims:
    claims_df = pd.DataFrame(inserted_claims)
    csv_path = r"C:\DOWNLOADS\Smart India Hackathon\fra_inserted_dummy_claims.csv"
    claims_df.to_csv(csv_path, index=False)
    print(f"Inserted dummy claims CSV saved: {csv_path}")
