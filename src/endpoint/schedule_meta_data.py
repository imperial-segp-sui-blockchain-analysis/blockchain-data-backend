from datetime import datetime
import os
from typing import List

import requests
from src.endpoint.analysis_type import AnalysisType
from src.database.db_entity import DBEntity
from src.database.mongo_client import mongo_client

scheduled_db = mongo_client["results"]["scheduled_reports"]
schedule_endpoint = os.getenv("SCHEDULE_ENDPOINT", "chrono_reports")
schedule_api_url = f"http://{schedule_endpoint}:5000/schedule"


class ScheduleMetaData(DBEntity):

    def __init__(
        self,
        schedule_id: str,
        periodicity: str,
        status: str,
        start: str,
        end: str,
        selected_analyses: List[str],
        name: str = "",
    ):
        self.schedule_id = schedule_id
        self.start = start
        self.status = status
        self.end = end
        self.periodicity = periodicity
        self.selected_analyses = selected_analyses
        self.report_ids: List[str] = []

        tot_reports = scheduled_db.count_documents({})
        self.name = name or f"Schedule #{tot_reports}"

        self.created_at = int(datetime.now().timestamp())

    def persist(self) -> None:
        scheduled_db.insert_one(self.to_dict())

    def update_db(self) -> None:
        scheduled_db.update_one(
            {"serialized_obj.schedule_id": self.schedule_id},
            {"$set": self.to_dict()},
        )

    def send_schedule(self) -> None:
        payload = {
            "schedule_id": self.schedule_id,
            "start_time": self.start,
            "end_time": self.end,
            "analysis": [AnalysisType(a).name for a in self.selected_analyses],
            "periodicity": self.periodicity.upper(),
        }

        try:
            # send the schedule request to worker
            response = requests.post(schedule_api_url, json=payload)
            response.raise_for_status()

            print(response.json()["message"])

        except requests.RequestException as e:
            ScheduleMetaData.delete_from_db(self.schedule_id)
            raise Exception(f"Schedule Reports API call failed: {str(e)}")

    @staticmethod
    def empty_result_metadata() -> "ScheduleMetaData":
        return ScheduleMetaData("", "", "", "", "", [])

    @staticmethod
    def not_found_result_metadata() -> "ScheduleMetaData":
        not_found = ScheduleMetaData.empty_result_metadata()
        not_found.status = "NOT_FOUND"

        return not_found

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
    def delete_from_db(schedule_id: str) -> bool:
        metadata = ScheduleMetaData.fetch_from_db(schedule_id)
        if metadata.status == "NOT_FOUND":
            return False

        scheduled_db.delete_one({"serialized_obj.schedule_id": metadata.schedule_id})
        list(
            map(
                lambda id: ScheduleMetaData.delete_report(schedule_id, id),
                metadata.report_ids,
            )
        )

        return True

    @staticmethod
    def delete_report(schedule_id: str, report_id: str) -> None:
        metadata = ScheduleMetaData.fetch_from_db(schedule_id)
        if metadata.status != "NOT_FOUND" and report_id in metadata.report_ids:
            metadata.report_ids.remove(report_id)
            metadata.update_db()

        mongo_client["results"]["metadata"].delete_one(
            {"serialized_obj.report_id": report_id}
        )
        mongo_client["results"]["result_data"].delete_many({"report_id": report_id})

    @staticmethod
    def add_report(schedule_id: str, report_id: str) -> bool:
        metadata = ScheduleMetaData.fetch_from_db(schedule_id)
        if metadata.status == "NOT_FOUND":
            return False

        metadata.report_ids.append(report_id)
        metadata.update_db()
        return True

    @staticmethod
    def halt_schedule(schedule_id: str) -> bool:
        metadata = ScheduleMetaData.fetch_from_db(schedule_id)
        if metadata.status == "NOT_FOUND":
            return False

        metadata.status = "HALTED"
        metadata.update_db()
        return True

    @staticmethod
    def continue_schedule(schedule_id: str) -> bool:
        metadata = ScheduleMetaData.fetch_from_db(schedule_id)
        if metadata.status == "NOT_FOUND":
            return False

        if metadata.status != "HALTED":
            return False

        metadata.status = "ACTIVE"

        metadata.update_db()
        metadata.send_schedule()
        return True

    @staticmethod
    def rename(schedule_id: str, name: str) -> bool:
        metadata = ScheduleMetaData.fetch_from_db(schedule_id)
        if metadata.status == "NOT_FOUND":
            return False

        metadata.name = name
        metadata.update_db()

        return True
