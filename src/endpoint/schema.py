from enum import Enum
import os
import threading
import uuid
import requests
import strawberry

from typing import AsyncGenerator, Optional, List, Type
import datetime

from src.endpoint.schedule_meta_data import ScheduleMetaData
from src.async_preprocess.compose_pipeline.analysis_state_source import (
    AnalysisStateSource,
)
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.endpoint.result_consumer import ResultConsumer
from src.pipeline.pipeline import Pipeline
from src.analysis.analysis_state import AnalysisState

from src.endpoint.report_meta_data import (
    ReportMetaData,
    fetch_result,
)
from src.result import AggegrateResult

from src.aggregate.aggregate import TxPerSecond, ObjectsPerTx, TxPerUser, Aggregate
from src.analysis.objects_per_transaction import ObjectsPerTransactionState

from src.analysis.object_popularity import ObjectPopularityState
from src.analysis.object_clustering import ObjectClusteringState
from src.analysis.object_periodicity import ObjectPeriodicityState

from src.endpoint.response_formatter import ResponseFormatter

from src.endpoint.primitives import (
    Cluster,
    ClusterData,
    Data,
    FloatPoint,
    PairFloatData,
    PairStrData,
)


class AnalysisType(Enum):
    OBJECT_PER_TRANSACTION = ObjectsPerTransactionState.__name__
    OBJECT_POPULARITY = ObjectPopularityState.__name__
    OBJECT_PERIODICITY = ObjectPeriodicityState.__name__
    OBJECT_CLUSTERING = ObjectClusteringState.__name__

    def to_state(self) -> AnalysisState:
        state = globals()[self.value]()
        if not isinstance(state, AnalysisState):
            raise ValueError(
                f"The enum value {self.value} does not correspond to a known AnalysisState"
            )

        return state.empty()


@strawberry.type
class AnalysisResolver:
    def __init__(self, report_id: str) -> None:
        self.report_id = report_id

    @strawberry.field
    def analysis_id(self) -> str:
        return self.report_id

    @strawberry.field
    def delete_report(self) -> None:
        ReportMetaData.delete_from_db(self.report_id)

    @strawberry.field
    def get_all_reports(self) -> List[str]:
        return ReportMetaData.get_all_reports()

    @strawberry.field
    def start(self) -> str:
        return ReportMetaData.fetch_from_db(self.report_id).start

    @strawberry.field
    def end(self) -> str:
        return ReportMetaData.fetch_from_db(self.report_id).end

    @strawberry.field
    def status(self) -> str:
        return ReportMetaData.fetch_from_db(self.report_id).status

    @strawberry.field
    def selected_analyses(self) -> List[AnalysisType]:
        return [
            AnalysisType(s)
            for s in ReportMetaData.fetch_from_db(self.report_id).selected_analyses
        ]

    @strawberry.field
    def object_per_transaction(self) -> List[Data]:
        return ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectsPerTransactionState.__name__)
        )

    @strawberry.field
    def object_popularity(self) -> List[Data]:
        return ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectPopularityState.__name__)
        )

    @strawberry.field
    def object_clustering(self, cluster_id: Optional[str] = None) -> List[Data]:
        if cluster_id:
            return ResponseFormatter.res_to_data(
                fetch_result(self.report_id, cluster_id)
            )

        return ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectClusteringState.__name__)
        )

    @strawberry.field
    def object_periodicity(self) -> List[Data]:
        return ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectPeriodicityState.__name__)
        )


@strawberry.type
class ScheduleResolver:
    def __init__(self, schedule_id: str) -> None:
        self.schedule_iden = schedule_id

    @strawberry.field
    def schedule_id(self) -> str:
        return self.schedule_iden

    @strawberry.field
    def delete_schedule(self) -> None:
        return ScheduleMetaData.delete_from_db(self.schedule_iden)

    @strawberry.field
    def start(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).start

    @strawberry.field
    def end(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).end

    @strawberry.field
    def periodicity(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).periodicity

    @strawberry.field
    def status(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).status

    @strawberry.field
    def get_all_schedules(self) -> List[str]:
        return ScheduleMetaData.get_all_schedules()

    @strawberry.field
    def reportIds(self) -> List[str]:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).report_ids

    @strawberry.field
    def halt_schedule(self) -> None:
        return ScheduleMetaData.halt_schedule(self.schedule_iden)


