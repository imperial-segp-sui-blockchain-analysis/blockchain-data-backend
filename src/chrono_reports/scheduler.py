from datetime import datetime, timedelta
from enum import Enum
import os
import requests
import schedule
from typing import Dict, List, Tuple

from src.endpoint.analysis_type import AnalysisType
from src.endpoint.schedule_meta_data import ScheduleMetaData
from src.database.mongo_client import mongo_client


class Periodicity(Enum):
    WEEKLY = "WEEKLY"
    DAILY = "DAILY"


results_db = mongo_client["results"]


ANALYSIS_HOST = os.getenv("ANALYSIS_HOST", "analysis")

url = f"http://{ANALYSIS_HOST}:3000/graphql"
scheduled_jobs: Dict[str, schedule.Job] = {}


class Scheduler:
    @staticmethod
    def get_new_times(
        old_start: datetime, old_end: datetime
    ) -> Tuple[datetime, datetime]:
        now = datetime.now()
        days_back = (now.weekday() - old_end.weekday()) % 7
        if days_back == 0 and now < now.replace(
            hour=old_end.hour, minute=old_end.minute
        ):
            # If today is the same weekday but the current time is before old_end's time, go back one week
            days_back = 7

        # Calculate new end time with the correct past weekday
        end = now - timedelta(days=days_back)
        end = end.replace(
            hour=old_end.hour,
            minute=old_end.minute,
            second=old_end.second,
            microsecond=0,
        )

        # Calculate how many days back start_hours is relative to end_hours
        total_seconds = (old_end - old_start).total_seconds()

        # Subtract from end time
        start = end - timedelta(seconds=total_seconds)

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

        if not ScheduleMetaData.exists_in_db(schedule_id):
            if schedule_id in scheduled_jobs:
                schedule.cancel_job(scheduled_jobs.pop(schedule_id))

        if ScheduleMetaData.fetch_from_db(schedule_id).status == "HALTED":
            if schedule_id in scheduled_jobs:
                schedule.cancel_job(scheduled_jobs.pop(schedule_id))

        # Get the new time window
        start, end = Scheduler.get_new_times(old_start, old_end)

        # Format analyses correctly as a list inside the query
        analyses_str = "[" + ", ".join([req.name for req in req_analysis]) + "]"

        # Define the GraphQL mutation with formatted values
        query = f"""
        mutation {{
        requestAnalysis(
            start: "{start.isoformat()}Z"
            end: "{end.isoformat()}Z"
            analyses: {analyses_str}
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
            # the end day that we should run the job at is at the end of our time range
            job: schedule.Job = getattr(schedule.every(), end_day)
        elif req_schedule.periodicity == Periodicity.DAILY:
            job = schedule.every().day
        else:
            raise ValueError(
                f"Schedule periodicity {req_schedule.periodicity} provided is invalid."
            )

        print(
            f"[CHRONO_DEBUG]: We are scheduling a report in time range: {req_schedule.start_time} - {req_schedule.end_time} and periodicity: {req_schedule.periodicity}"
        )

        job = job.at(repeating_time).do(
            Scheduler.make_report,
            req_schedule.schedule_id,
            req_schedule.req_analysis,
            req_schedule.start_time,
            req_schedule.end_time,
        )

        scheduled_jobs[req_schedule.schedule_id] = job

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
