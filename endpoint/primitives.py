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


@strawberry.interface
class AbstractPairData:
    label: Optional[str]
    x_axis: Optional[str]
    y_axis: Optional[str]


@strawberry.type
class PairStrData(AbstractPairData):
    points: List[StrPoint]


@strawberry.type
class PairFloatData(AbstractPairData):
    points: List[FloatPoint]


PairData = Annotated[Union[PairStrData, PairFloatData], strawberry.union("PairData")]
