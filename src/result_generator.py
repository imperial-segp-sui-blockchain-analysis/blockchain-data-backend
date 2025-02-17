from typing import Generator

from src.analysis.analysis import Result
from src.result_consumer import ResultConsumer


class ResultGenerator:

    def __init__(self, consumer: ResultConsumer, capacity: int):
        self.consumer = consumer
        self.capacity = capacity

    def generator(self) -> Generator[None, Result, None]:
        gen = self.__generator()
        next(gen)

        return gen

    def __generator(self) -> Generator[None, Result, None]:
        for _ in range(self.capacity):
            res = yield
            self.consumer.consume(res)
        self.consumer.save()
        yield


def dummmy_res_generator() -> Generator[None, Result, None]:
    if False:
        yield
