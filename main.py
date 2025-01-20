from typing import Any, Generator, List
from src.report_builder import Report
from src.transaction_history import ChainObject, Tx, TxJSON, TxHistory
from src.analysis import Analysis, Result
from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
import json


def main() -> None:
    # 1. Get Data
    # TODO: Connect to an injestor that polls the data from start/end datess
    with open("./tmp/snap3.json", "r") as file:
        # unpack the object to be in the correct form
        data: List[TxJSON] = json.load(file)["data"]["snapshot"]["transactions"]

    def get_input_stream(json_data: List[TxJSON])-> Generator[Tx, None, None]:
        for transaction in json_data:
            unix_time: float = transaction["timestamp"]
            objects: List[ChainObject] = [
                ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
            ]
            yield Tx(unix_time, objects)

    # 2. Load into history
    anal_list: List[Any] = [ObjectsPerTransaction, ObjectPopularity]

    # 4. Build a report
    report = Report()
    def generator() -> Generator[None, Result, None]:
        for _ in range(len(anal_list)):
            res = yield
            report.add_result(res)
        report.save()
        yield

    res_get = generator()
    next(res_get)
    
    anal_list: List[Analysis] = map(lambda x : x(res_get), anal_list)

    # 3. Complete analyses
    input_stream: Generator[Tx, None, None] = get_input_stream(data)
    curr = input_stream
    for anal in anal_list:
        curr = anal.analyse(curr)
    
    for _ in curr:
        pass

    res_get.close()

if __name__ == "__main__":
    main()
