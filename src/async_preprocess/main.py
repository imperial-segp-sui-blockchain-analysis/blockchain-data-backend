import argparse
from typing import Any, List, Type

from pymongo import MongoClient

from src.aggregate import MONGO_URI
from src.analysis.analysis import Analysis
from src.analysis.chain_load import ChainLoad
from src.analysis.object_periodicity import ObjectPeriodicity
from src.analysis.object_popularity import ObjectPopularity
from src.analysis.objects_per_transaction import ObjectsPerTransaction
from src.async_preprocess.chunker import chunked_generator, list_to_generator
from src.async_preprocess.consumer import MongoConsumer
from src.pipeline import Pipeline
from src.analysis_state_generator import AnalysisStateGenerator
from src.transaction_history import Tx
from src.utils import get_online_input_stream


def predicate(item: Tx, start: int, end_mini: int) -> bool:
    return start <= item.unix_time < end_mini


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Asynchronous ingestor preprocessing service."
    )

    # parser.add_argument(
    #     "--ingestor",
    #     type=str,
    #     required=True,
    #     help="GraphQL URL (e.g., ws://localhost:8000/graphql/ws/)",
    # )

    # parser.add_argument(
    #     "--database",
    #     type=str,
    #     required=True,
    #     help="MongoDB connection string (e.g., mongodb://admin:admin@localhost:27017/)",
    # )

    parser.add_argument(
        "--start", type=int, required=True, help="Start timestamp in milliseconds"
    )

    parser.add_argument(
        "--end", type=int, required=True, help="End timestamp in milliseconds"
    )

    parser.add_argument(
        "--range",
        type=int,
        required=True,
        help="Maximum timestamp (ms) range for MongoDB chunk",
    )

    args = parser.parse_args()

    # Start running the ingestor service
    input_stream = get_online_input_stream(args.start, args.end)

    anal_list: List[Type[Analysis]] = [
        ObjectPopularity,
        ObjectsPerTransaction,
        ChainLoad,
        ObjectPeriodicity,
    ]

    client: MongoClient[Any] = MongoClient(MONGO_URI)

    for chunk, start_chunk, end_chunk in chunked_generator(
        input_stream, args.range, args.start, args.end, predicate
    ):
        res_get = AnalysisStateGenerator(
            MongoConsumer(client, start_chunk, end_chunk), len(anal_list)
        ).generator()

        pipeline: Pipeline = Pipeline(anal_list, list_to_generator(chunk), res_get)

        pipeline.run()

        res_get.close()
        print("[INFO] Written to database.")


if __name__ == "__main__":
    main()
