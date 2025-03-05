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
class Data:
    label: Optional[str]
    insights: Optional[List[str]]


@strawberry.interface
class AbstractPairData(Data):
    x_axis: Optional[str]
    y_axis: Optional[str]


@strawberry.type
class PairStrData(AbstractPairData):
    points: List[StrPoint]


@strawberry.type
class PairFloatData(AbstractPairData):
    points: List[FloatPoint]


@strawberry.type
class Link:
    source: str
    target: str


@strawberry.type
class Node:
    id: str
    transactions: List[str]


@strawberry.type
class Cluster(Data):
    clusterId: str
    nodes: List[Node]
    links: List[Link]


@strawberry.type
class ClusterData(Data):
    sizes: List[int]
    uuids: List[str]
    links: List[int]


@strawberry.type
class Statistic(Data):
    name: str
    value: float


PairData = Annotated[Union[PairStrData, PairFloatData], strawberry.union("PairData")]
