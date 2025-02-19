from typing import Any, Dict, Generator, Iterable, List, Set, Tuple
from src.analysis.db_entity import DBEntity
from src.transaction_history import ChainObject
import uuid


class Result(DBEntity):
    """Stores the information on a result object

    Args:
        ABC: An abstract base class
    """

    def __init__(self, producer: str, title: str, description: str) -> None:
        """Creates a result object with a title and description

        Args:
            title (str): The name of the analysis carried out
            description (str): A description of the analysis carried out
        """
        self.producer: str = producer
        self.title: str = title
        self.description: str = description


class MultipleResult(Result):
    """An analysis result that can be interpreted as a list of results

    Args:
        Result: Child of the result class
    """

    def __init__(
        self, producer: str, title: str, description: str, results: List[Result]
    ) -> None:
        super().__init__(producer, title, description)
        self.results = results

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class ScatterPlot(Result):
    """An analysis result that can be interpreted as a scatter plot

    Args:
        Result: Child of the result class
    """

    def __init__(
        self,
        producer: str,
        title: str,
        description: str,
        x_label: str,
        y_label: str,
        marker: str = "x",
        data_points: List[Tuple[float, float]] = [],
    ) -> None:
        """Contains all data needed to visualise a bar chart object

        Args:
            title (str): title of the analysis carried out
            description (str): description of the analysis carried out
            x_label (str): label for the x axis
            y_label (str): label for the y axis
            marker (str): the marker for the scatter plot
        """
        super().__init__(producer, title, description)
        self.x_label: str = x_label
        self.y_label: str = y_label
        self.marker: str = marker
        self.data_points: List[Tuple[float, float]] = data_points

    def add_data_points(self, data_points: List[Tuple[float, float]]) -> None:
        self.data_points = data_points

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class LineChart(Result):
    """A result object represented by a linechart

    Args:
        Result: Extend the result object
    """

    def __init__(
        self,
        producer: str,
        title: str,
        description: str,
        x_label: str,
        y_label: str,
        x_data: List[float] = [],
        y_data: List[float] = [],
    ) -> None:
        super().__init__(producer, title, description)
        self.x_label: str = x_label
        self.y_label: str = y_label
        self.x_data: List[float] = x_data
        self.y_data: List[float] = y_data

    def add_data(self, x_data: List[float], y_data: List[float]) -> None:
        self.x_data = x_data
        self.y_data = y_data

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class BarChart(Result):
    """An analysis result that can be interpreted as a bar chart

    Args:
        Result: Child of the result class
    """

    x_data: List[str]
    y_data: List[float]

    def __init__(
        self,
        identifier: str,
        title: str,
        x_label: str,
        y_label: str,
        description: str,
        x_data: List[str] = [],
        y_data: List[float] = [],
    ) -> None:
        """Contains all data needed to visualise a bar chart object

        Args:
            title (str): title of the analysis carried out
            x_label (str): label for the x axis
            y_label (str): label for the y axis
            description (str): description of the analysis carried out
        """
        super().__init__(identifier, title, description)
        self.x_label: str = x_label
        self.y_label: str = y_label
        self.x_data: List[str] = x_data
        self.y_data: List[float] = y_data

    def add_data(self, x_data: List[str], y_data: List[float]) -> None:
        self.x_data = x_data
        self.y_data = y_data

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class Link(DBEntity):
    def __init__(self, source: str, target: str):
        self.source = source
        self.target = target

    def __hash__(self) -> int:
        return hash(self.source) + hash(self.target)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Link) and (
            (self.source == other.source and self.target == other.target)
            or (self.source == other.target and self.target == other.source)
        )

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class Node(DBEntity):
    def __init__(self, id: str):
        self.id = id

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class Cluster(DBEntity):
    def __init__(self, id: str, nodes: List[Node], links: List[Link]) -> None:
        self.id = id
        self.nodes = nodes
        self.links = links

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class ClustersResult(Result):
    def __init__(
        self, producer: str, title: str, description: str, clusters: List[Cluster] = []
    ) -> None:
        super().__init__(producer, title, description)
        self.title = title
        self.description = description
        self.clusters = clusters

    @staticmethod
    def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
        return sum(map(lambda x: hash(x.address), cs))

    def add_bundle_objects(self, connections: List[Tuple[str, Set[str]]]) -> None:
        links: set[Link] = set()
        transactions: List[Node] = []
        for x, ys in connections:
            transactions.append(Node(x))
            links.update((Link(x, y) for y in ys))

        self.clusters.append(
            Cluster(
                str(uuid.uuid1().int),
                transactions,
                list(links),
            )
        )

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class EmptyResult(Result):
    def __init__(self) -> None:
        super().__init__("", "", "")

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class AggegrateResult(Result):
    def __init__(
        self,
        id: str,
        title: str,
        description: str,
        data: Generator[Tuple[int, float], None, None],
    ):
        super().__init__(id, title, description)
        self.points = data

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)
