"""
Geometry Operations helper
"""


def get_objects_within(polygon, polygon_index, gdf):
    """ Return a 'gdf' subset with the objects within (inside) 'polygon' """
    row_filter = gdf["geometry"].within(polygon["geometry"])
    row_filter.at[polygon_index] = False  # Exclude the actual polygon
    return gdf.loc[row_filter, :]


def get_selected_objects(gdf):
    """ Return two lists: objects IDs that surround depression and objects IDs that surround peaks """
    gdf.loc[:, "area"] = gdf["geometry"].apply(lambda x: x.area)
    gdf.sort_values(by="area", ascending=False, inplace=True)

    gdf.loc[:, "elevation_next_one"] = gdf["elevation"].shift(-1)
    gdf.loc[:, "higher_next_one"] = gdf["elevation"] > gdf["elevation_next_one"]
    gdf.at[gdf.index[-1], "higher_next_one"] = False

    # Search for objects that surround depressions
    objects_indexes_surround_depression = list()
    last_one_is_higher = False
    for index, object_ in gdf.iterrows():
        if object_["higher_next_one"] and not last_one_is_higher:
            objects_indexes_surround_depression.append(index)
            last_one_is_higher = True
        else:
            last_one_is_higher = object_["higher_next_one"]

    # Search for peaks
    objects_indexes_surround_peak = list()
    for object_index in objects_indexes_surround_depression:
        depression_gdf = gdf.loc[object_index:, :]
        depression_gdf = depression_gdf.iloc[1:]  # Delete first row

        depression_elevation = gdf.at[object_index, "elevation"]
        depression_gdf.loc[:, "higher_depression_elevation"] = (
            depression_gdf["elevation_next_one"] >= depression_elevation
        )

        last_one_is_higher = False
        for index, object_ in depression_gdf.iterrows():
            if object_["higher_depression_elevation"] and not last_one_is_higher:
                objects_indexes_surround_peak.append(index)
                last_one_is_higher = True
            else:
                last_one_is_higher = object_["higher_next_one"]

    objects_ids_surround_depression = list(
        gdf.loc[objects_indexes_surround_depression].index.values
    )
    objects_ids_surround_peak = list(
        gdf.loc[objects_indexes_surround_peak].index.values
    )
    return objects_ids_surround_depression, objects_ids_surround_peak


def get_objects_groups(gdf):
    """ Return a list of lists with the groups IDs """
    # Use spatial index to avoid O(n^2) full scans on large datasets.
    sindex = gdf.sindex
    inner_objects = list()
    ignore_objects = set()
    for i, row in enumerate(gdf.itertuples()):
        if i % 500 == 0:
            print(f"Processing row {i+1}/{gdf.shape[0]}")

        if row[0] in ignore_objects:
            continue

        # BBox candidates via spatial index, then precise predicates.
        candidate_idx = list(sindex.intersection(row.geometry.bounds))
        candidates = gdf.iloc[candidate_idx]

        objects_within = candidates["geometry"].within(row.geometry)
        # Map back to original index labels
        objects_within = objects_within.copy()
        if row[0] in objects_within.index:
            objects_within.loc[row[0]] = False

        if any(objects_within):
            # Has at least one object within -> cannot be an innermost ring
            continue

        within_other_object = candidates["geometry"].contains(row.geometry)
        within_other_object = within_other_object.copy()
        if row[0] in within_other_object.index:
            within_other_object.loc[row[0]] = False

        ignore_objects.update(candidates.loc[within_other_object].index.values)

        if (not any(objects_within)) and any(within_other_object):
            inner_objects.append(row)

    objects_groups = list()
    for inner_object in inner_objects:
        candidate_idx = list(sindex.intersection(inner_object.geometry.bounds))
        candidates = gdf.iloc[candidate_idx]
        objects_in_group = candidates["geometry"].contains(inner_object.geometry)
        objects_groups.append(list(candidates.loc[objects_in_group].index.values))

    return objects_groups


