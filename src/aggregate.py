from dataclasses import dataclass
from typing import Generator, List, Tuple, Any
from pymongo import MongoClient
from pymongo.synchronous.collection import Collection
from pymongo.synchronous.cursor import Cursor

from src.analysis.analysis import AggegrateResult, Result
from src.result_producer import ResultProducer
from src.utils import get_online_input_stream

TMP_DIR = "../tmp/reports"
MONGO_ENDPOINT = "mongodb:27017"

MONGO_USERNAME = "toor"
MONGO_PASSWORD = "ssapword"
MONGO_HOST = "mongodb"
MONGO_PORT = 27017
MONGO_DB = "results"

MONGO_URI = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/?authSource=admin"

client: MongoClient[Any] = MongoClient(MONGO_URI)
db = client[MONGO_DB]

transactions_collection = db["transactionsPerSecond"]
metric1_collection = db["metric1"]
metric2_collection = db["metric2"]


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
    ) -> Generator[Tuple[int, int], None, None]:
        """
        Fetches data from MongoDB collection between start and end timestamps
        Returns a generator of (timestamp, value) tuples.
        """
        collection: Collection[Any] = db[collection_name]
        cursor: Cursor[Any] = collection.find(
            {"x": {"$gte": start, "$lte": end}}, {"_id": 0, "x": 1, "y": 1}
        ).sort("x", 1)

        for doc in cursor:
            yield (int(doc["x"]), int(doc["y"]))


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


class TPS(Aggregate):
    NAME = "transactionsPerSecond"
    TITLE = "Throughput over time"
    DESCRIPTION = "Transactions per second compared with time"

    def __init__(self, start: int, end: int) -> None:
        super().__init__(start, end)


class metric1(Aggregate):
    NAME = "metric1"
    TITLE = "metric 1 title"
    DESCRIPTION = "metric 1 description"

    def __init__(self, start: int, end: int) -> None:
        super().__init__(start, end)


class metric2(Aggregate):
    NAME = "metric2"
    TITLE = "metric 2 title"
    DESCRIPTION = "metric 2 description"

    def __init__(self, start: int, end: int) -> None:
        super().__init__(start, end)


def populate_tps() -> None:
    start = 1739793600000
    end = start + 60 * 60 * 1000

    input_stream = get_online_input_stream(start, end)
    collection = db["transactionsPerSecond"]
    data_points = []

    curr = start
    count = 0

    for tx in input_stream:
        if tx.unix_time >= curr + 1000:
            data_points.append({"x": curr, "y": count})
            count = 0
            curr += 1000

        if tx.unix_time < curr + 1000:
            count += 1

    if data_points:
        collection.insert_many(data_points)
        print(
            f"[SUCCESS] Inserted {len(data_points)} records into 'transactionsPerSecond' collection."
        )
    else:
        print("[INFO] No valid data to insert.")


if __name__ == "__main__":
    populate_tps()
