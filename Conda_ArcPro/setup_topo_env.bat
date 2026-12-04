@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM ============================================================================
REM  setup_topo_env.bat
REM  Creates a local Conda environment for process_shapefile (shapefile + FileGDB).
REM
REM  What this replaces:
REM    setup_arcpy_pro_2_x_new.bat (Python 3.6 + manual ArcPy .pyd copy — obsolete)
REM
REM  Requirements:
REM    - Miniconda or Anaconda (64-bit)
REM    - Optional: ArcGIS Pro (only needed if you also want ArcPy in the same env)
REM
REM  Usage:
REM    1) Install Miniconda: https://docs.conda.io/en/latest/miniconda.html
REM    2) Open "Anaconda Prompt" (or cmd where conda is on PATH)
REM    3) cd to this folder and run:  setup_topo_env.bat
REM    4) Activate:  conda activate topo-contour-local-maxima
REM    5) Run notebook or:  python ..\TOPO_RERUN_UPDATE\Code\version_1.3\src\process_shapefile.py
REM ============================================================================

set "ENV_NAME=topo-contour-local-maxima"
set "SCRIPT_DIR=%~dp0"
set "ENV_FILE=%SCRIPT_DIR%environment.yml"

REM --- Locate conda ---
set "CONDA_EXE="
where conda >nul 2>&1 && set "CONDA_EXE=conda"
if not defined CONDA_EXE if exist "%USERPROFILE%\miniconda3\Scripts\conda.exe" set "CONDA_EXE=%USERPROFILE%\miniconda3\Scripts\conda.exe"
if not defined CONDA_EXE if exist "%USERPROFILE%\anaconda3\Scripts\conda.exe" set "CONDA_EXE=%USERPROFILE%\anaconda3\Scripts\conda.exe"
if not defined CONDA_EXE if exist "%LOCALAPPDATA%\miniconda3\Scripts\conda.exe" set "CONDA_EXE=%LOCALAPPDATA%\miniconda3\Scripts\conda.exe"
if not defined CONDA_EXE if exist "C:\ProgramData\miniconda3\Scripts\conda.exe" set "CONDA_EXE=C:\ProgramData\miniconda3\Scripts\conda.exe"

if not defined CONDA_EXE (
  echo ERROR: conda.exe not found.
  echo Install Miniconda 64-bit and re-open this prompt, or edit CONDA_EXE in this script.
  exit /b 1
)

echo Using conda: %CONDA_EXE%
echo Environment file: %ENV_FILE%
echo.

if not exist "%ENV_FILE%" (
  echo ERROR: environment.yml not found next to this script.
  exit /b 1
)

REM --- Create or update env from environment.yml ---
"%CONDA_EXE%" env list | findstr /I /C:"%ENV_NAME%" >nul
if errorlevel 1 (
  echo Creating conda env "%ENV_NAME%" ...
  "%CONDA_EXE%" env create -f "%ENV_FILE%"
  if errorlevel 1 exit /b 1
) else (
  echo Updating existing conda env "%ENV_NAME%" ...
  "%CONDA_EXE%" env update -f "%ENV_FILE%" --prune
  if errorlevel 1 exit /b 1
)

REM --- Optional: wire ArcGIS Pro ArcPy into this env (Pro 2.x / 3.x) ---
set "ARCPRO_ROOT=C:\Program Files\ArcGIS\Pro"
set "ARCPRO_PY=%ARCPRO_ROOT%\bin\Python\envs\arcgispro-py3"
set "WIRE_ARCPY=0"
if exist "%ARCPRO_PY%\python.exe" set "WIRE_ARCPY=1"

if "%WIRE_ARCPY%"=="1" (
  echo.
  echo ArcGIS Pro detected at: %ARCPRO_ROOT%
  echo Writing ArcPy path file into the conda env site-packages ...
  for /f "delims=" %%i in ('"%CONDA_EXE%" run -n %ENV_NAME% python -c "import site; print(site.getsitepackages()[-1])"') do set "SITE_PKGS=%%i"
  if defined SITE_PKGS (
    > "%SITE_PKGS%\ArcGISPro.pth" (
      echo %ARCPRO_ROOT%\bin
      echo %ARCPRO_ROOT%\Resources\ArcPy
      echo %ARCPRO_ROOT%\Resources\ArcToolkit
      echo %ARCPRO_PY%\Lib\site-packages
    )
    echo ArcPy path file: %SITE_PKGS%\ArcGISPro.pth
    echo NOTE: ArcPy is optional for process_shapefile — geopandas reads .shp and .gdb.
  ) else (
    echo WARNING: Could not resolve site-packages; skipped ArcPy wiring.
  )
) else (
  echo.
  echo ArcGIS Pro not found — continuing with geopandas/pyogrio only.
  echo That is enough for shapefiles and FileGDBs via the OpenFileGDB driver.
)

echo.
echo Registering Jupyter kernel ...
"%CONDA_EXE%" run -n %ENV_NAME% python -m ipykernel install --user --name %ENV_NAME% --display-name "Python (%ENV_NAME%)" >nul 2>&1

echo.
echo ============================================================================
echo  Setup complete.
echo  Activate with:   conda activate %ENV_NAME%
echo  Smoke test:      conda run -n %ENV_NAME% python -c "import geopandas, shapely, pyogrio; print('OK', geopandas.__version__)"
echo ============================================================================
endlocal
exit /b 0
