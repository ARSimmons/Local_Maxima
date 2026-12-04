# Environment setup (Conda + optional ArcGIS Pro)

## What the client workflow needs

The `process_shapefile` notebook / script uses **GeoPandas + Shapely** (not ArcPy) to:

1. Read closed **2-ft contour** rings from a **shapefile** or **File Geodatabase**
2. Group nested rings
3. Tag **depression** / **peak** pour contours (local maxima) and non-concentric cases
4. Write a filtered output shapefile

ArcPy is **optional**. GDAL’s OpenFileGDB driver (via `pyogrio` / GeoPandas) can read `.gdb` folders without ArcGIS Pro.

## Quick start

1. Install [Miniconda](https://docs.conda.io/en/latest/miniconda.html) (64-bit)
2. Open **Anaconda Prompt**
3. `cd` into this `Conda_ArcPro` folder
4. Run:

```bat
setup_topo_env.bat
```

5. Activate and verify:

```bat
conda activate topo-contour-local-maxima
python -c "import geopandas, shapely, pyogrio; print('OK', geopandas.__version__)"
```

## Files

| File | Purpose |
|------|---------|
| `environment.yml` | Declarative conda-forge env (Python 3.11 + GIS stack) |
| `setup_topo_env.bat` | Creates/updates the env; optionally wires ArcPy if Pro is installed |
| `setup_arcpy_pro_2_x_new.bat` | Legacy wrapper → calls `setup_topo_env.bat` |
| `README.docx` | Original client notes (kept for reference) |

## With ArcGIS Pro installed

If Pro is at `C:\Program Files\ArcGIS\Pro`, the setup script writes an `ArcGISPro.pth` into the conda env so `import arcpy` may work. Contour processing itself still goes through GeoPandas.

## Without ArcGIS Pro

That is fine for this project. Shapefiles and FileGDBs are read with GeoPandas/pyogrio.
