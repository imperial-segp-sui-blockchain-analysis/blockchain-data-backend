from abc import ABC, abstractmethod
from typing import Any


class ResultProducer(ABC):

    @abstractmethod
    def gen_res(self) -> Any:
        pass
