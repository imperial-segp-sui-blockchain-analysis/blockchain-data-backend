import strawberry
from strawberry.types.nodes import InlineFragment

from typing import Optional, Dict, Set, List
import datetime
from data_fetcher import OnlineEndpoint

from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
from src.object_clustering import ObjectClustering
from src.object_periodicity import ObjectPeriodicity

from primitives import PairData


@strawberry.type
class AnalysisResolver:
    def __init__(
        self, start: datetime.datetime, end: datetime.datetime, field_list: Set[str]
    ):
        self.start = int(start.timestamp() * 1000)
        self.end = int(end.timestamp() * 1000)
        self._data: Optional[Dict[str, List[PairData]]] = None

        self.field_list = field_list

    def fetch_data(self) -> Dict[str, List[PairData]]:
        if self._data is None:
            # Cache data across multiple fields
            analysis = {
                "objectPerTransaction": ObjectsPerTransaction,
                "objectPopularity": ObjectPopularity,
                "objectClustering": ObjectClustering,
                "objectPeriodicity": ObjectPeriodicity,
            }

            print(self.field_list)

            field_list = [
                analysis[field] for field in self.field_list if field in analysis.keys()
            ]

            self._data = OnlineEndpoint(field_list, self.start, self.end).run()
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


schema = strawberry.Schema(query=Query)
