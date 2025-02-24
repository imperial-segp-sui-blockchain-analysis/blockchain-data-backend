from typing import List

from src.database.db_entity import DBEntity
from src.result import ErrorResult, Result
from src.database.mongo_client import mongo_client


class ReportMetaData(DBEntity):

    def __init__(
        self,
        report_id: str,
        start: str,
        end: str,
        status: str,
        selected_analyses: List[str],
    ):
        self.report_id = report_id
        self.start = start
        self.end = end
        self.status = status
        self.selected_analyses = selected_analyses

    @staticmethod
    def empty_result_metadata() -> "ReportMetaData":
        return ReportMetaData("", "", "", "", [])

    @staticmethod
    def not_found_result_metadata() -> "ReportMetaData":
        not_found = ReportMetaData.empty_result_metadata()
        not_found.status = "NOT_FOUND"

        return not_found


results_db = mongo_client["results"]


# TODO: refactor away
def persist_metadata(data: ReportMetaData) -> None:
    results_db["metadata"].insert_one(data.to_dict())


def fetch_metadata(report_id: str) -> ReportMetaData:
    record = results_db["metadata"].find_one({"serialized_obj.report_id": report_id})

    if record:
        a = ReportMetaData.to_entity(record)
        return a
    else:
        print("[ERROR] Report not found")
        return ReportMetaData.not_found_result_metadata()


def fetch_result(report_id: str, producer_tag: str) -> Result:
    # Check that we have completed execution
    if fetch_metadata(report_id).status != "COMPLETE":
        print("[ERROR] Report not completed")
        return ErrorResult("Report not completed")

    record = results_db["result_data"].find_one(
        {"report_id": report_id, "producer": producer_tag}
    )

    if record:
        return Result.to_entity(record["result"])
    else:
        print("[ERROR] Result not found")
        return ErrorResult("Result not found")
