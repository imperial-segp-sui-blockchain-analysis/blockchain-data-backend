import argparse
import os
from typing import Any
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


class TPSProcessor:
    """Transactions Per Second Processor"""

    def __init__(self, start: int):
        self.collection = db["transactionsPerSecond"]
        self.data_points = []
        self.curr = start
        self.count = 0

    def process_tx(self, tx: Tx):
        if tx.unix_time >= self.curr + 1000:
            self.data_points.append({"x": self.curr, "y": self.count})
            self.count = 0
            self.curr += 1000

        if tx.unix_time < self.curr + 1000:
            self.count += 1

    def push_data(self):
        if self.data_points:
            self.collection.insert_many(self.data_points)
            print(
                f"[SUCCESS] Inserted {len(self.data_points)} records into 'transactionsPerSecond' collection."
            )
        else:
            print("[INFO] No valid data to insert.")


class ObjectsPerTxProcessor:
    """Objects Per Transaction Processor"""

    def __init__(self, start: int):
        self.collection = db["objectsPerTransaction"]
        self.data_points = []
        self.curr = start
        self.object_count = 0
        self.tx_count = 0

    def process_tx(self, tx: Tx):
        if tx.unix_time >= self.curr + 1000:
            if self.tx_count > 0:
                self.data_points.append(
                    {"x": self.curr, "y": self.object_count / self.tx_count}
                )
            self.object_count = 0
            self.tx_count = 0
            self.curr += 1000

        if tx.unix_time < self.curr + 1000:
            self.tx_count += 1
            self.object_count += len(tx.objects)

    def push_data(self):
        if self.data_points:
            self.collection.insert_many(self.data_points)
            print(
                f"[SUCCESS] Inserted {len(self.data_points)} records into 'objectsPerTransaction' collection."
            )
        else:
            print("[INFO] No valid data to insert.")


class TxPerUserProcessor:
    """Transactions Per User Processor"""

    def __init__(self, start: int):
        self.collection = db["transactionsPerUser"]
        self.data_points = []
        self.users = defaultdict(int)
        self.curr = start

    def process_tx(self, tx: Tx):
        if tx.unix_time >= self.curr + 1000:
            if len(self.users) > 0:
                self.data_points.append(
                    {"x": self.curr, "y": sum(self.users.values()) / len(self.users)}
                )
            self.users = defaultdict(int)
            self.curr += 1000

        if tx.unix_time < self.curr + 1000:
            self.users[tx.user.address] += 1

    def push_data(self):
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
    end = start + hour

    while end <= final_time:
        input_stream = OnlineIngestorSource(start, end).get_input_stream()

        # Initialize processors
        tps_processor = TPSProcessor(start)
        obj_per_tx_processor = ObjectsPerTxProcessor(start)
        tx_per_user_processor = TxPerUserProcessor(start)

        for tx in input_stream:
            tps_processor.process_tx(tx)
            obj_per_tx_processor.process_tx(tx)
            tx_per_user_processor.process_tx(tx)

        # Push data to MongoDB
        tps_processor.push_data()
        obj_per_tx_processor.push_data()
        tx_per_user_processor.push_data()

        start += hour
        end += hour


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

    populate_aggregates(args.start, args.final_time)
