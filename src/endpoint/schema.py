from enum import Enum
import threading
import uuid
import strawberry

from typing import AsyncGenerator, Dict, Optional, List, Type
import datetime
from src.async_preprocess.compose_pipeline.analysis_state_source import (
    AnalysisStateSource,
)
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.endpoint.result_consumer import ResultConsumer
from src.pipeline.pipeline import Pipeline
from src.analysis.analysis_state import AnalysisState

from src.endpoint.report_meta_data import (
    ReportMetaData,
    fetch_metadata,
    fetch_result,
    persist_metadata,
)
from src.result import (
    BarChart,
    ClustersResult,
    EmptyResult,
    ErrorResult,
    LineChart,
    MultipleResult,
    Result,
    ScatterPlot,
    AggegrateResult,
)
from src.aggregate.aggregate import TxPerSecond, ObjectsPerTx, TxPerUser, Aggregate
from src.analysis.objects_per_transaction import ObjectsPerTransactionState

from src.analysis.object_popularity import ObjectPopularityState
from src.analysis.object_clustering import ObjectClusteringState
from src.analysis.object_periodicity import ObjectPeriodicityState

from src.endpoint.primitives import (
    Cluster,
    ClusterData,
    Data,
    FloatPoint,
    Link,
    Node,
    PairFloatData,
    PairStrData,
    StrPoint,
)


def res_to_data(value: Result) -> List[Data]:
    """Maps individual Result objects into PairData

    Args:
        value (Result): A Result object

    Returns:
        List[PairData]: A list of PairData objects
    """
    # BarChart represents [(str, float)] data
    if isinstance(value, BarChart):
        points_tuple = list(zip(value.x_data, value.y_data))
        # Convert points into correct data type
        points_str: List[StrPoint] = [
            StrPoint(id=str(x), value=y) for x, y in points_tuple
        ]
        return [
            PairStrData(
                points=points_str,
                label=value.description,
                x_axis=value.x_label,
                y_axis=value.y_label,
            )
        ]

    # ScatterPlot represents [(float, float)] data
    elif isinstance(value, ScatterPlot):
        points_float: List[FloatPoint] = [
            FloatPoint(x=x, y=y) for x, y in value.data_points
        ]
        return [
            PairFloatData(
                points=points_float,
                label=value.description,
                x_axis=value.x_label,
                y_axis=value.y_label,
            )
        ]

    elif isinstance(value, MultipleResult):
        print("getting multiple results", flush=True)

        # Loop through each result and map them
        aggregate: List[Data] = []
        for res in value.results:
            aggregate.extend(res_to_data(res))

        return aggregate

    elif isinstance(value, LineChart):
        # LineChart represents [(float, float)] data
        points_line_chart = list(zip(value.x_data, value.y_data))
        # Convert points into correct data type
        points_line_chart_list: List[FloatPoint] = [
            FloatPoint(x=x, y=y) for x, y in points_line_chart
        ]
        return [
            PairFloatData(
                points=points_line_chart_list,
                label=value.description,
                x_axis=value.x_label,
                y_axis=value.y_label,
            )
        ]

    elif isinstance(value, ClustersResult):
        clusters: List[Cluster] = [
            Cluster(
                clusterId=c.id,
                nodes=[Node(id=node.id) for node in c.nodes],
                links=[
                    Link(source=str(link.source), target=str(link.target))
                    for link in c.links
                ],
            )
            for c in value.clusters
        ]

        return [ClusterData(clusters=clusters, label=value.description)]

    elif isinstance(value, EmptyResult):
        return []

    elif isinstance(value, ErrorResult):
        raise Exception(f"Error: ErrorResult encountered with message {value.error}")

    else:
        # For any result type we do not expect, we panic.
        raise Exception(f"Panic: Unexpected result type: {type(value).__name__}")


class AnalysisType(Enum):
    OBJECT_PER_TRANSACTION = ObjectsPerTransactionState.__name__
    OBJECT_POPULARITY = ObjectPopularityState.__name__
    OBJECT_PERIODICITY = ObjectPeriodicityState.__name__
    OBJECT_CLUSTERING = ObjectClusteringState.__name__


analysis_state_mapping: Dict[AnalysisType, AnalysisState] = {
    atype: globals()[atype.value]() for atype in AnalysisType
}


@strawberry.type
class AnalysisResolver:
    def __init__(self, report_id: str):
        self.report_id = report_id

    @strawberry.field
    def analysis_id(self) -> str:
        return self.report_id

    @strawberry.field
    def start(self) -> str:
        return fetch_metadata(self.report_id).start

    @strawberry.field
    def end(self) -> str:
        return fetch_metadata(self.report_id).end

    @strawberry.field
    def status(self) -> str:
        return fetch_metadata(self.report_id).status

    @strawberry.field
    def selected_analyses(self) -> List[AnalysisType]:
        return [
            AnalysisType(s) for s in fetch_metadata(self.report_id).selected_analyses
        ]

    @strawberry.field
    def object_per_transaction(self) -> List[Data]:
        return res_to_data(
            fetch_result(self.report_id, ObjectsPerTransactionState.__name__)
        )

    @strawberry.field
    def object_popularity(self) -> List[Data]:
        return res_to_data(fetch_result(self.report_id, ObjectPopularityState.__name__))

    @strawberry.field
    def object_clustering(self) -> List[Data]:
        return res_to_data(fetch_result(self.report_id, ObjectClusteringState.__name__))

    @strawberry.field
    def object_periodicity(self) -> List[Data]:
        return res_to_data(
            fetch_result(self.report_id, ObjectPeriodicityState.__name__)
        )


@strawberry.type
class Query:
    @strawberry.field
    def get_analysis_by_id(self, id: str) -> Optional[AnalysisResolver]:
        print(f"[DEBUG] received information request for report {id}")
        return AnalysisResolver(id)


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def request_analysis(
        self, start: str, end: str, analyses: List[AnalysisType]
    ) -> AnalysisResolver:
        analysis_id = str(uuid.uuid4())
        print(f"[DEBUG] storing on id: {analysis_id}")

        metadata = ReportMetaData(
            report_id=analysis_id,
            start=start,
            end=end,
            status="PENDING",
            selected_analyses=[a.value for a in analyses],
        )

        persist_metadata(metadata)

        start_time: int = int(datetime.datetime.fromisoformat(start).timestamp() * 1000)
        end_time: int = int(datetime.datetime.fromisoformat(end).timestamp() * 1000)

        anal_list = [
            analysis_state_mapping[field]
            for field in analyses
            if field in analysis_state_mapping.keys()
        ]
        print("[DEBUG] my anal list: ", anal_list)

        def run_in_background(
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

        thread = threading.Thread(
            target=run_in_background,
            args=(anal_list, start_time, end_time, analysis_id),
        )
        thread.start()

        return AnalysisResolver(analysis_id)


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
    types=[PairFloatData, PairStrData, ClusterData],
    mutation=Mutation,
)
