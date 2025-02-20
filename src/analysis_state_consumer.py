from abc import ABC, abstractmethod

from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis


class AnalysisConsumer(ABC):

    @abstractmethod
    def save(self) -> None:
        pass

    @abstractmethod
    def consume(self, analysis: Analysis[AnalysisState]) -> None:
        pass


class NullConsumer(AnalysisConsumer):
    def save(self) -> None:
        pass

    def consume(self, analysis: Analysis[AnalysisState]) -> None:
        pass
