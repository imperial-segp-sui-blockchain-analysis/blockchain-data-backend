import argparse
import json
from typing import Generator, List, Type
from src.chain_load import ChainLoad
from src.ingest import IngestorPool
from src.object_periodicity import ObjectPeriodicity
from src.object_popularity import ObjectPopularity
from src.pipeline import Pipeline
from src.report_builder import Report
from src.result_generator import ResultGenerator
from src.transaction_history import ChainObject, Tx, TxJSON
from src.analysis import Analysis
from src.objects_per_transaction import ObjectsPerTransaction


def get_online_input_stream() -> Generator[Tx, None, None]:
    start = 1737373456000
    end = start + 60 * 1000 * 5
    ingestor = IngestorPool(1, start, end)
    json_data = ingestor.run()
    for transaction in json_data:
        unix_time: float = transaction["timestamp"]
        # print(round(((unix_time - start) / (end - start)) * 100))
        objects: List[ChainObject] = [
            ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
        ]
        yield Tx(unix_time, objects)


def get_offline_input_stream() -> Generator[Tx, None, None]:
    print("FILE PROCESSING STARTED")
    with open("./tmp/5hourfilt.dump", "r") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue

            # Parse the JSON object
            line = line.replace("'", '"')
            transaction: TxJSON = json.loads(line)

            # Extract timestamp and objects
            unix_time: float = transaction["timestamp"]
            objects: List[ChainObject] = [
                ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
            ]

            # Yield a Tx object
            yield Tx(unix_time, objects)
        print("FILE PROCESSING ENDED")


def main() -> None:
    # 1. Get Data
    # TODO: Connect to an injestor that polls the data from start/end datess
    parser = argparse.ArgumentParser(description="Process transaction history data.")
    parser.add_argument(
        "--online", action="store_true", help="Use online ingestor to fetch data."
    )
    parser.add_argument("--offline", action="store_true", help="Use offline JSON file.")
    args = parser.parse_args()

    input_stream: Generator[Tx, None, None]
    if args.online:
        input_stream = get_online_input_stream()
    elif args.offline:
        input_stream = get_offline_input_stream()
    else:
        raise ValueError("Either --online or --offline must be specified.")

    # 2. setup pipeline data
    anal_list: List[Type[Analysis]] = [
        ObjectPopularity,
        ObjectsPerTransaction,
        ObjectPeriodicity,
        ChainLoad,
    ]
    res_get = ResultGenerator(Report(), len(anal_list)).generator()

    # 3. Run pipeline
    pipeline: Pipeline = Pipeline(anal_list, input_stream, res_get)

    pipeline.run()

    res_get.close()


if __name__ == "__main__":
    main()
