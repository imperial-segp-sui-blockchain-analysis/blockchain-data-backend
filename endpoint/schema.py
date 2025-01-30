from typing import List, Optional
import strawberry


@strawberry.type
class Pair:
    x: int
    y: int


@strawberry.type
class PairData:
    points: List[Pair]
    label: Optional[str]
    color: Optional[str]


def get_pair_data() -> PairData:
    # Run pipeline to output Analysis data
    return PairData(points=[Pair(x=1, y=2), Pair(x=3, y=4)], label="First", color="red")


@strawberry.type
class Query:
    data: PairData = strawberry.field(resolver=get_pair_data)


schema = strawberry.Schema(query=Query)
