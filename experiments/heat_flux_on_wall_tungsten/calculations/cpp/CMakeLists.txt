cmake_minimum_required(VERSION 3.15)
project(thermal_analysis)

# Generate compile_commands.json for IDE support
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Set output directory - go up two levels from build/ to get to calculations/python
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/../../python)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/../../python)

# Find Python 3.12 explicitly FIRST
find_package(Python 3.12 COMPONENTS Interpreter Development REQUIRED)

# Verify Python version is 3.12
if(NOT Python_VERSION_MAJOR EQUAL 3 OR NOT Python_VERSION_MINOR EQUAL 12)
    message(FATAL_ERROR 
        "Python 3.12 is required, but found Python ${Python_VERSION_MAJOR}.${Python_VERSION_MINOR}.\n"
        "Please use Python 3.12 or update CMakeLists.txt if you want to use a different version."
    )
endif()

message(STATUS "Found Python Executable: ${Python_EXECUTABLE}")
message(STATUS "Found Python Libs: ${Python_LIBRARIES}")
message(STATUS "Found Python Include: ${Python_INCLUDE_DIRS}")

# Force pybind11 to use the found Python
# We set EVERY possible variable it might check
set(PYTHON_EXECUTABLE ${Python_EXECUTABLE})
set(PYTHON_LIBRARY ${Python_LIBRARIES})
set(PYTHON_INCLUDE_DIR ${Python_INCLUDE_DIRS})
set(PYTHON_LIBRARIES ${Python_LIBRARIES})
set(PYTHON_INCLUDE_DIRS ${Python_INCLUDE_DIRS})
set(PYBIND11_PYTHON_VERSION 3.12)
set(PYBIND11_FINDPYTHON OFF) # Don't let pybind11 search again
# set(PYBIND11_NOPYTHON ON)    # We manually provided libraries

# Download pybind11 automatically using FetchContent
include(FetchContent)
FetchContent_Declare(
    pybind11
    GIT_REPOSITORY https://github.com/pybind/pybind11.git
    GIT_TAG v2.11.1
)
FetchContent_MakeAvailable(pybind11)

# Add C++ library
add_library(thermal_analysis_lib STATIC
    thermal_analysis.cpp
    material_properties.cpp
    neutron_damage.cpp
    coolant_properties.cpp
    cooling_channel.cpp
)

# Include directories
target_include_directories(thermal_analysis_lib PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}
)

# Python extension module
pybind11_add_module(thermal_analysis_py
    bindings.cpp
)

# Link libraries
target_link_libraries(thermal_analysis_py PRIVATE
    thermal_analysis_lib
    pybind11::module
)

# Windows-specific settings
if(WIN32)
    set_target_properties(thermal_analysis_py PROPERTIES SUFFIX ".pyd")
    
    # Ensure Python DLLs can be found
    set_target_properties(thermal_analysis_py PROPERTIES
        LINK_FLAGS "/SUBSYSTEM:CONSOLE"
    )
    
    # Find Python DLL path
    # Python DLL is typically in the same directory as python.exe or in DLLs subdirectory
    get_filename_component(PYTHON_DIR ${Python_EXECUTABLE} DIRECTORY)
    set(PYTHON_DLL_NAME "python${Python_VERSION_MAJOR}${Python_VERSION_MINOR}.dll")
    set(PYTHON_DLL_PATH "${PYTHON_DIR}/${PYTHON_DLL_NAME}")
    
    # Alternative locations to check
    if(NOT EXISTS "${PYTHON_DLL_PATH}")
        set(PYTHON_DLL_PATH "${PYTHON_DIR}/DLLs/${PYTHON_DLL_NAME}")
    endif()
    if(NOT EXISTS "${PYTHON_DLL_PATH}")
        set(PYTHON_DLL_PATH "${Python_LIBRARY_DIRS}/../${PYTHON_DLL_NAME}")
    endif()
    
    # Copy Python DLL to output directory (calculations/python, not calculations/cpp/python)
    add_custom_command(TARGET thermal_analysis_py POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "${PYTHON_DLL_PATH}"
        "${CMAKE_LIBRARY_OUTPUT_DIRECTORY}/${PYTHON_DLL_NAME}"
        COMMENT "Copying Python DLL (${PYTHON_DLL_NAME}) to ${CMAKE_LIBRARY_OUTPUT_DIRECTORY}"
    )
    
    # Print DLL information
    message(STATUS "Python DLL name: ${PYTHON_DLL_NAME}")
    message(STATUS "Python DLL path: ${PYTHON_DLL_PATH}")
    message(STATUS "Python DLL output: ${CMAKE_LIBRARY_OUTPUT_DIRECTORY}/${PYTHON_DLL_NAME}")
endif()

# Print build information
message(STATUS "Building thermal_analysis_py module")
message(STATUS "Python module will be installed to: ${CMAKE_LIBRARY_OUTPUT_DIRECTORY}")
message(STATUS "Python executable: ${Python_EXECUTABLE}")
message(STATUS "Python version: ${Python_VERSION}")
message(STATUS "Python version major: ${Python_VERSION_MAJOR}")
message(STATUS "Python version minor: ${Python_VERSION_MINOR}")

# Verify Python 3.12 requirement
if(NOT Python_VERSION_MAJOR EQUAL 3 OR NOT Python_VERSION_MINOR EQUAL 12)
    message(WARNING "Expected Python 3.12, but found ${Python_VERSION}. The module may not work correctly.")
endif()
