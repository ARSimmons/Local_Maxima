# Contour Highest Elevation (Local Maxima)

## Description

Python tools that select and extract the **outer contour line surrounding a depression** (and related peak / non-concentric cases) from 2-ft contour data. Used for DSA mapping “local maxima” (peaks and depressions).

Supports:

- **Shapefile** (`.shp`)
- **Esri File Geodatabase** (`.gdb` folder)

## Directory structure

- `data/input/` — small example inputs
- `data/output/` — written results
- `notebooks/process_shapefile.ipynb` — interactive run
- `src/process_shapefile.py` — CLI / script entry point
- `src/process_shapefile.yml` — paths + column mapping
- `src/helpers/` — geometry + I/O helpers
- `src/tests/` — unit tests

## Installation

**Recommended (Windows):** use the redesigned Conda installer one level up:

```bat
cd ..\..\..\..\Conda_ArcPro
setup_topo_env.bat
conda activate topo-contour-local-maxima
```

Or:

```bash
conda env create -f ../../../../Conda_ArcPro/environment.yml
conda activate topo-contour-local-maxima
```

Pip fallback (only if GDAL/pyogrio wheels install cleanly):

```bash
pip install -r requirements.txt
```

## Usage

### Option 1 — Jupyter

1. Open `notebooks/process_shapefile.ipynb`
2. Edit the `config` dict (input path, optional `layer` for `.gdb`, column map, output path)
3. **Cell → Run All**

### Option 2 — Script

Edit `src/process_shapefile.yml`, then:

```bash
cd src
python process_shapefile.py
```

### FINAL-DATASET example

```yaml
input:
  file_path: "../../../FINAL-DATASET/2ft_Contours_2018.gdb"
  layer: null   # set feature-class name if auto-detect fails
  columns:
    OBJECTID: id
    CONTOUR: elevation
```

Output defaults to `data/output/output_2ft_Contours_2018.shp`.

## Algorithm (high level)

1. Keep closed contour rings; treat as polygons
2. Find nested ring **groups**
3. Within each group (sorted by area), find depression pour contours and peaks
4. Flag non-concentric depressions / peaks
5. Flag non-concentric interior rings (`sm_ring`)
6. Export selected contours as lines
