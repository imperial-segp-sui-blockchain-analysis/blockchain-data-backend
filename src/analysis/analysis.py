from abc import abstractmethod

import multiprocessing
from typing import Any, Generator, List, Optional, Tuple
from src.analysis.analysis_state import AnalysisState
from src.analysis.result import EmptyResult, Result
from src.result_producer import ResultProducer
from src.transaction_history import Tx
import threading
from scipy.stats import gaussian_kde
import numpy as np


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
        except Exception as e:
            print("[ERROR] Received error in worker ", str(e))
            analyser.result = EmptyResult()

    def __init__(
        self, res: Generator[None, Result, None], state: AnalysisState
    ) -> None:
        self.res = res
        self.state = state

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
