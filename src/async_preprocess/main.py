import argparse
from typing import Any, List


from src.async_preprocess import chunker
from src.database.mongo_client import mongo_client
from src.analysis.object_clustering import ObjectClustering
from src.analysis.analysis import Analysis
from src.analysis.analysis_state import AnalysisState
from src.async_preprocess.chunker import ChunkedIngestorSource
from src.analysis.chain_load import ChainLoad
from src.analysis.object_periodicity import ObjectPeriodicity
from src.analysis.object_popularity import ObjectPopularity
from src.analysis.objects_per_transaction import ObjectsPerTransaction
from src.async_preprocess.mongo_consumer import MongoConsumer
from src.transaction_history import Tx
from src.pipeline.pipeline import Pipeline
from src.pipeline.stage import NewSource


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

    # Ensure that the start and end dates are rounded to the nearest chunk range
    args = parser.parse_args()
    if (args.start % chunker.CHUNK_RANGE) != 0 or (args.end % chunker.CHUNK_RANGE) != 0:
        raise ValueError(
            "Start and end timestamps must be rounded to the nearest chunk range."
        )

    # Ensure that the range between start and end can be evenly divdied into chunks
    if (args.end - args.start) % chunker.CHUNK_RANGE != 0:
        raise ValueError(
            "The range between start and end timestamps must be evenly divisible by the chunk range."
        )

    for chunk, start_chunk, end_chunk in ChunkedIngestorSource(
        args.start, args.end
    ).get_input_stream():
        anal_list: List[Analysis[Any]] = [
            ObjectPopularity(),
            ObjectsPerTransaction(),
            ChainLoad(),
            ObjectPeriodicity(),
            ObjectClustering(),
        ]

        chunk_source: NewSource[Tx] = NewSource.from_iterable(chunk)
        mongo_consumer = MongoConsumer(mongo_client, start_chunk, end_chunk)

        pipeline: Pipeline[Tx, AnalysisState] = Pipeline(
            chunk_source, anal_list, mongo_consumer
        )

        pipeline.run()
        print(f"[INFO] Written to database for time range: {start_chunk}-{end_chunk}.")


if __name__ == "__main__":
    main()
