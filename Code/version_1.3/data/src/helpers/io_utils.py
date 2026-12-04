"""
Input/output helpers for shapefiles and Esri File Geodatabases.
"""

from pathlib import Path

import geopandas as gpd


def list_layers(path):
    """Return layer names available at path (useful for .gdb)."""
    path = str(path)
    try:
        import pyogrio

        return list(pyogrio.list_layers(path)[:, 0])
    except Exception:
        try:
            import fiona

            return list(fiona.listlayers(path))
        except Exception as exc:
            raise RuntimeError(f"Unable to list layers for '{path}': {exc}") from exc


def read_vector(path, layer=None, columns=None, bbox=None, max_features=None):
    """
    Read a shapefile or File Geodatabase feature class into a GeoDataFrame.

    Parameters
    ----------
    path : str
        Path to a .shp file or a .gdb folder.
    layer : str | int | None
        Layer / feature-class name (required when a .gdb has multiple layers,
        optional otherwise). Ignored for single-layer shapefiles.
    columns : list[str] | None
        Optional column subset to read (plus geometry).
    bbox : list | tuple | None
        Optional [minx, miny, maxx, maxy] spatial filter.
    max_features : int | None
        Optional cap applied during read when the pyogrio engine is available.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Input path not found: {path}")

    kwargs = {"engine": "pyogrio"}
    if layer is not None and str(layer).strip() != "":
        kwargs["layer"] = layer
    if bbox is not None:
        kwargs["bbox"] = tuple(bbox)
    if max_features is not None:
        kwargs["max_features"] = int(max_features)

    # FileGDB: if layer not given and multiple layers exist, pick the largest
    # non-system feature class (skip GDB_* system tables when possible).
    if path.suffix.lower() == ".gdb" and "layer" not in kwargs:
        layers = list_layers(path)
        feature_layers = [lyr for lyr in layers if not str(lyr).upper().startswith("GDB_")]
        candidates = feature_layers or layers
        if len(candidates) == 1:
            kwargs["layer"] = candidates[0]
        elif len(candidates) > 1:
            # Prefer layers whose names look like contours
            preferred = [
                lyr
                for lyr in candidates
                if any(tok in str(lyr).lower() for tok in ("contour", "topo", "elev"))
            ]
            if len(preferred) == 1:
                kwargs["layer"] = preferred[0]
            else:
                raise ValueError(
                    "File Geodatabase has multiple layers; set input.layer in the "
                    f"config. Available layers: {candidates}"
                )

    if columns:
        # Always keep geometry; pyogrio/geopandas accept columns= without geometry name
        kwargs["columns"] = list(columns)

    try:
        gdf = gpd.read_file(path, **kwargs)
    except TypeError:
        # Older geopandas without max_features / engine kwargs
        kwargs.pop("max_features", None)
        kwargs.pop("engine", None)
        gdf = gpd.read_file(path, **kwargs)
        if max_features is not None and len(gdf) > int(max_features):
            gdf = gdf.iloc[: int(max_features)].copy()
    return gdf


def ensure_parent_dir(path):
    """Create parent directory for an output file if needed."""
    Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
