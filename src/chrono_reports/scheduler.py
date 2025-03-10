from datetime import datetime, timedelta
from enum import Enum
import os
import threading
import requests
from typing import List, Tuple

from src.endpoint.analysis_type import AnalysisType
from src.endpoint.schedule_meta_data import ScheduleMetaData
from src.database.mongo_client import mongo_client

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.mongodb import MongoDBJobStore
from apscheduler.triggers.cron import CronTrigger


class Periodicity(Enum):
    WEEKLY = "WEEKLY"
    DAILY = "DAILY"


ANALYSIS_HOST = os.getenv("ANALYSIS_HOST", "analysis")

url = f"http://{ANALYSIS_HOST}:3000/graphql/"

mongo_jobstore = MongoDBJobStore(
    client=mongo_client, database="scheduler_db", collection="jobs", threaded=True
)
scheduler = BackgroundScheduler()

scheduler.add_jobstore(mongo_jobstore)
scheduler.start()
scheduler_lock = threading.Lock()


class Scheduler:
    @staticmethod
    def get_new_times(
        old_start: datetime, old_end: datetime
    ) -> Tuple[datetime, datetime]:
        now = datetime.now()
        days_back = (now.weekday() - old_start.weekday()) % 7

        # Calculate the new start time, ensuring it falls on the correct past weekday
        start = now - timedelta(days=days_back)
        start = start.replace(
            hour=old_start.hour,
            minute=old_start.minute,
            second=old_start.second,
            microsecond=0,
        )

        # Duration between old start and old end
        total_seconds = (old_end - old_start).total_seconds()

        # Set the new end time accordingly
        end = start + timedelta(seconds=total_seconds)

        return start, end

    # This method makes a report by sending a request to the strawberry with relevant information
    @staticmethod
    def make_report(
        schedule_id: str,
        req_analysis: List[AnalysisType],
        old_start: datetime,
        old_end: datetime,
    ) -> None:
        """Generates a report with a calculated time window based on total duration."""

        # if deleted, remove it
        if not ScheduleMetaData.exists_in_db(schedule_id):
            with scheduler_lock:
                scheduler.remove_job(str(schedule_id))

        # if halted, remove it
        if ScheduleMetaData.fetch_from_db(schedule_id).status == "HALTED":
            with scheduler_lock:
                scheduler.remove_job(str(schedule_id))

        # Get the new time window
        start, end = Scheduler.get_new_times(old_start, old_end)

        # Format analyses correctly as a list inside the query
        analyses_str = "[" + ", ".join([req.name for req in req_analysis]) + "]"

        # Define the GraphQL mutation with formatted values
        query = f"""
        mutation {{
        requestAnalysis(
            start: "{start.isoformat()}.000Z"
            end: "{end.isoformat()}.000Z"
            analyses: {analyses_str}
            scheduleId: "{schedule_id}"
        ) {{
            analysisId
        }}
        }}
        """

        # Set up the request payload
        payload = {"query": query}

        try:
            print("[CHRONO_DEBUG]: Sending report request")
            # Send the request
            response = requests.post(url, json=payload)
            response.raise_for_status()  # Raise an error for HTTP failures

            # Parse the response
            data = response.json()

            # Extract the analysisId safely
            analysis_id = (
                data.get("data", {}).get("requestAnalysis", {}).get("analysisId")
            )

            if not analysis_id:
                print("Error: No analysisId received from the GraphQL response.")
                return  # Exit early if analysis failed

            print(
                f"[CHRONO_DEBUG]: Adding report id '{analysis_id}' to the schedule '{schedule_id}'"
            )
            ScheduleMetaData.add_report(schedule_id, analysis_id)

        except requests.RequestException as e:
            print(f"Error: Failed to send request to {url} - {e}")

        except Exception as e:
            print(f"Unexpected error: {e}")

    # This method schedules a report every repeated day depending on the schedule given
    @staticmethod
    def run_schedule(req_schedule: "Scheduler") -> None:
        repeating_time: str = req_schedule.end_time.strftime("%H:%M")

        if req_schedule.periodicity == Periodicity.WEEKLY:
            # get day of the week in lowercase as it is the property of schedule
            end_day = req_schedule.end_time.strftime("%A").lower()
            print(f"THE DAY IS {end_day}")
            # the end day that we should run the job at is at the end of our time range
            trigger = CronTrigger(
                day_of_week=end_day[:3],
                hour=int(repeating_time[:2]),
                minute=int(repeating_time[3:]) + 1,
            )
        elif req_schedule.periodicity == Periodicity.DAILY:
            trigger = CronTrigger(
                hour=int(repeating_time[:2]), minute=int(repeating_time[3:]) + 1
            )
        else:
            raise ValueError(
                f"Schedule periodicity {req_schedule.periodicity} provided is invalid."
            )

        print(
            f"[CHRONO_DEBUG]: We are scheduling a report in time range: {req_schedule.start_time} - {req_schedule.end_time} and periodicity: {req_schedule.periodicity}"
        )

        print(
            f"[CHRONO_DEBUG]: We are scheduling between {req_schedule.start_time.strftime('%A')} and {req_schedule.end_time.strftime('%A')}"
        )

        with scheduler_lock:
            scheduler.add_job(
                Scheduler.make_report,
                trigger=trigger,
                args=[
                    req_schedule.schedule_id,
                    req_schedule.req_analysis,
                    req_schedule.start_time,
                    req_schedule.end_time,
                ],
                id=str(req_schedule.schedule_id),
                replace_existing=True,
            )

    def __init__(
        self,
        schedule_id: str,
        start_time: datetime,
        end_time: datetime,
        req_analysis: List[AnalysisType],
        periodicity: Periodicity,
    ) -> None:
        self.schedule_id = schedule_id
        self.start_time = start_time
        self.end_time = end_time
        self.req_analysis = req_analysis
        self.periodicity = periodicity


# if __name__ == "__main__":

#     start = datetime(2025, 2, 21, 14, 0)
#     end = datetime(2025, 2, 21, 14, 4)

#     Scheduler.get_new_times(start, end)
