from dataclasses import dataclass
import datetime
import math
from typing import AsyncGenerator, Generator, List, Optional, Tuple, Any, Type, Union
from pymongo import MongoClient
from pymongo.synchronous.collection import Collection

from src.async_preprocess.chunker import CHUNK_RANGE
from src.endpoint.primitives import FloatPoint, Statistic
from src.result import AggegrateResult, Result
from src.result_producer import ResultProducer
import os

TMP_DIR = "../tmp/db_dumps/"
MONGO_ENDPOINT = "mongodb:27017"

MONGO_USERNAME = "toor"
MONGO_PASSWORD = "ssapword"
MONGO_HOST = os.getenv("MONGO_ENDPOINT", "mongodb")
MONGO_PORT = 27017
MONGO_DB = "results"

MONGO_URI = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/?authSource=admin"

SAMPLE_RATE = 10  # How many seconds in between each sample

client: MongoClient[Any] = MongoClient(MONGO_URI)
db = client[MONGO_DB]

transactions_collection = db["transactionsPerSecond"]
metric1_collection = db["metric1"]
metric2_collection = db["metric2"]
10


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

    @staticmethod
    def build_from_db(
        collection_name: str, start: int, end: int
    ) -> Generator[Tuple[int, float], None, None]:
        """
        Fetches data from MongoDB collection between start and end timestamps
        Returns a generator of (timestamp, value) tuples.
        """
        collection: Collection[Any] = db[collection_name]

        time_step = CHUNK_RANGE

        for time in range(start, end + 1, time_step):

            result = collection.aggregate(
                [
                    {"$match": {"x": {"$gte": time, "$lte": time + time_step}}},
                    {"$group": {"_id": "$x", "first_y": {"$first": "$y"}}},
                    {"$group": {"_id": None, "average_y": {"$avg": "$first_y"}}},
                ]
            )

            # Extract the result
            avg_y: Optional[float] = next(result, {}).get("average_y", None)  # type: ignore

            if avg_y is None:
                yield (time + time_step // 2, 0.0)
                continue

            yield time + time_step // 2, float(avg_y)


class Aggregate(ResultProducer):
    """Parent class to fetch data from MongoDB and generate aggregate results."""

    NAME: str
    TITLE: str
    DESCRIPTION: str

    def __init__(self, start: int, end: int) -> None:
        if (
            not hasattr(self, "NAME")
            or not hasattr(self, "TITLE")
            or not hasattr(self, "DESCRIPTION")
        ):
            raise ValueError(
                "Child class must define NAME, TITLE and DESCRIPTION attributes"
            )

        self.data = AggregateDataBuilder.build_from_db(self.NAME, start, end)

    def gen_res(self) -> Result:
        """Generate the result using the stored data."""
        return AggegrateResult(
            self.NAME,
            self.TITLE,
            self.DESCRIPTION,
            self.data,
        )


class TxPerSecond(Aggregate):
    NAME = "transactionsPerSecond"
    TITLE = "Throughput over time"
    DESCRIPTION = "Transactions per second compared with time"

    def __init__(self, start: int, end: int) -> None:
        super().__init__(start, end)


class ObjectsPerTx(Aggregate):
    NAME = "objectsPerSecond"
    TITLE = "Objects per transaction"
    DESCRIPTION = "Average number of objects used per transaction per second"

    def __init__(self, start: int, end: int) -> None:
        super().__init__(start, end)


class TxPerUser(Aggregate):
    NAME = "transactionsPerUser"
    TITLE = "Transactions per user"
    DESCRIPTION = "Average number of transactions per user per second"

    def __init__(self, start: int, end: int) -> None:
        super().__init__(start, end)


class StreamingStats:

    def __init__(self) -> None:
        self.n: float = 0
        self.mean: float = 0
        self.M2: float = 0
        self.min: float = math.inf
        self.max: float = 0

    def update_stats(self, x: float) -> None:

        # Update variance info
        self.n += 1
        delta = x - self.mean
        self.mean += delta / self.n
        self.M2 += delta * (x - self.mean)

        # Update min and max
        self.min = min(x, self.min)
        self.max = max(x, self.max)

    def get_variance(self) -> float:
        return self.M2 / (self.n - 1) if self.n > 1 else 0

    def get_supported_stats(self) -> list[Tuple[str, float]]:
        return [
            ("min", self.min),
            ("max", self.max),
            ("mean", self.mean),
            ("variance", self.get_variance()),
        ]


class StreamingContext:

    MAX_POINTS = 250
    CHUNK_SIZE = 5

    def __init__(self, start: int, end: int):
        self.bucket_size: int = math.ceil((end - start) / self.MAX_POINTS)
        self.bucket_count: int = 0
        self.bucket_total_x: int = 0
        self.bucket_total_y: float = 0
        self.current_time: int = start

    def increment(self, x: int, y: float) -> None:
        self.bucket_count += 1
        self.bucket_total_x += x
        self.bucket_total_y += y

    def calculate_chunk(self) -> Tuple[float, float]:
        return (
            self.bucket_total_x / self.bucket_count,
            self.bucket_total_y / self.bucket_count,
        )

    def reset_chunk(self) -> None:
        self.bucket_count = 0
        self.bucket_total_x = 0
        self.bucket_total_y = 0


async def stream_metric_data(
    metric_class: Type[Aggregate], start: str, end: str
) -> AsyncGenerator[List[Union[FloatPoint, Statistic]], None]:
    start_timestamp = int(datetime.datetime.fromisoformat(start).timestamp() * 1000)
    end_timestamp = int(datetime.datetime.fromisoformat(end).timestamp() * 1000)
    data = metric_class(start_timestamp, end_timestamp).gen_res()
    context = StreamingContext(start_timestamp, end_timestamp)
    stats = StreamingStats()

    if isinstance(data, AggegrateResult):
        for x, y in data.points:
            stats.update_stats(y)
            context.increment(x, y)

            if x - context.current_time >= context.bucket_size:
                # Get point values
                x_, y_ = context.calculate_chunk()
                yield [FloatPoint(x=x_, y=y_)]
                yield [
                    Statistic(label=None, insights=None, name=k, value=v)
                    for k, v in stats.get_supported_stats()
                ]

                context.reset_chunk()
                context.current_time += context.bucket_size

    if context.bucket_count != 0:
        x_, y_ = context.calculate_chunk()
        yield [FloatPoint(x=x_, y=y_)]
        yield [
            Statistic(label=None, insights=None, name=k, value=v)
            for k, v in stats.get_supported_stats()
        ]

    yield []
