@echo off
REM Build script for C++ thermal analysis module (Windows)

set SCRIPT_DIR=%~dp0
set BUILD_DIR=%SCRIPT_DIR%build
set PYTHON_DIR=%SCRIPT_DIR%..\python

echo Building thermal_analysis_py module...

REM ------------------------------------------------------------------
REM Auto-detect and activate Visual Studio Build Tools (vcvars64.bat)
REM ------------------------------------------------------------------
set "VS_DEV_CMD="
setlocal EnableDelayedExpansion
if not defined VSCMD_VER (
    echo Searching for Visual Studio Build Tools...
    set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
    
    if exist "!VSWHERE!" (
        for /f "usebackq tokens=*" %%i in (`"!VSWHERE!" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do (
            set "VS_INSTALL_PATH=%%i"
        )
    )
    
    if defined VS_INSTALL_PATH (
        echo Found Visual Studio at: !VS_INSTALL_PATH!
        if exist "!VS_INSTALL_PATH!\VC\Auxiliary\Build\vcvars64.bat" (
            set "VS_DEV_CMD=!VS_INSTALL_PATH!\VC\Auxiliary\Build\vcvars64.bat"
        ) else (
            echo WARNING: vcvars64.bat not found in VS installation.
        )
    ) else (
        echo WARNING: Visual Studio Build Tools not found via vswhere.
        echo Attempting standard path...
        if exist "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" (
             echo Found vcvars64.bat at standard location.
             set "VS_DEV_CMD=C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
        )
    )
)
endlocal & set "VS_DEV_CMD=!VS_DEV_CMD!"

if defined VS_DEV_CMD (
    echo Activating VS environment...
    call "%VS_DEV_CMD%" >nul
)

REM Check Python version - MUST be 3.12
python --version
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYTHON_VERSION=%%v
echo Detected Python version: %PYTHON_VERSION%

REM Verify it's Python 3.12
echo %PYTHON_VERSION% | findstr /C:"3.12" >nul
if errorlevel 1 (
    echo ERROR: Python 3.12 is required, but found %PYTHON_VERSION%
    echo Please activate the correct Python environment or install Python 3.12
    echo You can use: py -3.12 to use Python 3.12 if installed
    exit /b 1
)

REM Get Python executable path
for /f "delims=" %%p in ('python -c "import sys; print(sys.executable)"') do set PYTHON_EXE=%%p
echo Using Python executable: %PYTHON_EXE%

REM Get Python version for DLL name
for /f "tokens=2" %%i in ('python -c "import sys; print(sys.version_info.major, sys.version_info.minor)"') do set PYTHON_MINOR=%%i
for /f "tokens=1" %%i in ('python -c "import sys; print(sys.version_info.major, sys.version_info.minor)"') do set PYTHON_MAJOR=%%i
set PYTHON_DLL_NAME=python%PYTHON_MAJOR%%PYTHON_MINOR%.dll
echo Python DLL name: %PYTHON_DLL_NAME%

REM CLEAN BUILD - remove build directory to ensure no stale cache
if exist "%BUILD_DIR%" (
    echo Cleaning build directory...
    rd /s /q "%BUILD_DIR%"
)

REM Create build directory
mkdir "%BUILD_DIR%"
cd /d "%BUILD_DIR%"

REM Configure with CMake - EXPLICITLY use Python 3.12 for BOTH Modern and Classic CMake variables
REM This forces pybind11 to use the correct Python
cmake .. -DPython_EXECUTABLE="%PYTHON_EXE%" -DPYTHON_EXECUTABLE="%PYTHON_EXE%"

REM Verify CMake detected the correct Python version
echo.
echo Verifying CMake configuration...
findstr /C:"Python version" CMakeCache.txt | findstr /C:"3.12"
if errorlevel 1 (
    echo WARNING: CMake may not have detected Python 3.12 correctly
    echo Check CMakeCache.txt for Python version
    echo.
    echo CMakeCache.txt Python version info:
    findstr /C:"Python version" CMakeCache.txt
)

REM Build
cmake --build . --config Release

REM Ensure python directory exists
if not exist "%PYTHON_DIR%" mkdir "%PYTHON_DIR%"

REM Copy module to python directory (check multiple possible locations)
set MODULE_COPIED=0
if exist "%PYTHON_DIR%\thermal_analysis_py.pyd" (
    echo Module found: %PYTHON_DIR%\thermal_analysis_py.pyd
    set MODULE_COPIED=1
) else if exist "%PYTHON_DIR%\Release\thermal_analysis_py.pyd" (
    copy "%PYTHON_DIR%\Release\thermal_analysis_py.pyd" "%PYTHON_DIR%\" >nul
    echo Module built successfully: %PYTHON_DIR%\thermal_analysis_py.pyd
    set MODULE_COPIED=1
) else if exist "..\python\Release\thermal_analysis_py.pyd" (
    copy "..\python\Release\thermal_analysis_py.pyd" "%PYTHON_DIR%\" >nul
    echo Module built successfully: %PYTHON_DIR%\thermal_analysis_py.pyd
    set MODULE_COPIED=1
) else if exist "Release\thermal_analysis_py.pyd" (
    copy "Release\thermal_analysis_py.pyd" "%PYTHON_DIR%\" >nul
    echo Module built successfully: %PYTHON_DIR%\thermal_analysis_py.pyd
    set MODULE_COPIED=1
) else if exist "thermal_analysis_py.pyd" (
    copy "thermal_analysis_py.pyd" "%PYTHON_DIR%\" >nul
    echo Module built successfully: %PYTHON_DIR%\thermal_analysis_py.pyd
    set MODULE_COPIED=1
)

if %MODULE_COPIED%==0 (
    echo Error: Module not found after build
    echo Searching in: %PYTHON_DIR%\Release\
    dir "%PYTHON_DIR%\Release\" 2>nul
    exit /b 1
)

REM Copy Python DLL to calculations/python (ensure it's in the right place)
setlocal EnableDelayedExpansion
if not exist "%PYTHON_DIR%\%PYTHON_DLL_NAME%" (
    echo Searching for Python DLL...
    
    REM First check if CMake already copied it to the output directory
    if exist "%PYTHON_DIR%\Release\%PYTHON_DLL_NAME%" (
        copy "%PYTHON_DIR%\Release\%PYTHON_DLL_NAME%" "%PYTHON_DIR%\" >nul
        echo Python DLL copied from Release folder: %PYTHON_DIR%\%PYTHON_DLL_NAME%
    ) else if exist "..\python\Release\%PYTHON_DLL_NAME%" (
        copy "..\python\Release\%PYTHON_DLL_NAME%" "%PYTHON_DIR%\" >nul
        echo Python DLL copied from build output: %PYTHON_DIR%\%PYTHON_DLL_NAME%
    ) else (
        REM Try to find it from Python installation
        for %%p in ("%PYTHON_EXE%") do (
            set PYTHON_EXE_DIR=%%~dp
            if exist "!PYTHON_EXE_DIR!%PYTHON_DLL_NAME%" (
                copy "!PYTHON_EXE_DIR!%PYTHON_DLL_NAME%" "%PYTHON_DIR%\" >nul
                echo Python DLL copied from Python installation: %PYTHON_DIR%\%PYTHON_DLL_NAME%
            ) else if exist "!PYTHON_EXE_DIR!DLLs\%PYTHON_DLL_NAME%" (
                copy "!PYTHON_EXE_DIR!DLLs\%PYTHON_DLL_NAME%" "%PYTHON_DIR%\" >nul
                echo Python DLL copied from Python DLLs folder: %PYTHON_DIR%\%PYTHON_DLL_NAME%
            )
        )
    )
) else (
    echo Python DLL already exists: %PYTHON_DIR%\%PYTHON_DLL_NAME%
)
endlocal

echo.
echo Build complete!
echo Verifying module was built for Python 3.12...
python -c "import sys; print(f'Python {sys.version_info.major}.{sys.version_info.minor}')"
