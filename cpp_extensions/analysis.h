#ifndef ANALYSIS_H
#define ANALYSIS_H

#include <string>

class Tx;

class Analysis {
public:
    // Virtual destructor to ensure proper cleanup
    virtual ~Analysis() = default;
    
    virtual std::string gen_res() = 0; // generate the result when called
    virtual void process(const Tx& tx) = 0; // process a transaction
};

#endif // ANALYSIS_H