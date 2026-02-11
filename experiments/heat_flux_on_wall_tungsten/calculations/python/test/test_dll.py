import sys
import os
from pathlib import Path

# Add DLL directories
if sys.platform == 'win32':
    current_dir = Path(__file__).parent
    os.add_dll_directory(str(current_dir))
    os.add_dll_directory(str(Path(sys.executable).parent))
    
    # Also set PATH temporarily
    dll_path = str(current_dir)
    if dll_path not in os.environ.get('PATH', ''):
        os.environ['PATH'] = dll_path + os.pathsep + os.environ.get('PATH', '')

# Now try import
try:
    import thermal_analysis_py
    print("✓ SUCCESS!")
    print(f"Module: {thermal_analysis_py}")
except Exception as e:
    print(f"✗ FAILED: {e}")
    import traceback
    traceback.print_exc()