#ifndef OBJECT_POPULARITY_H
#define OBJECT_POPULARITY_H

#include "analysis.h"
#include "transaction_history.h"

namespace py = pybind11;

class ObjectPopularity : public Analysis {
private:
    std::vector<Tx> transactions;
    py::dict result;

public:
    ObjectPopularity();
    void process(const Tx& tx) override;
    py::dict gen_res() override;
};

#endif
