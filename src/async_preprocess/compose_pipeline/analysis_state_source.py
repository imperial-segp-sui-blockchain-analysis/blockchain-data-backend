import base64
from functools import reduce
import json
from typing import Dict, Generator, List

from src.pipeline.ingestor_pipeline.ingest_online import OnlineIngestorSource

from src.async_preprocess.chunker import CHUNK_RANGE
from src.async_preprocess.mongo_consumer import MongoConsumer
from src.pipeline.consumer import Accumulator
from src.analysis.analysis import Analysis

from src.pipeline.pipeline import Pipeline
from src.analysis.analysis_state import AnalysisState
from src.database.mongo_client import mongo_client
from src.pipeline.stage import NewSource, Source


class AnalysisStateSource(Source[AnalysisState]):

    def __init__(self, start: int, end: int, exp_states: List[AnalysisState]) -> None:
        # align the start and the end to be slightly larger chunk-wise
        self.start = start - start % CHUNK_RANGE
        self.end = CHUNK_RANGE * round(end / CHUNK_RANGE)
        self.chunk_range = CHUNK_RANGE

        self.exp_states = {state.__class__.__name__: state for state in exp_states}

        db = mongo_client["preprocess"]
        self.data = db["results"]
        self.chunk_metadata = db["chunk_metadata"]

    def get_input_stream(self) -> Generator[AnalysisState, None, None]:
        curr = self.start
        while curr < self.end:
            # Search for a metadata record with this range
            metadata = self.chunk_metadata.find_one(
                {"start": curr, "end": curr + self.chunk_range}
            )

            states_missed = self.exp_states.copy()

            if metadata:
                # Retrieve each result using ObjectId from metadata
                results_to_chunk_ids: Dict[str, List[str]] = metadata["chunk_ids"]

                for _, chunk_id_list in results_to_chunk_ids.items():
                    chunks_dict = self.data.find({"_id": {"$in": chunk_id_list}})

                    values = []
                    for chunk in chunks_dict:
                        values.append(chunk["value"])

                    result_dict = json.loads(
                        base64.b64decode(reduce(lambda x, y: x + y, values))
                    )

                    state = AnalysisState.to_entity(result_dict)
                    # if we aren't expecting it, skip it
                    if state.__class__.__name__ not in self.exp_states:
                        continue

                    states_missed.pop(state.__class__.__name__)

                    yield state

            # in case of a cache miss, populate the db with the new states and yield them
            if states_missed:
                ingestor_source = OnlineIngestorSource(curr, curr + self.chunk_range)

                analysis_stages: List[Analysis[AnalysisState]] = list(
                    map(Analysis.to_producer, states_missed.values())
                )

                state_accumulator: Accumulator[AnalysisState] = Accumulator()

                # calculate the cache
                Pipeline(ingestor_source, analysis_stages, state_accumulator).run()

                # save the cache in the db
                missed_state_source = NewSource.from_iterable(state_accumulator.outputs)
                mongo_saver = MongoConsumer(mongo_client, curr, curr + self.chunk_range)

                Pipeline(
                    missed_state_source, [], mongo_saver, capacity=len(states_missed)
                ).run()

                yield from state_accumulator.generator()

            curr += self.chunk_range


# if __name__ == "__main__":

#     exp_states: List[AnalysisState] = [
#         ObjectClusteringState.empty(),
#         # ObjectsPerTransactionState.empty(),
#         # ObjectPeriodicityState.empty(),
#     ]

#     start = 1739967120000
#     end = start + CHUNK_RANGE * 3

#     source = AnalysisStateSource(start, end, exp_states)
#     consumer = ResultConsumer("69e0004b-d6e6-4da2-9c34-c79c61d9a949")

#     compose_stages: List[ComposeAnalysis[AnalysisState]] = list(
#         map(ComposeAnalysis.to_compose, exp_states)
#     )

#     Pipeline(source, compose_stages, consumer).run()
