from typing import Any, Dict, List, Set

from pymongo import MongoClient

import os

from src.analysis.db_entity import DBEntity
from src.analysis.result import EmptyResult, MultipleResult, Result

TMP_DIR = "../tmp/reports"
MONGO_USERNAME = "toor"
MONGO_PASSWORD = "ssapword"
MONGO_HOST = os.getenv("MONGO_ENDPOINT", "mongodb")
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

    if isinstance(data, MultipleResult):
        for result in data.results:
            print(result.producer)
            persist_result(report_id, result)
        return

    result_data.insert_one(
        {
            "report_id": report_id,
            "producer": data.producer,
            "result": data.to_dict(),
        }
    )


def persist_completion(report_id: str) -> None:
    metadata.update_one({"report_id": report_id}, {"$set": {"status": "COMPLETE"}})


def fetch_result(report_id: str, producer_tag: str) -> DBEntity:
    # Check that we have completed execution
    print(producer_tag)
    if fetch_metadata(report_id).status != "COMPLETE":
        print("[ERROR] Report not completed")
        return EmptyResult()

    record = result_data.find_one({"report_id": report_id, "producer": producer_tag})

    if record:
        return DBEntity.to_entity(record["result"])
    else:
        print("[ERROR] Result not found")
        return EmptyResult()
