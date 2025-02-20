from typing import Generator

from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis
from src.analysis_state_consumer import AnalysisConsumer


class AnalysisStateGenerator:

    def __init__(self, consumer: AnalysisConsumer, capacity: int):
        self.consumer = consumer
        self.capacity = capacity

    def generator(self) -> Generator[None, Analysis[AnalysisState], None]:
        gen = self.__generator()
        next(gen)

        return gen

    def __generator(self) -> Generator[None, Analysis[AnalysisState], None]:
        for _ in range(self.capacity):
            res = yield
            self.consumer.consume(res)
        self.consumer.save()
        yield


def dummmy_res_generator() -> Generator[None, Analysis[AnalysisState], None]:
    if False:
        yield
