#ifndef TRANSACTION_HISTORY_H
#define TRANSACTION_HISTORY_H

#include <sstream>
#include <vector>
#include <ctime>

struct ChainObject {
    std::string address;

    ChainObject(std::string add): address(add) {};
};

class Tx {
private:
    std::time_t unix_time;
    std::vector<ChainObject> objects;

public:
    Tx(std::time_t time, const std::vector<ChainObject> objs)
        : unix_time(time), objects(std::move(objs)) {}

    std::string format_timestamp() const {
        std::tm* utc_time = std::gmtime(&unix_time);  // Convert to UTC

        char buffer[50];
        std::strftime(buffer, sizeof(buffer), "(%b %d, %Y %H:%M:%S +UTC)", utc_time);
        return std::string(buffer);
    }

    std::string to_string() const {
        std::ostringstream oss;
        oss << "Transaction:\n";
        oss << "Timestamp: " << format_timestamp() << "\n";
        oss << "Information on Objects:\n";

        for (const auto& obj : objects) {
            oss << obj.address << "\n";
        }

        return oss.str();
    }

    time_t getTimestamp() const {
        return unix_time;
    }

    std::vector<ChainObject> getObjects() const {
        return objects;
    }
};

#endif // TRANSACTION_HISTORY_H