import strawberry
from typing import List, Optional, Dict


@strawberry.type
class Pair:
    x: int
    y: int


@strawberry.type
class PairData:
    points: List[Pair]
    label: Optional[str]
    color: Optional[str]


@strawberry.type
class AnalysisResolver:
    def __init__(self, start: int, end: int):
        self.start = start
        self.end = end
        self._data: Optional[Dict[str, PairData]] = None

    def fetch_data(self) -> Dict[str, PairData]:
        if self._data is None:
            import time

            print("Fetching data!")
            time.sleep(1)
            self._data = {
                "object_per_transaction": PairData(
                    points=[Pair(x=1, y=2), Pair(x=3, y=4)], label="First", color="red"
                ),
                "object_popularity": PairData(
                    points=[Pair(x=4, y=5), Pair(x=7, y=8)],
                    label="Second",
                    color="blue",
                ),
            }
        return self._data

    @strawberry.field
    def object_per_transaction(self) -> PairData:
        return self.fetch_data()["object_per_transaction"]

    @strawberry.field
    def object_popularity(self) -> PairData:
        return self.fetch_data()["object_popularity"]


@strawberry.type
class Query:
    @strawberry.field
    def data(self, start: int, end: int) -> AnalysisResolver:
        return AnalysisResolver(start, end)


schema = strawberry.Schema(query=Query)
