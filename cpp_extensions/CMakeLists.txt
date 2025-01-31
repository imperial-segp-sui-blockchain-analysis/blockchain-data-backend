cmake_minimum_required(VERSION 3.12)
project(AnalysisCpp)

set(CMAKE_CXX_STANDARD 17)

# Find Pybind11 (works globally)
find_package(pybind11 REQUIRED)

# Define the shared library (Python extension)
add_library(analysis_cpp MODULE bindings.cpp)

# Include Pybind11
target_link_libraries(analysis_cpp PRIVATE pybind11::module)