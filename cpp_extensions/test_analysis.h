#ifndef TEST_ANALYSIS_H
#define TEST_ANALYSIS_H

#include "analysis.h"  // Include the abstract base class
#include "transaction_history.h"
#include <vector>
#include <iostream>


class TestAnalysis : public Analysis {
private:
    std::vector<Tx> transactions;

public:
    TestAnalysis() = default;

    void process(const Tx& tx) override {
        transactions.push_back(tx);
        std::cout << "Processing Tx with timestamp: " << tx.to_string() << std::endl;
    }

    std::string gen_res() override {
        std::string result = "Processed " + std::to_string(transactions.size()) + " transactions.\n";
        for (const auto& tx : transactions) {
            result += tx.to_string() + "\n";
        }
        return result;
    }
};

#endif
