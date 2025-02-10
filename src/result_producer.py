from abc import ABC, abstractmethod

from src.analysis import Result


class ResultProducer(ABC):

    @abstractmethod
    def gen_res(self) -> Result:
        pass
