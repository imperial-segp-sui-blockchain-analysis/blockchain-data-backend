from abc import ABC, abstractmethod

from typing import List
from src.transaction_history import TxHistory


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
    def __call__(self, history: TxHistory) -> Result:
        return self.analyse(history)

    @abstractmethod
    def analyse(self, history: TxHistory) -> Result:
        pass
