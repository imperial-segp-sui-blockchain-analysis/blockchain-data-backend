from datetime import datetime, timedelta
from enum import Enum
import uuid
import schedule
from typing import List, Tuple

from src.database.mongo_client import mongo_client
from src.analysis.analysis_state import AnalysisState
from src.async_preprocess.compose_pipeline.analysis_state_source import (
    AnalysisStateSource,
)
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.endpoint.report_meta_data import ReportMetaData
from src.endpoint.result_consumer import ResultConsumer
from src.endpoint.schema import AnalysisType
from src.pipeline.pipeline import Pipeline


class Periodicity(Enum):
    WEEKLY = "WEEKLY"
    DAILY = "DAILY"


results_db = mongo_client["results"]


class Scheduler:

    # Persists new report to the rest of the scheduled jobs
    @staticmethod
    def add_report_to_scheduled(schedule_id: str, report_id: str) -> None:
        scheduled_reports = results_db["scheduled_reports"]

        scheduled_reports.update_one(
            {"serialized_obj.schedule_id": schedule_id},
            {"$push": {"report_ids": report_id}},
        )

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

        report_id = str(uuid.uuid4())
        req_states = list(map(AnalysisType.to_state, req_analysis))

        start, end = Scheduler.get_new_times(old_start, old_end)

        # Persist report metadata
        ReportMetaData(
            report_id=report_id,
            start=start.isoformat(timespec="seconds") + "Z",
            end=end.isoformat(timespec="seconds") + "Z",
            status="PENDING",
            selected_analyses=[a.value for a in req_analysis],
        ).persist()

        # Add report to scheduler
        Scheduler.add_report_to_scheduled(schedule_id, report_id)

        # Convert times to milliseconds for input source
        start_time_ms = int(start.timestamp() * 1000)
        end_time_ms = int(end.timestamp() * 1000)

        # Create input source and pipeline
        input_source = AnalysisStateSource(start_time_ms, end_time_ms, req_states)
        compose_stages: List[ComposeAnalysis[AnalysisState]] = list(
            map(ComposeAnalysis.to_compose, req_states)
        )

        consumer = ResultConsumer(report_id)
        Pipeline(input_source, compose_stages, consumer).run()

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

        # Scheduler.make_report(req_schedule.schedule_id,
        #         req_schedule.req_analysis,
        #         req_schedule.start_time,
        #         req_schedule.end_time)

        job.at(repeating_time).do(
            job_func=Scheduler.make_report,
            args=(
                req_schedule.schedule_id,
                req_schedule.req_analysis,
                req_schedule.start_time,
                req_schedule.end_time,
            ),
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
