"""
Process contour shapefile or File Geodatabase feature class.

Finds closed contour rings that surround depressions / peaks (local maxima
of the pour contour) for DSA mapping workflows.
"""

from pathlib import Path
from time import time

import geopandas as gpd
import pandas as pd
import yaml
from shapely.geometry import LineString, Polygon

from helpers.geometry_operations import (
    get_linestring,
    get_non_concentric_depressions,
    get_non_concentric_interior_rings,
    get_objects_groups,
    get_selected_objects,
)
from helpers.io_utils import ensure_parent_dir, list_layers, read_vector

pd.set_option("mode.chained_assignment", None)


def _normalize_columns(gdf, column_map):
    """Rename columns using config map; also accept case-insensitive matches."""
    rename = dict(column_map or {})
    # Case-insensitive fallback for common GIS exports
    lower_cols = {c.lower(): c for c in gdf.columns}
    for src, dst in list(rename.items()):
        if src in gdf.columns:
            continue
        if src.lower() in lower_cols:
            rename[lower_cols[src.lower()]] = dst
            rename.pop(src, None)
    gdf = gdf.rename(columns=rename)
    return gdf


def main_function(config):
    """Main processing function. Receives a configuration dict."""

    input_cfg = config["input"]
    output_cfg = config["output"]

    file_path = input_cfg["file_path"]
    layer = input_cfg.get("layer")
    bbox = input_cfg.get("bbox")  # optional [minx, miny, maxx, maxy]
    max_features = input_cfg.get("max_features")
    print(f"Reading: {file_path}" + (f" (layer={layer})" if layer else ""))

    # Only pull needed attribute columns when possible (large GDBs)
    desired_attrs = [
        c
        for c in (input_cfg.get("columns") or {}).keys()
        if c  # source names before rename
    ]

    try:
        gdf = read_vector(
            file_path,
            layer=layer,
            columns=desired_attrs or None,
            bbox=bbox,
            max_features=max_features,
        )
    except Exception as first_err:
        # Retry without column filter (drivers vary on column support)
        print(f"Note: reading with column filter failed ({first_err}); retrying full read...")
        gdf = read_vector(
            file_path,
            layer=layer,
            bbox=bbox,
            max_features=max_features,
        )

    print(f"GeoDataFrame shape (input): {gdf.shape}")
    print(f"Columns: {list(gdf.columns)}")
    if Path(str(file_path)).suffix.lower() == ".gdb":
        try:
            print(f"Available layers: {list_layers(file_path)}")
        except Exception:
            pass

    # Step 1 - Data pre-processing
    print("\nStep 1/5 - Pre-processing input file...")
    gdf = _normalize_columns(gdf, input_cfg.get("columns"))

    if "id" not in gdf.columns:
        gdf.loc[:, "id"] = gdf.index + 1

    # Build a safe column subset (skip missing optional attrs)
    subset = []
    for col in input_cfg.get("columns_subset", ["id", "elevation", "geometry"]):
        if col == "geometry":
            continue
        if col in gdf.columns:
            subset.append(col)
        elif col in ("type", "shape_len"):
            # Optional legacy fields — fabricate placeholders
            gdf.loc[:, col] = None if col == "type" else 0
            subset.append(col)
        else:
            raise KeyError(
                f"Required column '{col}' not found after rename. "
                f"Available: {list(gdf.columns)}. Update input.columns in config."
            )
    subset.append("geometry")
    gdf = gdf.loc[:, subset]
    gdf.set_index(keys="id", inplace=True, drop=True)

    if "elevation" not in gdf.columns:
        raise KeyError(
            "No 'elevation' column after rename. Map CONTOUR (or equivalent) "
            "via input.columns in the YAML/notebook config."
        )

    # Convert to LineString
    gdf["geometry"] = gdf["geometry"].apply(get_linestring)
    gdf["is_ring"] = gdf["geometry"].apply(lambda x: bool(x.is_ring and x.is_closed))

    print(
        "Ring count: {0} - Not ring count: {1}".format(
            int(gdf["is_ring"].sum()), int((~gdf["is_ring"]).sum())
        )
    )

    gdf = gdf.loc[gdf["is_ring"], :].copy()
    print(f"GeoDataFrame shape (only rings): {gdf.shape}")
    if gdf.empty:
        raise ValueError("No closed ring contours found in the input dataset.")

    # Convert to Polygon
    gdf["geometry"] = gdf["geometry"].apply(lambda x: Polygon(x))

    # Step 2 - Get the objects groups
    print("\nStep 2/5 - Searching for objects groups...")
    objects_groups = get_objects_groups(gdf)
    print(f"There are {len(objects_groups)} objects groups")
    print(objects_groups)

    # Step 3 - Extracts the objects that surround a depression
    print("\nStep 3/5 - Extracting the selected objects...")
    objects_selected = dict()
    for i, object_group in enumerate(objects_groups):
        if i % 50 == 0:
            print(f"Processing group {i + 1}/{len(objects_groups)}")
        gdf_subset = gdf.loc[object_group, :].copy()
        (
            new_objects_surround_depression,
            new_objects_surround_peak,
        ) = get_selected_objects(gdf_subset)
        objects_selected[i] = {
            "depression": new_objects_surround_depression,
            "peak": new_objects_surround_peak,
        }

    depressions_objects = dict()
    peaks_objects = dict()
    for group_id, objects_selected_group in objects_selected.items():
        for depression_object in objects_selected_group["depression"]:
            if depression_object not in depressions_objects:
                depressions_objects[depression_object] = group_id

        for peak_object in objects_selected_group["peak"]:
            if peak_object not in peaks_objects:
                peaks_objects[peak_object] = group_id

    gdf.loc[:, "type_"] = pd.NA
    gdf.loc[:, "group_id"] = pd.NA
    gdf.loc[:, "sm_ring"] = pd.NA

    for object_id, group_id in depressions_objects.items():
        gdf.loc[object_id, "type_"] = "depression"
        gdf.loc[object_id, "group_id"] = group_id

    for object_id, group_id in peaks_objects.items():
        gdf.loc[object_id, "type_"] = "peak"
        gdf.loc[object_id, "group_id"] = group_id

    gdf_selected = gdf.loc[gdf["type_"].notna(), :].copy()

    # Step 4
    print("\nStep 4/5 - Extracting the non-concentric peaks and depressions...")
    depressions_ids = gdf_selected.query("type_ == 'depression'").index.values
    non_concentric_depressions = get_non_concentric_depressions(depressions_ids, gdf)
    print(non_concentric_depressions)
    gdf_selected.loc[non_concentric_depressions, "type_"] = "depression_nc"

    non_concentric_groups = gdf_selected.loc[
        non_concentric_depressions, "group_id"
    ].values
    row_filter = (gdf_selected["type_"] == "peak") & (
        gdf_selected["group_id"].isin(non_concentric_groups)
    )
    gdf_selected.loc[row_filter, "type_"] = "peak_nc"

    # Step 5 - Find non-concentric interior rings
    print("\nStep 5/5 - Extracting the non-concentric interior rings...")
    interior_rings = get_non_concentric_interior_rings(depressions_ids, gdf)
    print(interior_rings)
    gdf.loc[interior_rings, "sm_ring"] = "Y"

    gdf_selected = pd.concat([gdf_selected, gdf.loc[interior_rings, :]])

    # Export results as LineString shapefile
    gdf_selected = gdf_selected.copy()
    gdf_selected.loc[:, "geometry"] = gdf_selected["geometry"].apply(
        lambda x: LineString(x.exterior)
    )
    out_path = output_cfg["file_path"]
    ensure_parent_dir(out_path)
    # Drop columns that break shapefile (object/NA-heavy) carefully
    gdf_selected.to_file(out_path)

    print(f"\nProcessing finished! Wrote: {out_path}")
    print(f"Output features: {len(gdf_selected)}")
    return gdf_selected


def load_config(yaml_path="process_shapefile.yml"):
    yaml_path = Path(yaml_path)
    with open(yaml_path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


if __name__ == "__main__":
    config = load_config(Path(__file__).with_name("process_shapefile.yml"))

    aux = time()
    main_function(config)
    print(f"Execution time: {time() - aux:.1f}s")
