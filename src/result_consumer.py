from abc import ABC, abstractmethod

from src.analysis import Result


class ResultConsumer(ABC):

    @abstractmethod
    def save(self) -> None:
        pass

    @abstractmethod
    def consume(self, res: Result) -> None:
        pass
