cmake_minimum_required(VERSION 3.12)
project(AnalysisCpp)

set(CMAKE_CXX_STANDARD 17)

# Find Pybind11 (make sure it's installed globally)
find_package(pybind11 REQUIRED)

# Define the shared library (Python extension)
add_library(analysis_cpp MODULE 
    bindings.cpp 
    object_popularity.cpp
    # Add cpp files here
)

target_link_libraries(analysis_cpp PRIVATE pybind11::module)
set_target_properties(analysis_cpp PROPERTIES POSITION_INDEPENDENT_CODE ON)