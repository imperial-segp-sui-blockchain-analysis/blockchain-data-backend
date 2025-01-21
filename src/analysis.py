from abc import ABC, abstractmethod

from typing import Generator, Iterable, List, Optional
from src.transaction_history import Tx
import threading
import queue


class Result(ABC):
    """Stores the information on a result object

    Args:
        ABC: An abstract base class
    """

    def __init__(self, title: str, description: str) -> None:
        """Creates a result object with a title and description

        Args:
            title (str): The name of the analysis carried out
            description (str): A description of the analysis carried out
        """
        # super().__init__()
        self.title: str = title
        self.description: str = description


class MultipleResult(Result):
    """An analyses that resulted that can be interpreted as a list of results

    Args:
        Result: Child of the result class
    """

    def __init__(self, title: str, description: str, results: Iterable[Result]) -> None:
        super().__init__(title, description)
        self.results = results


class BarChart(Result):
    """An analyses that resulted that can be interpreted as a bar chart

    Args:
        Result: Child of the result class
    """

    def __init__(
        self,
        title: str,
        x_label: str,
        y_label: str,
        x_data: List[str],
        y_data: List[float],
        description: str,
    ) -> None:
        """Contains all data needed to visualise a bar chart object

        Args:
            title (str): title of the analysis carried out
            x_label (str): label for the x axis
            y_label (str): label for the y axis
            x_data (List[str]): data points for the x axis
            y_data (List[float]): data points for the y axis
            description (str): description of the analysis carried out
        """
        super().__init__(title, description)
        self.x_label: str = x_label
        self.y_label: str = y_label
        self.x_data: List[str] = x_data
        self.y_data: List[float] = y_data


class Analysis(ABC):

    @staticmethod
    def worker(analyser: "Analysis", q: queue.Queue[Optional[Tx]]) -> None:
        while True:
            # Poll queue with blocking behaviour (wait for something in queue)
            task: Optional[Tx] = q.get(block=True)

            # Termination signal
            if task is None:
                break

            analyser.process(task)

        analyser.result = analyser.gen_res()

    def __init__(self, res: Generator[None, Result, None]) -> None:
        self.res = res
        self.result: Result

    # FP
    def analyse(self, mine: Generator[Tx, None, None]) -> Generator[Tx, None, None]:

        # Initialise queue
        q: queue.Queue[Optional[Tx]] = queue.Queue()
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
    def gen_res(self) -> Result:
        pass

    @abstractmethod
    def process(self, tx: Tx) -> None:
        pass
