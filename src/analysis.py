from abc import ABC, abstractmethod

import multiprocessing
from typing import Any, Generator, Iterable, List, Optional, Set, Tuple
from src.result_producer import ResultProducer
from src.transaction_history import ChainObject, Tx
import threading
from scipy.stats import gaussian_kde
import numpy as np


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
        self.id: str = producer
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


class ScatterPlot(Result):
    """An analysis result that can be interpreted as a scatter plot

    Args:
        Result: Child of the result class
    """

    data_points: List[Tuple[float, float]]

    def __init__(
        self,
        producer: str,
        title: str,
        description: str,
        x_label: str,
        y_label: str,
        marker: str = "x",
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

    def add_data_points(self, data_points: List[Tuple[float, float]]) -> None:
        self.data_points = data_points


class LineChart(Result):
    """A result object represented by a linechart

    Args:
        Result: Extend the result object
    """

    x_data: List[float]
    y_data: List[float]

    def __init__(
        self, producer: str, title: str, description: str, x_label: str, y_label: str
    ) -> None:
        super().__init__(producer, title, description)
        self.x_label: str = x_label
        self.y_label: str = y_label

    def add_data(self, x_data: List[float], y_data: List[float]) -> None:
        self.x_data: List[float] = x_data
        self.y_data: List[float] = y_data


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

    def add_data(self, x_data: List[str], y_data: List[float]) -> None:
        self.x_data = x_data
        self.y_data = y_data


class Link:
    def __init__(self, source: ChainObject, target: ChainObject):
        self.source = source
        self.target = target


class Cluster:
    def __init__(self, id: int, nodes: List[ChainObject], links: List[Link]) -> None:
        self.id = id
        self.nodes = nodes
        self.links = links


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
                    links.append(Link(obj, obj2))

            if len(links) > MAX_LINKS:
                break

        self.clusters.append(
            Cluster(ClustersResult.hashChainObjectList(objs), list(objs), links)
        )


class EmptyResult(Result):
    def __init__(self) -> None:
        super().__init__("", "", "")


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
