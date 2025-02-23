from abc import abstractmethod

import multiprocessing
from typing import (
    Any,
    Dict,
    Generator,
    List,
    Optional,
    Tuple,
    Type,
    TypeVar,
)
from src.analysis.analysis_state import AnalysisState
from src.transaction_history import Tx
import threading
from scipy.stats import gaussian_kde
import numpy as np

from src.pipeline.stage import Stage
from src.pipeline.consumer import Consumer

T = TypeVar("T", bound="AnalysisState")


class Analysis(Stage[Tx, T]):
    def __init__(self, state: Optional[T] = None) -> None:
        if state:
            self.set_state(state)
        else:
            raise ValueError("Did not provide state to compose analysis stage")

    @classmethod
    def to_producer(cls, state: T) -> "Analysis[T]":
        """Finds and returns an instance of the composer class for the given state."""

        producer_name = state.producer  # Get the class name as a string

        # Recursively find all subclasses of ComposeAnalysis
        def get_all_subclasses(
            type: Type["Analysis[Any]"],
        ) -> Dict[str, Type["Analysis[Any]"]]:

            subclasses = {}
            for subclass in type.__subclasses__():
                subclasses[subclass.__name__] = subclass
                subclasses.update(get_all_subclasses(subclass))

            return subclasses

        # Get all ComposeAnalysis subclasses
        subclasses = get_all_subclasses(cls)

        # Ensure the composer class exists
        if producer_name not in subclasses:
            raise ValueError(
                f"Composer class '{producer_name}' not found in Analysis subclasses."
            )

        # get class and instantiate it
        return subclasses[producer_name]()

    @staticmethod
    def worker(
        analyser: "Analysis[AnalysisState]", q: Any, state: AnalysisState
    ) -> None:
        try:
            while True:
                # Poll queue with blocking behaviour (wait for something in queue)
                task: Optional[Tx] = q.get(block=True)

                # Termination signal
                if task is None:
                    break

                state = analyser.process_analysis(state, task)

        except Exception as e:
            print("[ERROR] Received error in worker ", str(e))
            # TODO: make this into an error state which generates an error result
            state = state.__class__.empty()

    @staticmethod
    @abstractmethod
    def process_analysis(state: T, tx: Tx) -> T:
        pass

    # FP
    def process(
        self,
        in_stream: Generator[Tx, None, None],
        out_consumer: Consumer[T],
    ) -> Generator[Tx, None, None]:

        # Initialise queue
        q: multiprocessing.Queue[Optional[Tx]] = multiprocessing.Queue()
        worker_thread = threading.Thread(
            target=Analysis.worker, daemon=True, args=(self, q, self.state)
        )
        worker_thread.start()

        for data in in_stream:
            # Place into queue in non-blocking operation
            q.put(data, block=False)
            yield data

        # Wait for tasks to be done and join
        q.put(None)
        worker_thread.join()

        out_consumer.send(self.state)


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
