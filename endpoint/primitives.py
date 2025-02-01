import strawberry
from typing import List, Optional, Union, Annotated


@strawberry.type
class StrPoint:
    id: str
    value: float


@strawberry.type
class FloatPoint:
    x: float
    y: float


@strawberry.type
class PairStrData:
    points: List[StrPoint]
    label: Optional[str]


@strawberry.type
class PairFloatData:
    points: List[FloatPoint]
    label: Optional[str]


PairData = Annotated[Union[PairStrData, PairFloatData], strawberry.union("PairData")]
