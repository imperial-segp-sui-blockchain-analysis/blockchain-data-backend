from typing import Generator, List, Type
from src.pipeline import Pipeline
from src.report_builder import Report
from src.result_generator import ResultGenerator
from src.transaction_history import ChainObject, Tx, TxJSON
from src.analysis import Analysis
from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
import json


def main() -> None:
    # 1. Get Data
    # TODO: Connect to an injestor that polls the data from start/end datess
    with open("./tmp/snap3.json", "r") as file:
        # unpack the object to be in the correct form
        data: List[TxJSON] = json.load(file)["data"]["snapshot"]["transactions"]

    def get_input_stream(json_data: List[TxJSON]) -> Generator[Tx, None, None]:
        for transaction in json_data:
            unix_time: float = transaction["timestamp"]
            objects: List[ChainObject] = [
                ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
            ]
            yield Tx(unix_time, objects)

    # 2. setup pipeline data
    anal_list: List[Type[Analysis]] = [ObjectsPerTransaction, ObjectPopularity]
    res_get = ResultGenerator(Report(), len(anal_list)).generator()
    input_stream: Generator[Tx, None, None] = get_input_stream(data)

    # 3. Run pipeline
    pipeline: Pipeline = Pipeline(anal_list, input_stream, res_get)

    pipeline.run()

    res_get.close()


if __name__ == "__main__":
    main()
