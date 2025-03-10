import functools
import threading
import uuid
import anyio.to_thread
import strawberry
from strawberry.asgi import GraphQL

from typing import AsyncGenerator, Awaitable, Callable, Optional, List, TypeVar, Union
import datetime

from src.analysis.user_clustering import UserClusteringState
from src.endpoint.analysis_type import AnalysisType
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
from src.progress.progress_loader import ProgressLoader

from src.aggregate.aggregate import (
    TxPerSecond,
    ObjectsPerTx,
    TxPerUser,
    stream_metric_data,
)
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
    Statistic,
)

import anyio


F = TypeVar("F", bound=Callable[..., object])


def asyncify(f: F) -> Callable[..., Awaitable[object]]:

    @functools.wraps(f)
    async def wrapper(self: object, *args: object, **kwargs: object) -> object:
        return await anyio.to_thread.run_sync(lambda: f(self, *args, **kwargs))

    return wrapper


@strawberry.type
class AnalysisResolver:
    def __init__(self, report_id: str) -> None:
        self.report_id = report_id

    @strawberry.field
    @asyncify
    def analysis_id(self) -> str:
        return self.report_id

    @strawberry.field
    @asyncify
    def delete_report(self) -> bool:
        return ReportMetaData.delete_from_db(self.report_id)

    @strawberry.field
    @asyncify
    def get_all_reports(self) -> List[str]:
        return ReportMetaData.get_all_reports()

    @strawberry.field
    @asyncify
    def start(self) -> str:
        return ReportMetaData.fetch_from_db(self.report_id).start

    @strawberry.field
    @asyncify
    def end(self) -> str:
        return ReportMetaData.fetch_from_db(self.report_id).end

    @strawberry.field
    @asyncify
    def status(self) -> str:
        return ReportMetaData.fetch_from_db(self.report_id).status

    @strawberry.field
    @asyncify
    def created_at(self) -> int:
        return ReportMetaData.fetch_from_db(self.report_id).created_at

    @strawberry.field
    @asyncify
    def name(self) -> str:
        return ReportMetaData.fetch_from_db(self.report_id).name

    @strawberry.field
    @asyncify
    def progress(self) -> float:
        return ReportMetaData.fetch_from_db(self.report_id).progress

    @strawberry.field
    @asyncify
    def selected_analyses(self) -> List[AnalysisType]:
        return [
            AnalysisType(s)
            for s in ReportMetaData.fetch_from_db(self.report_id).selected_analyses
        ]

    @strawberry.field
    @asyncify
    def object_per_transaction(self) -> List[Data]:
        res1 = ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectsPerTransactionState.__name__ + "__bar")
        )

        res2 = ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectsPerTransactionState.__name__ + "__line")
        )
        return res1 + res2

    @strawberry.field
    @asyncify
    def object_popularity(self) -> List[Data]:
        res1 = ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectPopularityState.__name__ + "__abs")
        )

        res2 = ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectPopularityState.__name__ + "__rel")
        )
        return res1 + res2

    @strawberry.field
    @asyncify
    def object_clustering(self, cluster_id: Optional[str] = None) -> List[Data]:
        if cluster_id:
            return ResponseFormatter.res_to_data(
                fetch_result(self.report_id, cluster_id)
            )

        return ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectClusteringState.__name__)
        )

    @strawberry.field
    def user_clustering(self, cluster_id: Optional[str] = None) -> List[Data]:
        if cluster_id:
            return ResponseFormatter.res_to_data(
                fetch_result(self.report_id, cluster_id)
            )

        return ResponseFormatter.res_to_data(
            fetch_result(self.report_id, UserClusteringState.__name__)
        )

    @strawberry.field
    @asyncify
    def object_periodicity(self) -> List[Data]:
        return ResponseFormatter.res_to_data(
            fetch_result(self.report_id, ObjectPeriodicityState.__name__)
        )


