from typing import List

from src.database.db_entity import DBEntity
from src.result import ErrorResult, Result
from src.database.mongo_client import mongo_client

results_db = mongo_client["results"]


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

    @staticmethod
    def get_all_reports() -> List[str]:
        results = results_db["metadata"].find(
            {}, {"report_id": 1, "_id": 0}
        )  # Only fetch 'report_id'
        return [entry["report_id"] for entry in results if "report_id" in entry]

    def persist(self) -> None:
        results_db["metadata"].insert_one(self.to_dict())

    @staticmethod
    def fetch_from_db(report_id: str) -> "ReportMetaData":
        record = results_db["metadata"].find_one(
            {"serialized_obj.report_id": report_id}
        )

        if record:
            return ReportMetaData.to_entity(record)
        else:
            print("[ERROR] Report not found")
            return ReportMetaData.not_found_result_metadata()

    @staticmethod
    def delete_from_db(report_id: str) -> None:
        results_db["metadata"].delete_one({"serialized_obj.report_id": report_id})

        results_db["result_data"].delete_many({"report_id": report_id})


# TODO: refactor away
def fetch_result(report_id: str, producer_tag: str) -> Result:
    # Check that we have completed execution
    if ReportMetaData.fetch_from_db(report_id).status != "COMPLETE":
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
