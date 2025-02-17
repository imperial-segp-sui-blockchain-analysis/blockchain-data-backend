from typing import Generator, List, Type

from src.analysis.analysis import (
    Analysis,
)
from src.transaction_history import Tx
from src.utils import get_offline_input_stream, get_online_input_stream

from endpoint.collector import AnalysisCollector

from abc import ABC, abstractmethod


class Endpoint(ABC):
    """Fetches the information from the data source

    Args:
        ABC: An abstract base class
    """

    def __init__(self, anal_list: List[Type[Analysis]]) -> None:
        self.anal_list = anal_list

    @abstractmethod
    def run(self) -> None:
        """Fetches the data from the data source

        Returns:
            Dict[str, List[PairData]]: A dictionary of the data fetched
        """
        pass


class OfflineEndpoint(Endpoint):
    def __init__(self, anal_list: List[Type[Analysis]]):
        super().__init__(anal_list)

    def run(self) -> None:
        # Ingest data using offline .json file
        input_stream: Generator[Tx, None, None] = get_offline_input_stream()

        resolver = AnalysisCollector(input_stream, self.anal_list, "")
        resolver.run()


class OnlineEndpoint(Endpoint):
    def __init__(
        self, anal_list: List[Type[Analysis]], start: int, end: int, analysis_id: str
    ):
        super().__init__(anal_list)
        self.start = start
        self.end = end
        self.analysis_id = analysis_id

    def run(self) -> None:
        input_stream: Generator[Tx, None, None] = get_online_input_stream(
            self.start, self.end
        )

        AnalysisCollector(input_stream, self.anal_list, self.analysis_id).run()