@strawberry.type
class ScheduleResolver:
    def __init__(self, schedule_id: str) -> None:
        self.schedule_iden = schedule_id

    @strawberry.field
    @asyncify
    def schedule_id(self) -> str:
        return self.schedule_iden

    @strawberry.field
    @asyncify
    def delete_schedule(self) -> bool:
        return ScheduleMetaData.delete_from_db(self.schedule_iden)

    @strawberry.field
    @asyncify
    def start(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).start

    @strawberry.field
    @asyncify
    def end(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).end

    @strawberry.field
    @asyncify
    def periodicity(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).periodicity

    @strawberry.field
    @asyncify
    def status(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).status

    @strawberry.field
    @asyncify
    def created_at(self) -> int:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).created_at

    @strawberry.field
    @asyncify
    def name(self) -> str:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).name

    @strawberry.field
    @asyncify
    def get_all_schedules(self) -> List[str]:
        return ScheduleMetaData.get_all_schedules()

    @strawberry.field
    @asyncify
    def reportIds(self) -> List[str]:
        return ScheduleMetaData.fetch_from_db(self.schedule_iden).report_ids

    @strawberry.field
    @asyncify
    def halt_schedule(self) -> bool:
        return ScheduleMetaData.halt_schedule(self.schedule_iden)

    @strawberry.field
    @asyncify
    def continue_schedule(self) -> bool:
        return ScheduleMetaData.continue_schedule(self.schedule_iden)


@strawberry.type
class Query:
    @strawberry.field
    @asyncify
    def get_analysis_by_id(self, id: str) -> Optional[AnalysisResolver]:
        print(f"[DEBUG] received information request for report {id}")
        return AnalysisResolver(id)

    @strawberry.field
    @asyncify
    def get_scheduling_by_id(self, id: str) -> Optional[ScheduleResolver]:
        print(f"[DEBUG] received information request for report {id}")
        return ScheduleResolver(id)


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def request_analysis(
        self, start: str, end: str, analyses: List[AnalysisType], schedule_id: str = ""
    ) -> AnalysisResolver:
        analysis_id = str(uuid.uuid4())
        metadata = ReportMetaData(
            report_id=analysis_id,
            start=start,
            end=end,
            status="PENDING",
            selected_analyses=[a.value for a in analyses],
            schedule_id=schedule_id,
        )

        print(f"[DEBUG]: The schedule id is: {schedule_id}")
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
            loader = ProgressLoader(analysis_id)
            compose_stages: List[ComposeAnalysis[AnalysisState]] = [
                ComposeAnalysis.to_compose(s, progress_loader=loader)
                for s in req_states
            ]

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
        schedule.send_schedule()

        return ScheduleResolver(schedule_id)

    @strawberry.mutation
    async def rename_analysis(self, id: str, name: str) -> AnalysisResolver:

        ReportMetaData.rename(id, name)
        return AnalysisResolver(id)

    @strawberry.mutation
    async def rename_schedule(self, id: str, name: str) -> ScheduleResolver:

        ScheduleMetaData.rename(id, name)
        return ScheduleResolver(id)


@strawberry.type
class Subscription:

    @strawberry.subscription
    async def transactions_per_second(
        self, start: str, end: str
    ) -> AsyncGenerator[List[Union[FloatPoint, Statistic]], None]:
        return stream_metric_data(TxPerSecond, start, end)

    @strawberry.subscription
    async def objects_per_transaction(
        self, start: str, end: str
    ) -> AsyncGenerator[List[Union[FloatPoint, Statistic]], None]:
        return stream_metric_data(ObjectsPerTx, start, end)

    @strawberry.subscription
    async def transactions_per_user(
        self, start: str, end: str
    ) -> AsyncGenerator[List[Union[FloatPoint, Statistic]], None]:
        return stream_metric_data(TxPerUser, start, end)


schema = strawberry.Schema(
    query=Query,
    subscription=Subscription,
    types=[PairFloatData, PairStrData, Cluster, ClusterData, Statistic],
    mutation=Mutation,
)

app = GraphQL(schema)
