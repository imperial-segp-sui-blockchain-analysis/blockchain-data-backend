import strawberry
from strawberry.types.nodes import InlineFragment

from typing import Any, AsyncGenerator, Iterable, Optional, Dict, Set, List
import datetime
from data_fetcher import OnlineEndpoint

from src.aggregate import TPS, metric1, metric2
from src.analysis import AggegrateResult
from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
from src.object_clustering import ObjectClustering
from src.object_periodicity import ObjectPeriodicity

from primitives import FloatPoint, PairData


@strawberry.type
class AnalysisResolver:

    supported_analysis = {
        "objectPerTransaction": ObjectsPerTransaction,
        "objectPopularity": ObjectPopularity,
        "objectClustering": ObjectClustering,
    }

    def __init__(
        self, start: datetime.datetime, end: datetime.datetime, field_list: Set[str]
    ):
        self.start = int(start.timestamp() * 1000)
        self.end = int(end.timestamp() * 1000)
        self._data: Optional[Dict[str, List[PairData]]] = None

        self.field_list = field_list

    @staticmethod
    def __get_supported(supported: Dict[str, Any], attempted: Iterable[str]) -> Any:
        return [supported[k] for k in attempted if k in supported]

    def fetch_data(self) -> Dict[str, List[PairData]]:
        if self._data is None:
            # Cache data across multiple fields

            print(self.field_list)

            # Here we split up the field list into analysis and aggregation
            analysis = AnalysisResolver.__get_supported(
                AnalysisResolver.supported_analysis, self.field_list
            )

            self._data = OnlineEndpoint(analysis, self.start, self.end).run()
        print(self._data)
        return self._data

    @strawberry.field
    def object_per_transaction(self) -> List[PairData]:
        return self.fetch_data()[ObjectsPerTransaction.__name__]

    @strawberry.field
    def object_popularity(self) -> List[PairData]:
        return self.fetch_data()[ObjectPopularity.__name__]

    @strawberry.field
    def object_clustering(self) -> List[PairData]:
        return self.fetch_data()[ObjectClustering.__name__]

    @strawberry.field
    def object_periodicity(self) -> List[PairData]:
        return self.fetch_data()[ObjectPeriodicity.__name__]


@strawberry.type
class Query:
    @strawberry.field
    def data(
        self,
        start: str,
        end: str,
        info: strawberry.Info[str, str],
    ) -> AnalysisResolver:
        analysis_names: Set[str] = set()

        # Convert strings into datetime
        start_date: datetime.datetime = datetime.datetime.fromisoformat(start)
        end_date: datetime.datetime = datetime.datetime.fromisoformat(end)

        for field in info.selected_fields:
            for selection in field.selections:
                # Check whether we have an InlineFragment
                if isinstance(selection, InlineFragment):
                    raise ValueError("Inline fragments are not supported data field")
                else:
                    analysis_names.add(selection.name)

        return AnalysisResolver(start_date, end_date, analysis_names)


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


schema = strawberry.Schema(query=Query, subscription=Subscription)
