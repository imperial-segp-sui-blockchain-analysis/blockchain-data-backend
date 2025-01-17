from abc import ABC, abstractmethod

from pandas import DataFrame

from src.transaction_history import TxHistory


class Analysis(ABC):
    def __call__(self, history: TxHistory) -> DataFrame:
        return self.analyse(history)

    @abstractmethod
    def analyse(self, history: TxHistory) -> DataFrame:
        pass
