from abc import ABC, abstractmethod
from src.analysis.result import Result


class ResultProducer(ABC):

    @abstractmethod
    def gen_res(self) -> Result:
        pass
