import os
import json

# --- Paths ---
geojson_dir = r"C:\DOWNLOADS\Smart India Hackathon\fra_real_states\filtered_geojsons"
json_index_file = r"C:\DOWNLOADS\Smart India Hackathon\geojson_index.json"

index = {}

# Iterate over all GeoJSON files
for file in os.listdir(geojson_dir):
    if not file.endswith(".geojson"):
        continue
    
    name = file[:-8]  # remove '.geojson'

    if name.endswith("_full"):  # State-level file
        state = name[:-5]  # remove '_full'
        index.setdefault(state, {"full": file, "districts": {}})
    else:  # District-level file
        # Split from the last underscore
        if "_" not in name:
            print(f"[WARNING] Cannot parse state/district from {file}")
            continue
        state, district = name.rsplit("_", 1)
        if state not in index:
            index[state] = {"full": f"{state}_full.geojson", "districts": {}}
        index[state]["districts"][district] = file

# --- Save JSON index ---
with open(json_index_file, "w") as f:
    json.dump(index, f, indent=4)

print(f" JSON index saved: {json_index_file}")
print(json.dumps(index, indent=2))
