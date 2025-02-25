from abc import ABC, abstractmethod
from src.result import Result


class ResultProducer(ABC):

    @abstractmethod
    def gen_res(self) -> Result:
        pass
