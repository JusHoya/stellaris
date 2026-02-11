"""Diagnose DLL loading issues for thermal_analysis_py."""
import sys
import os
from pathlib import Path
import ctypes

print("=" * 60)
print("DLL Loading Diagnosis")
print("=" * 60)

# Python info
print(f"\nPython Information:")
print(f"  Version: {sys.version}")
print(f"  Executable: {sys.executable}")
print(f"  Architecture: {sys.maxsize > 2**32 and '64-bit' or '32-bit'}")

# Check .pyd file
pyd_path = Path(__file__).parent / "thermal_analysis_py.pyd"
print(f"\n.pyd file:")
print(f"  Path: {pyd_path}")
print(f"  Exists: {pyd_path.exists()}")
if pyd_path.exists():
    print(f"  Size: {pyd_path.stat().st_size:,} bytes")

# Check Python DLL
python_dll_name = f"python{sys.version_info.major}{sys.version_info.minor}.dll"
python_dll_path = Path(__file__).parent / python_dll_name
print(f"\nPython DLL:")
print(f"  Expected name: {python_dll_name}")
print(f"  Path: {python_dll_path}")
print(f"  Exists: {python_dll_path.exists()}")

# Add ALL possible DLL directories to search path
if sys.platform == 'win32':
    dll_dirs = []
    
    # Current directory
    dll_dir = str(Path(__file__).parent)
    dll_dirs.append(dll_dir)
    os.add_dll_directory(dll_dir)
    print(f"\nAdded to DLL search path:")
    print(f"  1. {dll_dir}")
    
    # Python executable directory (venv)
    python_dir = Path(sys.executable).parent
    dll_dirs.append(str(python_dir))
    os.add_dll_directory(str(python_dir))
    print(f"  2. {python_dir}")
    
    # Base Python installation (if different from venv)
    # Python base is usually in sys.prefix
    python_base = Path(sys.prefix)
    if python_base != python_dir:
        dll_dirs.append(str(python_base))
        os.add_dll_directory(str(python_base))
        print(f"  3. {python_base}")
        
        # Also check DLLs subdirectory
        python_dlls = python_base / "DLLs"
        if python_dlls.exists():
            dll_dirs.append(str(python_dlls))
            os.add_dll_directory(str(python_dlls))
            print(f"  4. {python_dlls}")
    
    # Also add to PATH environment variable
    current_path = os.environ.get('PATH', '')
    for d in dll_dirs:
        if d not in current_path:
            os.environ['PATH'] = d + os.pathsep + os.environ.get('PATH', '')

# Try to load DLL dependencies using ctypes
print(f"\nChecking DLL dependencies...")
try:
    # Try loading python312.dll first
    python_dll_full = str(python_dll_path)
    if python_dll_path.exists():
        try:
            ctypes.WinDLL(python_dll_full)
            print(f"  ✓ python312.dll can be loaded")
        except Exception as e:
            print(f"  ✗ Cannot load python312.dll: {e}")
    
    # Try loading the .pyd directly
    pyd_full = str(pyd_path)
    try:
        # This will show which DLLs are missing
        ctypes.WinDLL(pyd_full)
        print(f"  ✓ thermal_analysis_py.pyd can be loaded directly")
    except OSError as e:
        print(f"  ✗ Cannot load .pyd directly: {e}")
        print(f"    This usually means missing Visual C++ runtime or other dependencies")
except Exception as e:
    print(f"  Error checking DLLs: {e}")

# Try import with detailed error
print(f"\nAttempting import...")
try:
    import thermal_analysis_py
    print("✓ SUCCESS! Module imported successfully!")
    print(f"  Module: {thermal_analysis_py}")
except ImportError as e:
    print(f"✗ FAILED: {e}")
    import traceback
    traceback.print_exc()
    
    # Additional diagnostics
    print(f"\nAdditional Diagnostics:")
    print(f"  sys.path: {sys.path[:3]}...")  # First few entries
    print(f"  sys.prefix: {sys.prefix}")
    print(f"  sys.base_prefix: {sys.base_prefix}")
    
    # Check for Visual C++ runtime
    print(f"\nVisual C++ Runtime Check:")
    vc_runtimes = [
        "C:\\Windows\\System32\\msvcp140.dll",
        "C:\\Windows\\System32\\vcruntime140.dll",
        "C:\\Windows\\System32\\vcruntime140_1.dll"
    ]
    for vc_dll in vc_runtimes:
        exists = Path(vc_dll).exists()
        status = "✓" if exists else "✗"
        print(f"  {status} {Path(vc_dll).name}: {exists}")