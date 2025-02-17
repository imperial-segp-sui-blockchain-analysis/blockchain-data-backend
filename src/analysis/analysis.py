from abc import ABC, abstractmethod

import multiprocessing
from typing import Any, Dict, Generator, List, Optional, Tuple
from src.result_producer import ResultProducer
from src.transaction_history import Tx
import threading
from scipy.stats import gaussian_kde
import numpy as np
import json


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


# class NodeGraph(Result):

#     @staticmethod
#     def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
#         return sum(map(lambda x: hash(x.address), cs))

#     def __init__(
#         self,
#         title: str,
#         description: str,
#         clusters: defaultdict[Any, List[Set[ChainObject]]],
#     ) -> None:
#         super().__init__("", title, description)
#         net = Network(notebook=False)
#         print("[DEBUG] adding to pygraphviz")
#         G = pygraphviz.AGraph(strict=False, directed=False)

#         for elements in clusters.values():
#             # small_or_large = sum(map(len, elements))
#             # if small_or_large > 1000 or small_or_large < 5:
#             #     continue
#             # u = set().union(*elements)
#             # v = set().intersection(*elements)

#             # Filter for sparse graphs
#             # if len(v) / len(u) > 0.4:
#             #     continue
#             # mi = min(map(len, elements))
#             # ma = max(map(len, elements))
#             # if len(elements) == 1 or mi / ma >= 0.1:
#             #     continue

#             names = {}
#             for elems in elements:
#                 name = NodeGraph.hashChainObjectList(elems)
#                 # name = uuid.uuid4().hex
#                 G.add_node(name, label="")
#                 names[name] = elems

#             for n1, s1 in names.items():
#                 for n2, s2 in names.items():
#                     if n1 != n2 and not s1.isdisjoint(s2):
#                         G.add_edge(n1, n2)
#             # for edge in itertools.combinations(names, 2):
#             #     G.add_edge(edge[0], edge[1])

#         # Compute layout using Graphviz (Options: "dot", "neato", "twopi", "fdp", "sfdp", "circo")
#         print("[DEBUG] changing layout style")
#         G.layout(prog="neato")
#         print("[DEBUG] adding to pyvis")
#         # Apply Graphviz positions to Pyvis
#         for node in G.nodes():
#             pos = node.attr["pos"]
#             if pos:
#                 x, y = map(float, pos.split(","))

#                 net.add_node(node.name, x=x, y=-y, label="", size=5)

#         for edge in G.edges():
#             net.add_edge(edge[0], edge[1])

#         self.graph = net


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
        data: Generator[Tuple[int, int], None, None],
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
