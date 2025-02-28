from typing import List
from src.endpoint.report_meta_data import ReportMetaData
from src.database.db_entity import DBEntity
from src.database.mongo_client import mongo_client

scheduled_db = mongo_client["results"]["scheduled_reports"]


class ScheduleMetaData(DBEntity):

    def __init__(
        self,
        schedule_id: str,
        periodicity: str,
        status: str,
        start: str,
        end: str,
        selected_analyses: List[str],
    ):
        self.schedule_id = schedule_id
        self.start = start
        self.status = status
        self.end = end
        self.periodicity = periodicity
        self.selected_analyses = selected_analyses
        self.report_ids: List[str] = []

    @staticmethod
    def empty_result_metadata() -> "ScheduleMetaData":
        return ScheduleMetaData("", "", "", "", "", [])

    @staticmethod
    def not_found_result_metadata() -> "ScheduleMetaData":
        not_found = ScheduleMetaData.empty_result_metadata()
        not_found.status = "NOT_FOUND"

        return not_found

    @staticmethod
    def halt_schedule(schedule_id: str) -> None:
        record = scheduled_db.find_one({"serialized_obj.schedule_id": schedule_id})

        if record:
            metadata = ScheduleMetaData.to_entity(record)
            metadata.status = "HALTED"
            scheduled_db.update_one(
                {"serialized_obj.schedule_id": schedule_id},
                {"$set": metadata.to_dict()},
            )
        else:
            print("[ERROR] Schedule not found")

    def persist(self) -> None:
        scheduled_db.insert_one(self.to_dict())

    @staticmethod
    def fetch_from_db(schedule_id: str) -> "ScheduleMetaData":
        record = scheduled_db.find_one({"serialized_obj.schedule_id": schedule_id})

        if record:
            return ScheduleMetaData.to_entity(record)
        else:
            print("[ERROR] Schedule not found")
            return ScheduleMetaData.not_found_result_metadata()

    @staticmethod
    def get_all_schedules() -> List[str]:
        results = list(scheduled_db.find({}))
        return [
            entry["serialized_obj"]["schedule_id"]
            for entry in results
            if "serialized_obj" in entry
        ]

    @staticmethod
    def exists_in_db(schedule_id: str) -> bool:
        result = scheduled_db.find_one({"serialized_obj.schedule_id": schedule_id})
        return result is not None

    @staticmethod
    def delete_from_db(schedule_id: str) -> None:
        record = scheduled_db.find_one({"serialized_obj.schedule_id": schedule_id})

        if record:
            reports = record["serialized_obj"]["report_ids"]
            scheduled_db.delete_one({"serialized_obj.schedule_id": schedule_id})
            list(map(ReportMetaData.delete_from_db, reports))

    @staticmethod
    def add_report(schedule_id: str, report_id: str) -> None:
        record = scheduled_db.find_one({"serialized_obj.schedule_id": schedule_id})

        if record:
            metadata = ScheduleMetaData.to_entity(record)
            metadata.report_ids.append(report_id)
            scheduled_db.update_one(
                {"serialized_obj.schedule_id": schedule_id},
                {"$set": metadata.to_dict()},
            )
        else:
            error_str = (
                f"Trying to save Schedule on '{schedule_id}', but it does not exist."
            )
            raise ValueError(error_str)
