import argparse
import os
from typing import Any, Dict
from pymongo import MongoClient
from src.pipeline.ingestor_pipeline.ingest_online import OnlineIngestorSource
from src.transaction_history import Tx
from collections import defaultdict

MONGO_USERNAME = "toor"
MONGO_PASSWORD = "ssapword"
MONGO_HOST = os.getenv("MONGO_ENDPOINT", "mongodb")
MONGO_PORT = 27017
MONGO_DB = "results"

MONGO_URI = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/?authSource=admin"

client: MongoClient[Any] = MongoClient(MONGO_URI)
db = client[MONGO_DB]


class TransactionsPerSecond:
    """Transactions Per Second Processor"""

    def __init__(self, start: int):
        self.collection = db["transactionsPerSecond"]
        self.data_points: list[Dict[str, Any]] = []
        self.curr: int = start
        self.count: int = 0

    def process_tx(self, tx: Tx) -> None:
        if tx.unix_time >= self.curr + 1000:
            self.data_points.append({"x": self.curr, "y": self.count})
            self.count = 0
            self.curr += 1000

        if tx.unix_time < self.curr + 1000:
            self.count += 1

    def push_data(self) -> None:
        if self.data_points:
            self.collection.insert_many(self.data_points)
            print(
                f"[SUCCESS] Inserted {len(self.data_points)} records into 'transactionsPerSecond' collection."
            )
        else:
            print("[INFO] No valid data to insert.")


class ObjectsPerSecond:
    """Objects Per Transaction Processor"""

    def __init__(self, start: int) -> None:
        self.collection = db["objectsPerSecond"]
        self.data_points: list[Dict[str, Any]] = []
        self.curr: int = start
        self.count: int = 0

    def process_tx(self, tx: Tx) -> None:
        if tx.unix_time >= self.curr + 1000:
            self.data_points.append({"x": self.curr, "y": self.count})
            self.count = 0
            self.curr += 1000

        if tx.unix_time < self.curr + 1000:
            self.count += len(tx.objects)

    def push_data(self) -> None:
        if self.data_points:
            self.collection.insert_many(self.data_points)
            print(
                f"[SUCCESS] Inserted {len(self.data_points)} records into 'objectsPerSecond' collection."
            )
        else:
            print("[INFO] No valid data to insert.")


class TransactionsPerUserPerSecond:
    """Transactions Per User Processor"""

    def __init__(self, start: int) -> None:
        self.collection = db["transactionsPerUser"]
        self.data_points: list[Dict[str, Any]] = []
        self.users: defaultdict[str, int] = defaultdict(int)
        self.curr: int = start

    def process_tx(self, tx: Tx) -> None:
        if tx.unix_time >= self.curr + 1000:
            if len(self.users) > 0:
                self.data_points.append(
                    {"x": self.curr, "y": sum(self.users.values()) / len(self.users)}
                )
            self.users = defaultdict(int)
            self.curr += 1000

        if tx.unix_time < self.curr + 1000:
            self.users[tx.user.address] += 1

    def push_data(self) -> None:
        if self.data_points:
            self.collection.insert_many(self.data_points)
            print(
                f"[SUCCESS] Inserted {len(self.data_points)} records into 'transactionsPerUser' collection."
            )
        else:
            print("[INFO] No valid data to insert.")


def populate_aggregates(start_time: int, final_time: int) -> None:
    """Populates all metrics sequentially"""
    hour = 60 * 60 * 1000
    start = start_time
    end = min(start + hour, final_time)

    while end <= final_time:
        input_stream = OnlineIngestorSource(start, end).get_input_stream()

        # Initialize processors
        tps_processor = TransactionsPerSecond(start)
        obj_per_tx_processor = ObjectsPerSecond(start)
        tx_per_user_processor = TransactionsPerUserPerSecond(start)

        for tx in input_stream:
            tps_processor.process_tx(tx)
            obj_per_tx_processor.process_tx(tx)
            tx_per_user_processor.process_tx(tx)

        # Push data to MongoDB
        tps_processor.push_data()
        obj_per_tx_processor.push_data()
        tx_per_user_processor.push_data()

        start += hour
        end = end + hour


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Populate transactions per second data into MongoDB."
    )
    parser.add_argument(
        "--start", type=int, required=True, help="Start timestamp in milliseconds"
    )
    parser.add_argument(
        "--final_time",
        type=int,
        required=True,
        help="Final timestamp to stop processing",
    )

    args = parser.parse_args()
    print("HERE")
    populate_aggregates(args.start, args.final_time)
