from abc import ABC, abstractmethod

from typing import Generator, List
from src.transaction_history import Tx


class Result(ABC):
    def __init__(self, title: str, description: str) -> None:
        super().__init__()
        self.title: str = title
        self.description: str = description


class BarChart(Result):
    def __init__(
        self,
        title: str,
        x_label: str,
        y_label: str,
        x_data: List[str],
        y_data: List[float],
        description: str,
    ) -> None:
        super().__init__(title, description)
        self.x_label: str = x_label
        self.y_label: str = y_label
        self.x_data: List[str] = x_data
        self.y_data: List[float] = y_data


class Analysis(ABC):
    # FP
    def analyse(self, mine: Generator[Tx, None, None]) -> Generator[Tx, None, None]:
        for data in mine:
            self.process(data)
            yield data

    @abstractmethod
    def gen_res(self) -> Generator[Result, None, None]:
        pass

    @abstractmethod
    def process(self, tx: Tx) -> None:
        pass
