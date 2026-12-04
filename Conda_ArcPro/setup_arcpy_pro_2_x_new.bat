@echo off
REM ----------------------------------------------------------------------------
REM  LEGACY WRAPPER
REM  The original setup_arcpy_pro_2_x_new.bat targeted ArcGIS Pro 2.x + Python
REM  3.6 and copied individual ArcPy .pyd files into a custom conda env.
REM  That approach is obsolete on modern ArcGIS Pro / Windows.
REM
REM  Use setup_topo_env.bat + environment.yml instead.
REM ----------------------------------------------------------------------------
echo.
echo This script has been superseded by setup_topo_env.bat
echo Launching the new installer...
echo.
call "%~dp0setup_topo_env.bat"
exit /b %ERRORLEVEL%
