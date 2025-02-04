#include "object_popularity.h"

// define the constructor
ObjectPopularity::ObjectPopularity() = default;

// define process method

// in this case will increment a counter on a python dict for each obj in transaction
void ObjectPopularity::process(const Tx& tx) {
    for (const ChainObject& obj : tx.getObjects()) {
        std::string address = obj.address;

        // If the object exists, increment count, otherwise initialize it
        if (result.contains(address)) {
            result[py::str(address)] = py::cast<int>(result[py::str(address)]) + 1;
        } else {
            result[py::str(address)] = 1;
        }
    }
}

// define the gen_res method
// in this case just returns the python dict, but you can make it add other metadata to the python dict before returning it
// similar to a result object
py::dict ObjectPopularity::gen_res() {
    return result;
}