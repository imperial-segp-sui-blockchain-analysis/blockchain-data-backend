import argparse
from typing import Any, List

from pymongo import MongoClient

from src.analysis.analysis_state import AnalysisState
from src.async_preprocess.chunker import ChunkedIngestorSource
from src.pipeline.ingestor_pipeline.ingest_online import OnlineIngestorSource
from src.aggregate.aggregate import MONGO_URI
from src.analysis.chain_load import ChainLoad
from src.analysis.object_periodicity import ObjectPeriodicity
from src.analysis.object_popularity import ObjectPopularity
from src.analysis.objects_per_transaction import ObjectsPerTransaction
from src.async_preprocess.mongo_consumer import MongoConsumer
from src.transaction_history import Tx
from src.pipeline.pipeline import Pipeline
from src.pipeline.stage import NewSource, Stage


def predicate(item: Tx, start: int, end_mini: int) -> bool:
    return start <= item.unix_time < end_mini


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Asynchronous ingestor preprocessing service."
    )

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
    input_stream = OnlineIngestorSource(args.start, args.end)

    anal_list: List[Stage[Any, Any]] = [
        ObjectPopularity(),
        ObjectsPerTransaction(),
        ChainLoad(),
        ObjectPeriodicity(),
    ]

    for chunk, start_chunk, end_chunk in ChunkedIngestorSource(
        input_stream, args.range, args.start, args.end, predicate
    ).get_input_stream():

        mongo_consumer = MongoConsumer(MongoClient(MONGO_URI), start_chunk, end_chunk)

        chunk_source: NewSource[Tx] = NewSource.from_iterable(chunk)

        pipeline: Pipeline[Tx, AnalysisState] = Pipeline(
            chunk_source, anal_list, mongo_consumer
        )

        pipeline.run()

        mongo_consumer.close()
        print("[INFO] Written to database.")


if __name__ == "__main__":
    main()
