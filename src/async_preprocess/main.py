from typing import List
from src.endpoint.analysis_type import AnalysisType
from src.async_preprocess.ticket_manager import TicketManager
from src.database.mongo_client import mongo_client
from src.analysis.analysis import Analysis
from src.analysis.analysis_state import AnalysisState
from src.async_preprocess.chunker import ChunkedIngestorSource
from src.async_preprocess.mongo_consumer import MongoConsumer
from src.transaction_history import Tx
from src.pipeline.pipeline import Pipeline
from src.pipeline.stage import NewSource
import multiprocessing

NUM_PROCESS = 10


def work(start: int, end: int, anal_list: List[Analysis[AnalysisState]]) -> None:
    try:
        for chunk, start_chunk, end_chunk in ChunkedIngestorSource(
            start, end
        ).get_input_stream():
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


def main() -> None:
    ticket_manager = TicketManager()
    states = [analysis_type.to_state() for analysis_type in AnalysisType]
    anal_list = list(map(Analysis.to_producer, states))
    with multiprocessing.Pool(processes=NUM_PROCESS) as pool:
        while True:
            args = [
                (*ticket_manager.get_ticket(), anal_list) for _ in range(NUM_PROCESS)
            ]
            pool.starmap(work, args)


if __name__ == "__main__":
    main()
