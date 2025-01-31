#include <pybind11/pybind11.h>
#include <pybind11/stl.h>  // Required for std::vector conversion
#include "transaction_history.h"  // Assuming Tx is defined here
#include "analysis.h"
#include "test_analysis.h"

namespace py = pybind11;

ChainObject python_chainobject_to_cpp(const py::handle& py_obj) {
    std::string address = py_obj.attr("address").cast<std::string>();
    return ChainObject(address);
}

// Function to convert a Python Tx to a C++ Tx
Tx python_tx_to_cpp_tx(const py::object& py_tx) {
    // Extract fields from Python Tx
    std::time_t unix_time = py_tx.attr("unix_time").cast<std::time_t>();  // Assuming unix_time is a float
    

    std::vector<ChainObject> objects;
    for (const auto& py_obj : py_tx.attr("objects")) {
        objects.push_back(python_chainobject_to_cpp(py_obj));
    }

    // Return a new C++ Tx object
    return Tx(unix_time, objects);
}

// Pybind11 module definition
PYBIND11_MODULE(analysis_cpp, m) {
    // // Bind ChainObject class to Python
    // py::class_<ChainObject>(m, "ChainObject")
    //     .def(py::init<std::string>())  // Constructor
    //     .def("get_address", [](const ChainObject& obj) { return obj.address; });

    // // Bind Tx class to Python
    // py::class_<Tx>(m, "Tx")
    //     .def(py::init<std::time_t, std::vector<ChainObject>>())  // Match constructor
    //     .def("to_string", &Tx::to_string);

    // Bind Analysis class to python
    py::class_<Analysis, std::shared_ptr<Analysis>>(m, "Analysis")
        .def("process", &Analysis::process)
        .def("gen_res", &Analysis::gen_res);
    
    // block below must be repeated for every analysis created in cpp, replace TestAnalysis with the class name
    py::class_<TestAnalysis, Analysis, std::shared_ptr<TestAnalysis>>(m, "TestAnalysis")
        .def(py::init<>())  // Default constructor
        .def("process", [](TestAnalysis &self, const py::object &py_tx) {
            self.process(python_tx_to_cpp_tx(py_tx));  // Convert and call process()
        })
        .def("gen_res", &TestAnalysis::gen_res);
}