@strawberry.type
class Query:
    @strawberry.field
    def get_analysis_by_id(self, id: str) -> Optional[AnalysisResolver]:
        print(f"[DEBUG] received information request for report {id}")
        return AnalysisResolver(id)

    @strawberry.field
    def get_scheduling_by_id(self, id: str) -> Optional[ScheduleResolver]:
        print(f"[DEBUG] received information request for report {id}")
        return ScheduleResolver(id)


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def request_analysis(
        self, start: str, end: str, analyses: List[AnalysisType]
    ) -> AnalysisResolver:
        analysis_id = str(uuid.uuid4())
        metadata = ReportMetaData(
            report_id=analysis_id,
            start=start,
            end=end,
            status="PENDING",
            selected_analyses=[a.value for a in analyses],
        )

        metadata.persist()

        start_time: int = int(datetime.datetime.fromisoformat(start).timestamp() * 1000)
        end_time: int = int(datetime.datetime.fromisoformat(end).timestamp() * 1000)

        print(f"[DEBUG] storing on id: {analysis_id}")
        print(f"[DEBUG]: analysis on time {start_time} and {end_time}")
        req_state_list = list(map(AnalysisType.to_state, analyses))

        def run_compose_pipeline(
            req_states: List[AnalysisState],
            start_time: int,
            end_time: int,
            analysis_id: str,
        ) -> None:
            input_source = AnalysisStateSource(start_time, end_time, req_states)
            compose_stages: List[ComposeAnalysis[AnalysisState]] = list(
                map(ComposeAnalysis.to_compose, req_states)
            )

            consumer = ResultConsumer(analysis_id)
            Pipeline(input_source, compose_stages, consumer).run()

        # TODO: refactor it to accept a report metadata as input and rename to generate_report or populate_report
        # start thread to run the composition in the background
        threading.Thread(
            target=run_compose_pipeline,
            args=(req_state_list, start_time, end_time, analysis_id),
        ).start()

        return AnalysisResolver(analysis_id)

    @strawberry.mutation
    async def request_scheduled_analysis(
        self, start: str, end: str, analyses: List[AnalysisType], periodicity: str
    ) -> ScheduleResolver:
        schedule_endpoint = os.getenv("SCHEDULE_ENDPOINT", "chrono_reports")
        schedule_api_url = f"http://{schedule_endpoint}:5000/schedule"

        schedule_id = str(uuid.uuid4())
        schedule = ScheduleMetaData(
            schedule_id,
            periodicity,
            "ACTIVE",
            start,
            end,
            selected_analyses=[a.value for a in analyses],
        )

        schedule.persist()

        payload = {
            "schedule_id": schedule_id,
            "start_time": start,
            "end_time": end,
            "analysis": [a.name for a in analyses],
            "periodicity": periodicity.upper(),
        }

        try:
            # send the schedule request to worker
            response = requests.post(schedule_api_url, json=payload)
            response.raise_for_status()

            print(response.json()["message"])

        except requests.RequestException as e:
            ScheduleMetaData.delete_from_db(schedule_id)
            raise Exception(f"Schedule Reports API call failed: {str(e)}")

        return ScheduleResolver(schedule_id)


async def _stream_metric_data(
    metric_class: Type[Aggregate], start: str, end: str
) -> AsyncGenerator[List[FloatPoint], None]:
    start_timestamp = int(datetime.datetime.fromisoformat(start).timestamp() * 1000)
    end_timestamp = int(datetime.datetime.fromisoformat(end).timestamp() * 1000)

    data = metric_class(start_timestamp, end_timestamp).gen_res()
    chunk_size = 50
    chunky = []
    count = 0

    if isinstance(data, AggegrateResult):
        for x, y in data.points:
            count += 1
            chunky.append(FloatPoint(x=float(x), y=float(y)))

            if count == chunk_size:
                yield chunky
                count = 0
                chunky = []

    if chunky:
        yield chunky


@strawberry.type
class Subscription:

    @strawberry.subscription
    async def transactions_per_second(
        self, start: str, end: str
    ) -> AsyncGenerator[List[FloatPoint], None]:
        return _stream_metric_data(TxPerSecond, start, end)

    @strawberry.subscription
    async def objects_per_transaction(
        self, start: str, end: str
    ) -> AsyncGenerator[List[FloatPoint], None]:
        return _stream_metric_data(ObjectsPerTx, start, end)

    @strawberry.subscription
    async def transactions_per_user(
        self, start: str, end: str
    ) -> AsyncGenerator[List[FloatPoint], None]:
        return _stream_metric_data(TxPerUser, start, end)


schema = strawberry.Schema(
    query=Query,
    subscription=Subscription,
    types=[PairFloatData, PairStrData, Cluster, ClusterData],
    mutation=Mutation,
)
