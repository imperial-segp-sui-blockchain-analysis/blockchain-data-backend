from typing import Any, Generator, List
from src.analysis.object_clustering import ObjectClusteringCompose
from src.analysis.object_popularity import ObjectPopularityCompose
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.endpoint.result_consumer import ResultConsumer
from src.pipeline.pipeline import Pipeline
from src.analysis.analysis_state import AnalysisState
from src.database.mongo_client import mongo_client
from src.pipeline.stage import Source


class AnalysisStateSource(Source[AnalysisState]):

    def __init__(self, start: int, end: int, chunk_range: int) -> None:
        self.start = start
        self.end = end
        self.chunk_range = chunk_range

        db = mongo_client["preprocess"]
        self.data = db["results"]
        self.chunk_metadata = db["chunk_metadata"]

    def get_input_stream(self) -> Generator[AnalysisState, None, None]:
        curr = self.start
        # TODO: ensure chunk alignment
        # TODO: ensure cache miss regen and save state
        while curr < self.end:
            # Search for a metadata record with this range
            metadata = self.chunk_metadata.find_one(
                {"start": curr, "end": curr + self.chunk_range}
            )

            if metadata:
                # Retrieve each result using ObjectId from metadata
                result_ids = metadata["chunk_ids"]
                states = self.data.find({"_id": {"$in": result_ids}})

                for state in states:
                    yield AnalysisState.to_entity(state)

            else:
                raise ValueError("Need the state, its not auto pulling rn")

            curr += self.chunk_range


if __name__ == "__main__":
    source = AnalysisStateSource(1737373466000, 1737373473000, 1000)
    consumer = ResultConsumer("b9121a94-2592-433e-9dd2-13138c45c849")

    compose_stages: List[ComposeAnalysis[Any]] = [
        ObjectPopularityCompose(),
        ObjectClusteringCompose(),
    ]

    pipeline = Pipeline(source, compose_stages, consumer)
    pipeline.run()
