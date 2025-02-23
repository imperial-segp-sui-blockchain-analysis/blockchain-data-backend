from typing import Any, List

from src.analysis.analysis import Analysis
from src.endpoint.result_consumer import ResultConsumer
from src.pipeline.ingestor_pipeline.ingest_offline import OfflineIngestorSource
from src.pipeline.ingestor_pipeline.ingest_online import OnlineIngestorSource

from abc import ABC, abstractmethod

from src.pipeline.pipeline import Pipeline


class Endpoint(ABC):
    """Fetches the information from the data source

    Args:
        ABC: An abstract base class
    """

    @abstractmethod
    def run(self) -> None:
        """Fetches the data from the data source

        Returns:
            Dict[str, List[PairData]]: A dictionary of the data fetched
        """
        pass


# TODO: get rid of these classes altogether
class OfflineEndpoint(Endpoint):
    def __init__(self, anal_list: List[Analysis[Any]]) -> None:
        self.anal_list = anal_list

    def run(self) -> None:
        input_source = OfflineIngestorSource()
        consumer = ResultConsumer("")
        Pipeline(input_source, self.anal_list, consumer).run()
        consumer.close()


class OnlineEndpoint(Endpoint):
    def __init__(
        self, anal_list: List[Analysis[Any]], start: int, end: int, analysis_id: str
    ) -> None:
        self.start = start
        self.end = end
        self.analysis_id = analysis_id
        self.anal_list = anal_list

    def run(self) -> None:
        input_source = OnlineIngestorSource(self.start, self.end)
        consumer = ResultConsumer(self.analysis_id)
        Pipeline(input_source, self.anal_list, consumer).run()
        consumer.close()
