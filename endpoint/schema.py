import strawberry
from typing import Optional, Dict
from data_fetcher import OfflineAnalysisCollector

from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity

from primitives import PairData


@strawberry.type
class AnalysisResolver:
    def __init__(self, start: int, end: int):
        self.start = start
        self.end = end
        self._data: Optional[Dict[str, PairData]] = None

    def fetch_data(self) -> Dict[str, PairData]:
        if self._data is None:
            self._data = OfflineAnalysisCollector(
                [ObjectsPerTransaction, ObjectPopularity]
            ).run()
        return self._data

    @strawberry.field
    def object_per_transaction(self) -> PairData:
        return self.fetch_data()[ObjectsPerTransaction.__name__]

    @strawberry.field
    def object_popularity(self) -> PairData:
        return self.fetch_data()[ObjectPopularity.__name__]


@strawberry.type
class Query:
    @strawberry.field
    def data(self, start: int, end: int) -> AnalysisResolver:
        return AnalysisResolver(start, end)


schema = strawberry.Schema(query=Query)
