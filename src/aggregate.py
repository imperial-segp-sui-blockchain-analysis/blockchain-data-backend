from dataclasses import dataclass
from typing import Generator, Iterator, List, Tuple

from src.analysis import AggegrateResult, Result
from src.result_producer import ResultProducer


@dataclass(frozen=True)
class AggregateData:
    data: List[Tuple[int, int]]


class AggregateDataBuilder:

    @staticmethod
    def __create_tuple(lines: Iterator[str]) -> Generator[Tuple[int, int], None, None]:
        count = 0
        for line in lines:
            # Remove whitespac
            count += 1
            x, y = tuple(map(lambda x: int(x.strip()), line.split(":")))
            yield (x, y)

        print(count)

    # File format "k : v"
    def build_from_file(self, path: str) -> Generator[Tuple[int, int], None, None]:
        with open(path, "r") as data:
            return AggregateDataBuilder.__create_tuple(data)


class Aggregate(ResultProducer):
    pass


class TPS(Aggregate):
    path = "../1.txt"

    NAME = "transactionsPerSecond"

    def __init__(self) -> None:
        self.data = AggregateDataBuilder().build_from_file(TPS.path)

    def gen_res(self) -> Result:
        return AggegrateResult(
            "transactionsPerSecond",
            "Throughput over time",
            "Transactions per second compared with time",
            self.data,
        )
