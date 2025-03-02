from typing import Any, List

from src.async_preprocess.ticket_manager import TicketManager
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
    ticket_manager = TicketManager()

    try:
        while True:
            start, end = ticket_manager.get_ticket()
            for chunk, start_chunk, end_chunk in ChunkedIngestorSource(
                start, end
            ).get_input_stream():
                anal_list: List[Analysis[Any]] = [
                    ObjectPopularity(),
                    ObjectsPerTransaction(),
                    ChainLoad(),
                    ObjectPeriodicity(),
                    ObjectClustering(),
                ]

                print(
                    f"[CHUNKER INFO]: Generating chunk for time range: {start_chunk}-{end_chunk}."
                )

                chunk_source: NewSource[Tx] = NewSource.from_iterable(chunk)
                mongo_consumer = MongoConsumer(mongo_client, start_chunk, end_chunk)

                pipeline: Pipeline[Tx, AnalysisState] = Pipeline(
                    chunk_source, anal_list, mongo_consumer
                )

                pipeline.run()
                print(
                    f"[CHUNKER INFO] Written chunk to DB for time range: {start_chunk}-{end_chunk}."
                )

    except Exception as e:
        print(f"An error inside chunker service occurred: {e}")


if __name__ == "__main__":
    main()
