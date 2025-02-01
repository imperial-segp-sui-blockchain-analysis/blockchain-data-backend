import strawberry
from typing import List, Optional, Tuple, Union, Annotated


@strawberry.type
class PairStrData:
    points: List[Tuple[str, float]]
    label: Optional[str]


@strawberry.type
class PairFloatData:
    points: List[Tuple[float, float]]
    label: Optional[str]


PairData = Annotated[Union[PairStrData, PairFloatData], strawberry.union("PairData")]
