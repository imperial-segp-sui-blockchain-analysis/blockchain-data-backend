from typing import Generator, List, Type
from src.pipeline import Pipeline
from src.report_builder import Report
from src.result_generator import ResultGenerator
from src.transaction_history import ChainObject, Tx
from src.analysis import Analysis
from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
from src.ingest import Ingestor


def main() -> None:
    # 1. Get Data
    def get_input_stream() -> Generator[Tx, None, None]:
        start = 1737373456000
        end = 1737373906000
        ingestor = Ingestor(1737373456000, 1737373906000)
        json_data = ingestor.run()
        for transaction in json_data:
            unix_time: float = transaction["timestamp"]
            print(round(((unix_time - start) / (end - start)) * 100))
            objects: List[ChainObject] = [
                ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
            ]
            yield Tx(unix_time, objects)

    # 2. setup pipeline data
    anal_list: List[Type[Analysis]] = [ObjectsPerTransaction, ObjectPopularity]
    res_get = ResultGenerator(Report(), len(anal_list)).generator()
    input_stream: Generator[Tx, None, None] = get_input_stream()

    # 3. Run pipeline
    pipeline: Pipeline = Pipeline(anal_list, input_stream, res_get)

    pipeline.run()

    res_get.close()


if __name__ == "__main__":
    main()
