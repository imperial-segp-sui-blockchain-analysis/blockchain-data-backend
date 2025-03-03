from dataclasses import dataclass
from typing import Generator, List, Tuple, Any, DefaultDict
from pymongo import MongoClient
from pymongo.synchronous.collection import Collection
from pymongo.synchronous.cursor import Cursor
from collections import defaultdict

from src.pipeline.ingestor_pipeline.ingest_online import OnlineIngestorSource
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
    ) -> Generator[Tuple[int, float], None, None]:
        """
        Fetches data from MongoDB collection between start and end timestamps
        Returns a generator of (timestamp, value) tuples.
        """
        collection: Collection[Any] = db[collection_name]
        cursor: Cursor[Any] = collection.find(
            {"x": {"$gte": start, "$lte": end}}, {"_id": 0, "x": 1, "y": 1}
        ).sort("x", 1)

        for doc in cursor:
            yield (int(doc["x"]), float(doc["y"]))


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
    NAME = "objectsPerTransaction"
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


def populate_tps() -> None:
    hour = 60 * 60 * 1000
    start = 1739793600000
    end = start + 60 * 60 * 1000
    # final_time = 1740700800000
    final_time = end + 2 * hour

    collection = db["transactionsPerSecond"]
    data_points = []

    while end <= final_time:
        input_stream = OnlineIngestorSource(start, end).get_input_stream()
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

        start += hour
        end += hour


def populate_objects_per_transaction() -> None:
    start = 1739793600000
    end = start + 60 * 60 * 1000

    input_stream = OnlineIngestorSource(start, end).get_input_stream()
    collection = db["objectsPerTransaction"]
    data_points = []

    curr = start
    object_count = 0
    tx_count = 0

    for tx in input_stream:
        if tx.unix_time >= curr + 1000:
            data_points.append({"x": curr, "y": object_count / tx_count})
            object_count = 0
            tx_count = 0
            curr += 1000

        if tx.unix_time < curr + 1000:
            tx_count += 1
            object_count += len(tx.objects)

    if data_points:
        collection.insert_many(data_points)
        print(
            f"[SUCCESS] Inserted {len(data_points)} records into 'objectsPerTransaction' collection."
        )
    else:
        print("[INFO] No valid data to insert.")


def populate_transactions_per_user() -> None:
    start = 1739793600000
    end = start + 60 * 60 * 1000

    input_stream = OnlineIngestorSource(start, end).get_input_stream()
    collection = db["transactionsPerUser"]
    data_points = []

    users: DefaultDict[str, int] = defaultdict(int)
    curr = start

    for tx in input_stream:
        if tx.unix_time >= curr + 1000:
            data_points.append({"x": curr, "y": sum(users.values()) / len(users)})
            users = defaultdict(int)
            curr += 1000

        if tx.unix_time < curr + 1000:
            users[tx.user.address] += 1

    if data_points:
        collection.insert_many(data_points)
        print(
            f"[SUCCESS] Inserted {len(data_points)} records into 'transactionsPerUser' collection."
        )
    else:
        print("[INFO] No valid data to insert.")


# if __name__ == "__main__":
#     populate_tps()
#     populate_objects_per_transaction()
#     populate_transactions_per_user()
