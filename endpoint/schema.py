import strawberry
from strawberry.types.nodes import InlineFragment

from typing import Optional, Dict, Set, List
from data_fetcher import OnlineEndpoint

from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
from src.object_clustering import ObjectClustering

from primitives import PairData


@strawberry.type
class AnalysisResolver:
    def __init__(self, start: int, end: int, field_list: Set[str]):
        self.start = start
        self.end = end
        self._data: Optional[Dict[str, List[PairData]]] = None

        self.__analysis__ = {
            "objectPerTransaction": ObjectsPerTransaction,
            "objectPopularity": ObjectPopularity,
            "objectClustering": ObjectClustering,
        }

        self.field_list = [self.__analysis__[field] for field in field_list]

    def fetch_data(self) -> Dict[str, List[PairData]]:
        if self._data is None:
            # Cache data across multiple fields
            self._data = OnlineEndpoint(self.field_list, self.start, self.end).run()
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


@strawberry.type
class Query:
    @strawberry.field
    def data(
        self, start: int, end: int, info: strawberry.Info[str, str]
    ) -> AnalysisResolver:
        analysis_names: Set[str] = set()

        for field in info.selected_fields:
            for selection in field.selections:
                # Check whether we have an InlineFragment
                if isinstance(selection, InlineFragment):
                    raise ValueError("Inline fragments are not supported data field")
                else:
                    analysis_names.add(selection.name)

        return AnalysisResolver(start, end, analysis_names)


schema = strawberry.Schema(query=Query)
