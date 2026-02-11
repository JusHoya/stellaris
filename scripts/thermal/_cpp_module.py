"""
Shared utility for importing the C++ thermal_analysis_py module.

This module handles DLL path setup and provides a safe import mechanism
for the compiled C++ extension module.
"""

import os
import sys
from pathlib import Path
from typing import Optional

# Try to find the thermal_analysis_py module
# It could be in the original experiment location or in the current directory
_thermal_analysis_py = None
_thermal_analysis_py_path: Optional[Path] = None


def _setup_dll_paths():
    """Setup DLL search paths for Windows."""
    if sys.platform == 'win32':
        # Add current directory
        dll_dir = Path(__file__).parent
        os.add_dll_directory(str(dll_dir))
        
        # Add Python executable directory
        python_dir = Path(sys.executable).parent
        os.add_dll_directory(str(python_dir))
        
        # Add base Python installation directory
        python_base = Path(sys.base_prefix)
        os.add_dll_directory(str(python_base))
        
        # Add base Python DLLs subdirectory
        python_dlls = python_base / "DLLs"
        if python_dlls.exists():
            os.add_dll_directory(str(python_dlls))
        
        # Also add to PATH for compatibility
        current_path = os.environ.get('PATH', '')
        dll_paths = [
            str(dll_dir),
            str(python_dir),
            str(python_base),
            str(python_dlls) if python_dlls.exists() else None
        ]
        for dll_path in dll_paths:
            if dll_path and dll_path not in current_path:
                os.environ['PATH'] = dll_path + os.pathsep + os.environ.get('PATH', '')


def _find_thermal_analysis_py():
    """Find and import thermal_analysis_py module."""
    global _thermal_analysis_py, _thermal_analysis_py_path
    
    if _thermal_analysis_py is not None:
        return _thermal_analysis_py
    
    # Setup DLL paths first
    _setup_dll_paths()
    
    # Try to import from original experiment location
    experiment_path = Path(__file__).parent.parent.parent.parent / \
                     'experiments' / 'heat_flux_on_wall_tungsten' / \
                     'calculations' / 'python'
    
    if experiment_path.exists():
        # Add to sys.path temporarily
        if str(experiment_path) not in sys.path:
            sys.path.insert(0, str(experiment_path))
    
    # Try importing
    try:
        import thermal_analysis_py
        _thermal_analysis_py = thermal_analysis_py
        _thermal_analysis_py_path = experiment_path
        return thermal_analysis_py
    except ImportError:
        # Try importing from current directory
        try:
            # Check if .pyd file exists in experiment location
            pyd_file = experiment_path / 'thermal_analysis_py.pyd'
            if pyd_file.exists():
                # Try importing with explicit path
                import importlib.util
                spec = importlib.util.spec_from_file_location(
                    "thermal_analysis_py", pyd_file
                )
                thermal_analysis_py = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(thermal_analysis_py)
                _thermal_analysis_py = thermal_analysis_py
                _thermal_analysis_py_path = experiment_path
                return thermal_analysis_py
        except Exception:
            pass
    
    # If all else fails, raise informative error
    raise ImportError(
        f"Could not import thermal_analysis_py module.\n"
        f"Please ensure:\n"
        f"  1. The module is built for Python {sys.version_info.major}.{sys.version_info.minor}\n"
        f"  2. thermal_analysis_py.pyd is in: {experiment_path}\n"
        f"  3. Visual C++ Redistributables are installed\n"
        f"  4. All DLL dependencies are available\n"
        f"\nTo rebuild:\n"
        f"  cd fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp\n"
        f"  .\\build.bat"
    )


def get_thermal_analysis_py():
    """Get the thermal_analysis_py module."""
    return _find_thermal_analysis_py()


def get_module_path() -> Optional[Path]:
    """Get the path where thermal_analysis_py module is located."""
    _find_thermal_analysis_py()
    return _thermal_analysis_py_path

