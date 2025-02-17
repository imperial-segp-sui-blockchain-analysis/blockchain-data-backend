from dataclasses import dataclass
from typing import Generator, List, Tuple

from src.analysis.analysis import AggegrateResult, Result
from src.result_producer import ResultProducer


@dataclass(frozen=True)
class AggregateData:
    data: List[Tuple[int, int]]


class AggregateDataBuilder:

    # File format "k : v"
    def build_from_file(self, path: str) -> Generator[Tuple[int, int], None, None]:
        with open(path, "r") as data:
            for line in data:
                # Remove whitespac
                x, y = tuple(map(lambda x: int(x.strip()), line.split(":")))
                yield (x, y)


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


class metric1(Aggregate):
    path = "../2.txt"

    NAME = "metric1"

    def __init__(self) -> None:
        self.data = AggregateDataBuilder().build_from_file(metric1.path)

    def gen_res(self) -> Result:
        return AggegrateResult(
            "metric1",
            "Throughput over time",
            "Transactions per second compared with time",
            self.data,
        )


class metric2(Aggregate):
    path = "../3.txt"

    NAME = "metric2"

    def __init__(self) -> None:
        self.data = AggregateDataBuilder().build_from_file(metric2.path)

    def gen_res(self) -> Result:
        return AggegrateResult(
            "metric2",
            "Throughput over time",
            "Transactions per second compared with time",
            self.data,
        )
