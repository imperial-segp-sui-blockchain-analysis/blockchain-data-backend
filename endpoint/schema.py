from enum import Enum
import threading
import uuid
import strawberry

from typing import AsyncGenerator, Optional, List, Type
import datetime
from endpoint.data_fetcher import OnlineEndpoint

from endpoint.persistence import (
    ReportMetaData,
    fetch_metadata,
    fetch_result,
    persist_metadata,
)
from src.analysis.analysis import (
    Analysis,
    BarChart,
    EmptyResult,
    LineChart,
    MultipleResult,
    Result,
    ScatterPlot,
)
from src.aggregate import TPS, metric1, metric2
from src.analysis.analysis import AggegrateResult
from src.analysis.objects_per_transaction import ObjectsPerTransaction
from src.analysis.object_popularity import ObjectPopularity
from src.analysis.object_clustering import ObjectClustering
from src.analysis.object_periodicity import ObjectPeriodicity

from endpoint.primitives import (
    FloatPoint,
    PairData,
    PairFloatData,
    PairStrData,
    StrPoint,
)


def res_to_pairdata(value: Result) -> List[PairData]:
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
        # Loop through each result and map them
        aggregate: List[PairData] = []
        for res in value.results:
            aggregate.extend(res_to_pairdata(res))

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
    elif isinstance(value, EmptyResult):
        return []
    else:
        # For any result type we do not expect, we panic.
        raise Exception(f"Panic: Unexpected result type: {type(value).__name__}")


class AnalysisType(Enum):
    OBJECT_PER_TRANSACTION = "ObjectsPerTransaction"
    OBJECT_POPULARITY = "ObjectsPopularity"
    OBJECT_PERIODICITY = "ObjectPeriodicity"
    OBJECT_CLUSTERING = "ObjectClustering"


analysis_class_mapping = {
    AnalysisType.OBJECT_PER_TRANSACTION: ObjectsPerTransaction,
    AnalysisType.OBJECT_POPULARITY: ObjectPopularity,
    AnalysisType.OBJECT_PERIODICITY: ObjectPeriodicity,
    AnalysisType.OBJECT_CLUSTERING: ObjectClustering,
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
    def object_per_transaction(self) -> List[PairData]:
        return res_to_pairdata(
            fetch_result(self.report_id, ObjectsPerTransaction.__name__)
        )

    @strawberry.field
    def object_popularity(self) -> List[PairData]:
        return res_to_pairdata(fetch_result(self.report_id, ObjectPopularity.__name__))

    @strawberry.field
    def object_clustering(self) -> List[PairData]:
        return res_to_pairdata(fetch_result(self.report_id, ObjectClustering.__name__))

    @strawberry.field
    def object_periodicity(self) -> List[PairData]:
        return res_to_pairdata(fetch_result(self.report_id, ObjectPeriodicity.__name__))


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
            id=analysis_id,
            start=start,
            end=end,
            status="PENDING",
            selected_analyses=[a.value for a in analyses],
        )

        persist_metadata(analysis_id, metadata)

        start_time: int = int(datetime.datetime.fromisoformat(start).timestamp() * 1000)
        end_time: int = int(datetime.datetime.fromisoformat(end).timestamp() * 1000)

        anal_list = [
            analysis_class_mapping[field]
            for field in analyses
            if field in analysis_class_mapping.keys()
        ]
        print("[DEBUG] my anal list: ", anal_list)

        def run_in_background(
            anal_list: List[Type[Analysis]],
            start_time: int,
            end_time: int,
            analysis_id: str,
        ) -> None:

            endpoint = OnlineEndpoint(anal_list, start_time, end_time, analysis_id)
            endpoint.run()

        thread = threading.Thread(
            target=run_in_background,
            args=(anal_list, start_time, end_time, analysis_id),
        )
        thread.start()

        return AnalysisResolver(analysis_id)


@strawberry.type
class Subscription:
    @strawberry.subscription
    async def transactions_per_second(
        self, start: Optional[str] = None, end: Optional[str] = None
    ) -> AsyncGenerator[List[FloatPoint], None]:
        data = TPS().gen_res()
        chunk_size = 50
        chunky = []
        count = 0

        start_date = (
            datetime.datetime.fromisoformat(start).replace(tzinfo=None)
            if start
            else None
        )
        end_date = (
            datetime.datetime.fromisoformat(end).replace(tzinfo=None) if end else None
        )

        if isinstance(data, AggegrateResult):
            for x, y in data.points:
                point = datetime.datetime.fromtimestamp(float(x) / 1000).replace(
                    tzinfo=None
                )

                if (start_date and point < start_date) or (
                    end_date and point > end_date
                ):
                    continue  # Skip points outside range

                count += 1
                chunky.append(FloatPoint(x=float(x), y=float(y)))
                if count == chunk_size:
                    yield chunky
                    count = 0
                    chunky = []
        yield chunky

    @strawberry.subscription
    async def metric1(
        self, start: Optional[str] = None, end: Optional[str] = None
    ) -> AsyncGenerator[List[FloatPoint], None]:
        data = metric1().gen_res()
        chunk_size = 50
        chunky = []
        count = 0

        start_date = (
            datetime.datetime.fromisoformat(start).replace(tzinfo=None)
            if start
            else None
        )
        end_date = (
            datetime.datetime.fromisoformat(end).replace(tzinfo=None) if end else None
        )

        if isinstance(data, AggegrateResult):
            for x, y in data.points:
                point = datetime.datetime.fromtimestamp(float(x) / 1000).replace(
                    tzinfo=None
                )

                if (start_date and point < start_date) or (
                    end_date and point > end_date
                ):
                    continue

                count += 1
                chunky.append(FloatPoint(x=float(x), y=float(y)))
                if count == chunk_size:
                    yield chunky
                    count = 0
                    chunky = []
        yield chunky

    @strawberry.subscription
    async def metric2(
        self, start: Optional[str] = None, end: Optional[str] = None
    ) -> AsyncGenerator[List[FloatPoint], None]:
        data = metric2().gen_res()
        chunk_size = 50
        chunky = []
        count = 0

        start_date = (
            datetime.datetime.fromisoformat(start).replace(tzinfo=None)
            if start
            else None
        )
        end_date = (
            datetime.datetime.fromisoformat(end).replace(tzinfo=None) if end else None
        )

        if isinstance(data, AggegrateResult):
            for x, y in data.points:
                point = datetime.datetime.fromtimestamp(float(x) / 1000).replace(
                    tzinfo=None
                )

                if (start_date and point < start_date) or (
                    end_date and point > end_date
                ):
                    continue

                count += 1
                chunky.append(FloatPoint(x=float(x), y=float(y)))
                if count == chunk_size:
                    yield chunky
                    count = 0
                    chunky = []
        yield chunky


schema = strawberry.Schema(query=Query, subscription=Subscription, mutation=Mutation)
