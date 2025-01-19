from typing import List
from src.report_builder import Report
from src.transaction_history import TxJSON, TxHistory
from src.analysis import Result
from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
import json


def main() -> None:
    # 1. Get Data
    # TODO: Connect to an injestor that polls the data from start/end datess
    with open("./tmp/snap3.json", "r") as file:
        # unpack the object to be in the correct form
        data: List[TxJSON] = json.load(file)["data"]["snapshot"]["transactions"]

    # 2. Load into history
    history: TxHistory = TxHistory()
    history.json_to_history(data)

    # 3. Complete analyses
    res1: Result = ObjectsPerTransaction().analyse(history)
    res2: Result = ObjectPopularity().analyse(history)

    # 4. Build a report
    report = Report()
    report.generate([res1, res2])
    report.save()


if __name__ == "__main__":
    main()
