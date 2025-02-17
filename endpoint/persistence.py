import json
from typing import Any, Dict, List, Set

from src.analysis.analysis import EmptyResult, Result
from src.aggregate import AggregateDataBuilder

from pymongo import MongoClient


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

metadata = db["metadata"]
result_data = db["result_data"]


class ReportMetaData:

    EMPTYRES = {"id": "", "start": "", "end": "", "status": "", "selected_analyses": []}
    NOT_FOUND_RES = {
        "id": "",
        "start": "",
        "end": "",
        "status": "NOT_FOUND",
        "selected_analyses": [],
    }

    FIELDS: Set[str] = set(EMPTYRES.keys())

    def __init__(
        self, id: str, start: str, end: str, status: str, selected_analyses: List[str]
    ):
        self.id = id
        self.start = start
        self.end = end
        self.status = status
        self.selected_analyses = selected_analyses

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "start": self.start,
            "end": self.end,
            "status": self.status,
            "selected_analyses": sorted(self.selected_analyses),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReportMetaData":
        return cls(**{k: v for k, v in data.items() if k in ReportMetaData.FIELDS})

    @classmethod
    def empty_result_metadata(cls) -> "ReportMetaData":
        return cls.from_dict(cls.EMPTYRES)

    @classmethod
    def not_found_result_metadata(cls) -> "ReportMetaData":
        return cls.from_dict(cls.NOT_FOUND_RES)


def persist_metadata(report_id: str, data: ReportMetaData) -> None:

    metadata.insert_one({"report_id": report_id, **data.to_dict()})


def fetch_metadata(report_id: str) -> ReportMetaData:

    record = metadata.find_one({"report_id": report_id})

    if record:
        return ReportMetaData.from_dict(record)
    else:
        print("[ERROR] Report not found")
        return ReportMetaData.not_found_result_metadata()


def persist_result(report_id: str, data: Result) -> None:

    result_data.insert_one(
        {
            "report_id": report_id,
            "producer": data.producer,
            "result": json.loads(data.to_json()),
        }
    )


def persist_completion(report_id: str) -> None:
    metadata.update_one({"report_id": report_id}, {"$set": {"status": "COMPLETE"}})


def fetch_result(report_id: str, producer_tag: str) -> Result:
    # Check that we have completed execution
    if fetch_metadata(report_id).status != "COMPLETE":
        print("[ERROR] Report not completed")
        return EmptyResult()

    record = result_data.find_one({"report_id": report_id, "producer": producer_tag})

    if record:
        return Result.from_dict(record["result"])
    else:
        print("[ERROR] Result not found")
        return EmptyResult()


def populate_tps() -> None:
    """Reads data from '1.txt' using build_from_file() and inserts into MongoDB."""

    builder = AggregateDataBuilder()
    collection = db["transactionsPerSecond"]
    data_points = []

    for x, y in builder.build_from_file("1.txt"):
        data_points.append({"x": x, "y": y})

    if data_points:
        collection.insert_many(data_points)
        print(
            f"[SUCCESS] Inserted {len(data_points)} records into 'transactionsPerSecond' collection."
        )
    else:
        print("[INFO] No valid data to insert.")


if __name__ == "__main__":
    # result_data.create_index("report_id", unique=True)
    # result_data.create_index("producer", unique=True)

    # result_data.create_index([("producer", 1), ("report_id", 1)], unique=True)
    # metadata.create_index("report_id", unique=True)

    # Create a compound unique index
    # collection.create_index(
    #     [("start", 1), ("end", 1), ("status", 1), ("selected_analyses", 1)],
    #     unique=True
    # )

    populate_tps()
