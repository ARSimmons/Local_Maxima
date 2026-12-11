# Contour Local Maxima — Project Guide

**Author:** [ARSimmons](https://github.com/ARSimmons) 

This guide explains the contour processing tools, recent updates, and how to run the workflow on your machine using shapefiles and Esri File Geodatabases.

## Table of Contents

- [Overview](#overview)
  - [Supported Inputs](#supported-inputs)
- [Goals for This Update](#goals-for-this-update)
- [What Was Completed](#what-was-completed)
  - [FINAL-DATASET Run Results](#final-dataset-run-results)
- [Folder Layout](#folder-layout)
- [How to Run](#how-to-run)
  - [Prerequisites](#prerequisites)
  - [Step A — Create the Environment](#step-a--create-the-environment)
  - [Step B — Run the Python Script](#step-b--run-the-python-script)
  - [Step C — Run the Jupyter Notebook](#step-c--run-the-jupyter-notebook)
  - [Faster or Smaller Test Runs](#faster-or-smaller-test-runs)
- [Configuration Reference](#configuration-reference)
  - [Common Keys](#common-keys)
  - [Optional Keys](#optional-keys)
  - [Column Mapping Tips](#column-mapping-tips)
- [Processing Steps](#processing-steps)
- [Output Files Produced](#output-files-produced)
- [Troubleshooting](#troubleshooting)
- [Quick Start Checklist](#quick-start-checklist)
- [License](#license)

## Overview

This project identifies local terrain features from 2-ft contour
GIS data, such as contours derived from the U.S. Geological Survey
(USGS) 3D Elevation Program (3DEP)
[LiDAR and Digital Elevation Model (DEM) data](https://registry.opendata.aws/usgs-lidar/).

Specifically, the algorithm identifies the outermost closed contour
lines delineating topographic depressions and associated peaks,
providing a reproducible approach to terrain feature extraction
and geomorphological analysis.

- **Input:** Closed contour rings, each with an elevation value.
- **Process:** Group nested rings, traverse them from largest to smallest area, and detect elevation drops into depressions and optional rises into interior peaks.
- **Output:** A filtered shapefile of selected contours tagged as depressions, peaks, non-concentric variants, and special interior rings (`sm_ring`).

### Supported Inputs

- Shapefile (`.shp`), such as `example_1.shp` or the Westwood Village sample.
- Esri File Geodatabase (`.gdb` folder), such as `FINAL-DATASET/2ft_Contours_2018.gdb`, layer `Twoft_MoCo`.

Processing uses GeoPandas, Shapely, and pyogrio (OpenFileGDB). ESRI's ArcPy and ArcGIS Pro are NOT required for the contour algorithm, and it is highly recommended you use the conda environment steps to create and seperate the OS conda python env from the pre-installed version of python (and the dependencies ESRI rely's upon).

## Goals for This Update

- Restore `process_shapefile` compatibility with modern Python for shapefiles and File Geodatabases.
- Replace the older ArcGIS Pro 2.x / Python 3.6 batch dependency installer with a simpler Conda setup (`Conda_ArcPro`).
- Run the workflow on the `FINAL-DATASET` File Geodatabase and produce output.

## What Was Completed as of 10/2026

- Updated the notebook and `src/process_shapefile.py` for current Python, Shapely 2, and GeoPandas.
- Added File Geodatabase support via layer name, column mapping, and optional `bbox` and `max_features` filters.
- Added `Conda_ArcPro/setup_topo_env.bat` and `environment.yml`. The older `setup_arcpy_pro_2_x_new.bat` now forwards to the new script.
- Verified runs on the example shapefile, Westwood sample, FINAL GDB subset, and full FINAL GDB.
- Geometry helper unit tests: 16/16 passing on test run.

### FINAL-DATASET Run Results (for an example county wide 2-ft dataset)

| Metric | Result |
| --- | --- |
| Input | `FINAL-DATASET/2ft_Contours_2018.gdb` |
| Layer | `Twoft_MoCo` |
| Input features | Approximately 1.1 million |
| Closed rings | Approximately 1.07 million |
| Runtime | Approximately 60 minutes on a typical laptop |
| Output features | 56,655 |

Output: `TOPO_RERUN_UPDATE/Code/version_1.3/data/output/output_2ft_Contours_2018.shp`

| Output tag | Feature count |
| --- | ---: |
| `depression` | 8,628 |
| `depression_nc` | 4,576 |
| `peak` | 72 |
| Interior rings (`sm_ring`) | 43,379 |
| **Total** | **56,655** |

## Folder Layout

| Path | Role |
| --- | --- |
| `Conda_ArcPro/` | Environment installer (`.bat` and `environment.yml`) |
| `TOPO_RERUN_UPDATE/Code/version_1.3/` | Notebook, Python scripts, tests, and `data/output/` |
| `TOPO_RERUN_UPDATE/FINAL-DATASET/` | Full File Geodatabase (large; keep local or share separately from GitHub) |
| `TOPO_RERUN_UPDATE/SAMPLE-TEST-DATA/` | Smaller sample shapefile / File Geodatabase |
| `README.md` | Project documentation |
| `Project_Overview_and_How_to_Run.docx` | Original project guide |

## How to Run

### Prerequisites

- Windows 64-bit.
- [Miniconda](https://docs.conda.io/en/latest/miniconda.html) or Anaconda (recommended).
- Optional: ArcGIS Pro, if ArcPy is needed in the same environment.

A plain Python and pip installation can work if GeoPandas and pyogrio wheels install cleanly, but conda-forge is more reliable on Windows for GIS binaries.

### Step A — Create the Environment

1. Open Anaconda Prompt or another terminal where Conda works.
2. Navigate to the `Conda_ArcPro` folder:

   ```bat
   cd C:\path\to\arc-pro-python\Conda_ArcPro
   ```

3. Run the installer:

   ```bat
   setup_topo_env.bat
   ```

   This creates or updates the `topo-contour-local-maxima` Conda environment from `environment.yml` and registers a Jupyter kernel. If ArcGIS Pro is installed at the default path, it can optionally write an ArcPy path file.

4. Activate the environment:

   ```bat
   conda activate topo-contour-local-maxima
   ```

5. Confirm imports:

   ```bat
   python -c "import geopandas, shapely, pyogrio; print(geopandas.__version__)"
   ```

### Step B — Run the Python Script

Recommended for the full FINAL dataset.

1. Activate the environment if it is not already active.
2. Edit `TOPO_RERUN_UPDATE/Code/version_1.3/src/process_shapefile.yml` as needed.

   The default configuration points to the FINAL File Geodatabase:

   ```yaml
   input:
     file_path: "../../../FINAL-DATASET/2ft_Contours_2018.gdb"
     layer: "Twoft_MoCo"
     columns:
       Contour: elevation
       Id: id
       Shape_Length: shape_len
   output:
     file_path: "../data/output/output_2ft_Contours_2018.shp"
   ```

3. Run the script:

   ```bat
   cd C:\path\to\arc-pro-python\TOPO_RERUN_UPDATE\Code\version_1.3\src
   python process_shapefile.py
   ```

Progress is printed to the console (steps 1–5). When finished, the output shapefile is under `data/output/`.

### Step C — Run the Jupyter Notebook

1. Activate the environment and start Jupyter from the notebooks folder:

   ```bat
   conda activate topo-contour-local-maxima
   cd C:\path\to\arc-pro-python\TOPO_RERUN_UPDATE\Code\version_1.3\notebooks
   jupyter notebook
   ```

2. Open `process_shapefile.ipynb`.
3. In the Configuration cell, set the input `file_path`, `layer`, `columns`, and output path.
4. Select **Cell → Run All**.
5. Review the Results cells and the shapefile written to the output path.

### Faster or Smaller Test Runs

Before a full-county run, try one of these options in `process_shapefile.yml` or the notebook configuration:

- Example shapefile: `../data/input/example_1/example_1.shp`
- Westwood sample: `../../../SAMPLE-TEST-DATA/contours_westwood_village_2ft_2436.shp`
- Limit features: `max_features: 3000`
- Spatial filter: `bbox: [minx, miny, maxx, maxy]` in the data CRS.

The full FINAL test county-wide dataset (approximately 1.1 million features) took around one hour or longer to process on a typical dev machine (i.e. multiple cores and AT LEAST 32 GB of RAM).

## Configuration Reference

### Common Keys

| Key | Description |
| --- | --- |
| `input.file_path` | Path to `.shp` or `.gdb` |
| `input.layer` | Feature class name inside a `.gdb`, such as `Twoft_MoCo`; optional if only one layer exists |
| `input.columns` | Map source field names to `id`, `elevation`, `type`, and `shape_len` |
| `input.columns_subset` | Columns kept for processing (include `geometry`) |
| `output.file_path` | Destination shapefile path |

### Optional Keys

| Key | Description |
| --- | --- |
| `input.bbox` | Bounding box `[minx, miny, maxx, maxy]` in the data CRS |
| `input.max_features` | Integer cap during read; useful for testing |

### Column Mapping Tips

Different datasets use different field names.

| Standard field | Example shapefile | FINAL GDB |
| --- | --- | --- |
| `id` | `OBJECTID` | `Id` |
| `elevation` | `CONTOUR` | `Contour` |
| `type` | `TYPE` | Not specified |
| `shape_len` | `SHAPE_LEN` | `Shape_Length` |

If `id` is missing, the script generates one from the row index. The `type` and `shape_len` fields are optional and filled with placeholders when absent.

## Processing Steps

1. **Step 1/5 — Pre-process:** Rename columns, retain closed rings, and convert to polygons.
2. **Step 2/5 — Find nested ring groups:** Use a spatial index for large datasets.
3. **Step 3/5 — Identify pour contours:** Mark depression and peak pour contours within each group.
4. **Step 4/5 — Flag non-concentric features:** Identify `depression_nc` and `peak_nc`.
5. **Step 5/5 — Flag interior rings:** Mark non-concentric interior rings (`sm_ring = Y`).

Export converts selected polygons back to LineString contours and writes the output shapefile.

## Output Files Produced

Location: `TOPO_RERUN_UPDATE/Code/version_1.3/data/output/`

| File | Description |
| --- | --- |
| `output_example_1_rerun.shp` | Small smoke test |
| `output_westwood_village.shp` | Sample shapefile run |
| `output_2ft_Contours_2018_subset3k.shp` | File Geodatabase check (3,000 features) |
| `output_2ft_Contours_2018.shp` | Full FINAL-DATASET result |

## Troubleshooting

| Issue | Resolution |
| --- | --- |
| Conda not found | Install Miniconda, reopen Anaconda Prompt, or adjust Conda path detection in `setup_topo_env.bat`. |
| Cannot read `.gdb` | Confirm pyogrio and GeoPandas are installed in the active environment; verify the layer name in ArcGIS Catalog. |
| `KeyError` on elevation | Update `input.columns` so `CONTOUR`, `Contour`, or the equivalent source field maps to `elevation`. |
| Multiple layers error | Set `input.layer` explicitly in the YAML or notebook. |
| Slow processing on FINAL | Expected for approximately one million rings; use `bbox` or `max_features` for initial area-of-interest tests. |
| Older `setup_arcpy_pro_2_x_new.bat` installer | The legacy script now calls `setup_topo_env.bat`. Prefer the new script and `environment.yml`. |

## Quick Start Checklist

- [ ] Install Miniconda (64-bit).
- [ ] Run `Conda_ArcPro\setup_topo_env.bat`.
- [ ] Run `conda activate topo-contour-local-maxima`.
- [ ] Edit `TOPO_RERUN_UPDATE\Code\version_1.3\src\process_shapefile.yml` if needed.
- [ ] Navigate to `version_1.3\src` and run `python process_shapefile.py`, or open `notebooks/process_shapefile.ipynb` and select **Cell → Run All**.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
