#ifndef ANALYSIS_H
#define ANALYSIS_H

#include <string>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

namespace py = pybind11;

class Tx;

class Analysis {
public:
    // Virtual destructor to ensure proper cleanup
    virtual ~Analysis() = default;
    
    virtual py::dict gen_res() = 0; // generate the result when called
    virtual void process(const Tx& tx) = 0; // process a transaction
};

#endif // ANALYSIS_H