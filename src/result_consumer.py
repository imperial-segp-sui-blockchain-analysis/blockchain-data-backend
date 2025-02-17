from abc import ABC, abstractmethod

from src.analysis.analysis import Result


class ResultConsumer(ABC):

    @abstractmethod
    def save(self) -> None:
        pass

    @abstractmethod
    def consume(self, res: Result) -> None:
        pass


class NullConsumer(ResultConsumer):
    def save(self) -> None:
        pass

    def consume(self, res: Result) -> None:
        pass
