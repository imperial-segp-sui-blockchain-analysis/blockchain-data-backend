from abc import ABC, abstractmethod

import multiprocessing
from typing import Any, Dict, Generator, Iterable, List, Optional, Set, Tuple
from src.result_producer import ResultProducer
from src.transaction_history import ChainObject, Tx
import threading
from scipy.stats import gaussian_kde
import numpy as np
import json
import uuid


class Result(ABC):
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
        # super().__init__()
        self.producer: str = producer
        self.title: str = title
        self.description: str = description

    @abstractmethod
    def to_json(self) -> str:
        pass

    @classmethod
    def from_json(cls, json_data: str) -> "Result":
        print("RUNNING FORM JSON FROM RESULT", flush=True)
        data = json.loads(json_data)

        return Result.from_dict(data)

    @classmethod
    def from_dict(cls, data_dict: Dict[str, str]) -> "Result":
        # get type
        class_type = data_dict.pop("_type", "Result")

        # get class represented
        class_map = {subclass.__name__: subclass for subclass in cls.__subclasses__()}
        class_map["Result"] = cls  # Ensure base class is included

        # return result instance
        return class_map[class_type](**data_dict)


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

    def to_json(self) -> str:
        """Convert to JSON for storage"""
        data = self.__dict__.copy()
        data["_type"] = self.__class__.__name__
        return json.dumps(data)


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

    def to_json(self) -> str:
        """Convert to JSON for persistence"""
        data = self.__dict__.copy()
        data["_type"] = self.__class__.__name__
        return json.dumps(data)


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

    def to_json(self) -> str:
        """Convert to JSON for persistence"""
        data = self.__dict__.copy()  # Copy object attributes
        data["_type"] = self.__class__.__name__  # Store class name
        return json.dumps(data)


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

    def to_json(self) -> str:
        """Convert to JSON for persistence"""
        data = self.__dict__.copy()  # Copy object attributes
        data["_type"] = self.__class__.__name__  # Store class name
        return json.dumps(data)


class Link:
    def __init__(self, source: str, target: str):
        self.source = source
        self.target = target

    def to_dict(self) -> dict[str, str]:
        return {
            "source": str(self.source),
            "target": str(self.target),
        }

    @classmethod
    def from_json(cls, data: dict[str, str]) -> "Link":
        return cls(**data)


class Node:
    def __init__(self, id: str):
        self.id = id

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
        }

    @classmethod
    def from_json(cls, data: dict[str, str]) -> "Node":
        return cls(**data)


class Cluster:
    def __init__(self, id: str, nodes: List[Node], links: List[Link]) -> None:
        self.id = id
        self.nodes = nodes
        self.links = links

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "nodes": [node.to_dict() for node in self.nodes],
            "links": [link.to_dict() for link in self.links],
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Cluster":
        links = [Link.from_json(link) for link in data.get("links", [])]
        data["links"] = links

        nodes: List[Node] = [Node.from_json(node) for node in data.get("nodes", [])]
        data["nodes"] = nodes
        return cls(**data)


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

    def add_bundle_objects(self, objs: Set[ChainObject]) -> None:
        links: List[Link] = []
        MAX_LINKS = 10

        for obj in objs:
            for obj2 in objs:
                if len(links) > MAX_LINKS:
                    break
                if obj2 != obj:
                    links.append(Link(obj.address, obj2.address))

            if len(links) > MAX_LINKS:
                break

        self.clusters.append(
            Cluster(
                str(uuid.uuid1().int),
                list(map(lambda obj: Node(obj.address), objs)),
                links,
            )
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "producer": self.producer,
            "title": self.title,
            "_type": self.__class__.__name__,
            "description": self.description,
            "clusters": [cluster.to_dict() for cluster in self.clusters],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=4)

    @classmethod
    def from_dict(cls, data_dict: Dict[str, Any]) -> "ClustersResult":
        data_dict.pop("_type", None)

        clusters_data = data_dict.pop("clusters", [])
        clusters = [Cluster.from_json(cluster) for cluster in clusters_data]

        data_dict["clusters"] = clusters

        return cls(
            producer=data_dict["producer"],
            title=data_dict["title"],
            description=data_dict["description"],
            clusters=data_dict["clusters"],
        )


class EmptyResult(Result):
    def __init__(self) -> None:
        super().__init__("", "", "")

    def to_json(self) -> str:
        """Convert to JSON for persistence"""
        data = self.__dict__.copy()  # Copy object attributes
        data["_type"] = self.__class__.__name__  # Store class name
        return json.dumps(data)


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

    def to_json(self) -> str:
        """Convert to JSON for persistence"""
        data = self.__dict__.copy()  # Copy object attributes
        data["_type"] = self.__class__.__name__  # Store class name
        return json.dumps(data)


class Analysis(ResultProducer):

    @staticmethod
    def worker(analyser: "Analysis", q: Any) -> None:
        try:
            while True:
                # Poll queue with blocking behaviour (wait for something in queue)
                task: Optional[Tx] = q.get(block=True)

                # Termination signal
                if task is None:
                    break

                analyser.process(task)

            analyser.result = analyser.gen_res()
        except Exception:
            analyser.result = EmptyResult()

    def __init__(self, res: Generator[None, Result, None]) -> None:
        self.res = res
        self.result: Result

    # FP
    def analyse(self, mine: Generator[Tx, None, None]) -> Generator[Tx, None, None]:

        # Initialise queue
        q: multiprocessing.Queue[Optional[Tx]] = multiprocessing.Queue()
        worker_thread = threading.Thread(
            target=Analysis.worker, daemon=True, args=(self, q)
        )
        worker_thread.start()

        for data in mine:
            # Place into queue in non-blocking operation
            q.put(data, block=False)
            yield data

        # Wait for tasks to be done and join
        q.put(None)
        worker_thread.join()

        # Create the results
        self.res.send(self.result)

    @abstractmethod
    def process(self, tx: Tx) -> None:
        pass


def fit_kde_dist(xs: List[float]) -> Tuple[List[float], List[Any]]:
    """KDE estimates a continuous probability density function (PDF) by smoothing the data over a range

    Args:
        xs (List[float]): data to fit a  pdf to

    Returns:
        Tuple[List[float], List[float]]: the new x data and the pdf
    """
    kde = gaussian_kde(xs)
    # sample the distribution at 1000 equally spaced points
    new_x: List[float] = list(np.linspace(min(xs), max(xs), 1000))
    ys = list(np.array(kde(new_x)))
    return new_x, ys
