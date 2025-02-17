import json
import os
from typing import Any, Dict, List

from src.analysis import ClustersResult, EmptyResult, Result

TMP_DIR = "../tmp/reports"


class ReportMetaData:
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
            "selected_analyses": self.selected_analyses,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReportMetaData":
        return cls(**data)


def persist_metadata(report_id: str, data: ReportMetaData) -> None:
    report_dir = os.path.join(TMP_DIR, report_id)
    os.makedirs(report_dir, exist_ok=True)

    file_path = os.path.join(report_dir, "metadata.json")

    with open(file_path, "w") as f:
        json.dump(data.to_dict(), f, indent=4)


def fetch_metadata(report_id: str) -> ReportMetaData:
    file_path = os.path.join(TMP_DIR, report_id, "metadata.json")  # Load from folder

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"No report found for ID {report_id}")

    with open(file_path, "r") as f:
        data = json.load(f)

    return ReportMetaData.from_dict(data)


def persist_result(report_id: str, data: Result) -> None:
    report_dir = os.path.join(TMP_DIR, report_id)
    os.makedirs(report_dir, exist_ok=True)

    file_path = os.path.join(report_dir, f"{data.producer}.json")

    with open(file_path, "w") as f:
        json.dump(data.to_json(), f, indent=4)


def persist_completion(report_id: str) -> None:
    file_path = os.path.join(TMP_DIR, report_id, "metadata.json")  # Load from folder

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"No report found for ID {report_id}")

    with open(file_path, "r") as f:
        data = json.load(f)

    metadata = ReportMetaData.from_dict(data)
    metadata.status = "COMPLETE"

    with open(file_path, "w") as f:
        json.dump(metadata.to_dict(), f, indent=4)


def fetch_result(report_id: str, producer_tag: str) -> Result:
    file_path = os.path.join(
        TMP_DIR, report_id, f"{producer_tag}.json"
    )  # Load from folder

    if not os.path.exists(file_path):
        return EmptyResult()

    with open(file_path, "r") as f:
        data = json.load(f)

    if json.loads(data).get("_type") == ClustersResult.__name__:
        print(data)
        return ClustersResult.from_json(data)

    return Result.from_json(data)