def get_non_concentric_interior_rings(depression_ids, gdf):
    """ Return a list with the non-concentric interior rings IDs """
    sindex = gdf.sindex
    interior_rings = list()
    for depression_id in depression_ids:
        interior_rings_depression = list()
        depression_geometry = gdf.loc[depression_id, "geometry"]
        depression_elevation = gdf.loc[depression_id, "elevation"]

        candidate_idx = list(sindex.intersection(depression_geometry.bounds))
        candidates = gdf.iloc[candidate_idx]
        objects_within_depression = candidates.loc[
            candidates["geometry"].within(depression_geometry), :
        ]

        for index, object_within_depression in objects_within_depression.iterrows():
            if object_within_depression["elevation"] >= depression_elevation:
                continue
            else:
                cand_idx = list(
                    sindex.intersection(object_within_depression["geometry"].bounds)
                )
                cand = gdf.iloc[cand_idx]
                objects_within = cand["geometry"].within(
                    object_within_depression["geometry"]
                )
                objects_within = objects_within.copy()
                if index in objects_within.index:
                    objects_within.loc[index] = False
                if all(~objects_within):
                    interior_rings_depression.append(object_within_depression.name)

        if len(interior_rings_depression) > 1:
            interior_rings = interior_rings + interior_rings_depression

    return interior_rings


def get_non_concentric_depressions(depressions_ids, gdf):
    """ Return a list with the non-concentric depressions IDs """
    sindex = gdf.sindex
    non_concentric = set()
    for depression_id in depressions_ids:
        depression_geometry = gdf.loc[depression_id, "geometry"]

        candidate_idx = list(sindex.intersection(depression_geometry.bounds))
        candidates = gdf.iloc[candidate_idx]
        objects_within = candidates["geometry"].within(depression_geometry)
        objects_within = objects_within.copy()
        if depression_id in objects_within.index:
            objects_within.loc[depression_id] = False
        objects_within_depression = candidates.loc[objects_within, :]

        count = 0
        if objects_within_depression.shape[0] > 1:
            for index, object_within_depression in objects_within_depression.iterrows():
                cand_idx = list(
                    sindex.intersection(object_within_depression["geometry"].bounds)
                )
                cand = gdf.iloc[cand_idx]
                objects_within = cand["geometry"].within(
                    object_within_depression["geometry"]
                )
                objects_within = objects_within.copy()
                if index in objects_within.index:
                    objects_within.loc[index] = False
                if all(~objects_within):
                    count += 1

        if count > 1:
            non_concentric.update([depression_id])

    return list(non_concentric)


def _geom_parts(geom):
    """Return component geometries for multi-part shapes (Shapely 1.x and 2.x)."""
    if hasattr(geom, "geoms"):
        return list(geom.geoms)
    return list(geom)


_MULTI_WARNED = {"MultiPolygon": 0, "MultiLineString": 0}


def get_linestring(x):
    """Return 'x' as LineString (first part if multi-geometry)."""
    geom_type = getattr(x, "geom_type", None) or getattr(x, "type", None)

    if geom_type == "Polygon":
        return x.exterior
    elif geom_type == "MultiPolygon":
        polygons = _geom_parts(x)
        if len(polygons) > 1:
            _MULTI_WARNED["MultiPolygon"] += 1
            if _MULTI_WARNED["MultiPolygon"] == 1:
                print(
                    "Warning - MultiPolygon with more than one Polygon "
                    "(using first part; further cases suppressed)"
                )
        return polygons[0].exterior
    elif geom_type == "MultiLineString":
        linestrings = _geom_parts(x)
        if len(linestrings) > 1:
            _MULTI_WARNED["MultiLineString"] += 1
            if _MULTI_WARNED["MultiLineString"] == 1:
                print(
                    "Warning - MultiLineString with more than one LineString "
                    "(using first part; further cases suppressed)"
                )
        return linestrings[0]
    else:
        return x


def explode_to_linestrings(gdf):
    """
    Expand multi-part line geometries into one row per part (keeps attributes).
    Prefer this over get_linestring's first-part-only behavior for production GDB runs.
    """
    import geopandas as gpd

    rows = []
    for _, row in gdf.iterrows():
        geom = row.geometry
        geom_type = getattr(geom, "geom_type", None)
        if geom_type == "MultiLineString":
            parts = _geom_parts(geom)
        elif geom_type == "LineString":
            parts = [geom]
        elif geom_type == "Polygon":
            parts = [geom.exterior]
        elif geom_type == "MultiPolygon":
            parts = [p.exterior for p in _geom_parts(geom)]
        else:
            parts = [geom]
        for part in parts:
            new_row = row.copy()
            new_row.geometry = part
            rows.append(new_row)
    out = gpd.GeoDataFrame(rows, crs=gdf.crs)
    return out.reset_index(drop=True)
