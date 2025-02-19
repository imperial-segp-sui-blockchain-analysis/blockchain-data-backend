from abc import ABC, abstractmethod

from src.analysis.analysis_state import AnalysisState


class AnalysisConsumer(ABC):

    @abstractmethod
    def save(self) -> None:
        pass

    @abstractmethod
    def consume(self, state: AnalysisState) -> None:
        pass


class NullConsumer(AnalysisConsumer):
    def save(self) -> None:
        pass

    def consume(self, state: AnalysisState) -> None:
        pass
