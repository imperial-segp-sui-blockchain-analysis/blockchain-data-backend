from abc import abstractmethod

import multiprocessing
import multiprocessing.connection
from typing import Any, Generator, Optional, TypeVar, cast
from src.utils.class_utils import get_all_subclasses
from src.analysis.analysis_state import AnalysisState, ErrorState
from src.transaction_history import Tx

from src.pipeline.stage import Stage
from src.pipeline.consumer import Consumer

T = TypeVar("T", bound="AnalysisState")

MAX_TRANSACTIONS = 100


class Analysis(Stage[Tx, T]):
    def __init__(self, state: Optional[T] = None) -> None:
        if state:
            self.set_state(state)
        else:
            raise ValueError("Did not provide state to compose analysis stage")

    # FP
    def process(
        self,
        in_stream: Generator[Tx, None, None],
        out_consumer: Consumer[T],
    ) -> Generator[Tx, None, None]:

        # Initialise queue
        parent_conn, child_conn = multiprocessing.Pipe()
        q: multiprocessing.Queue[Optional[Tx]] = multiprocessing.Queue()
        worker_thread = multiprocessing.Process(
            target=Analysis.worker, args=(self, q, self.state, child_conn)
        )

        worker_thread.start()

        for data in in_stream:
            # Place into queue in non-blocking operation
            q.put(data)
            yield data

        # Wait for tasks to be done and join
        q.put(None)
        self.state: AnalysisState = parent_conn.recv()  # type: ignore
        worker_thread.join()

        out_consumer.send(cast(T, self.state))

    @staticmethod
    @abstractmethod
    def process_analysis(state: T, tx: Tx) -> T:
        pass

    @staticmethod
    def worker(
        analyser: "Analysis[AnalysisState]",
        q: Any,
        state: AnalysisState,
        pipe: multiprocessing.connection.Connection,
    ) -> None:
        try:
            while True:
                # Poll queue with blocking behaviour (wait for something in queue)
                task: Optional[Tx] = q.get(block=True)
                # Termination signal
                if task is None:
                    pipe.send(cast(AnalysisState, state))  # type: ignore
                    pipe.close()
                    break

                state = analyser.process_analysis(state, task)

            print("FINISHED")
        except Exception as e:
            print("[ERROR] Received error in worker ", repr(e))
            state = ErrorState()

    @classmethod
    def to_producer(cls, state: T) -> "Analysis[T]":
        """Finds and returns an instance of the composer class for the given state."""

        producer_name = state.producer  # Get the class name as a string

        # Get all ComposeAnalysis subclasses
        subclasses = get_all_subclasses(cls)

        # Ensure the composer class exists
        if producer_name not in subclasses:
            raise ValueError(
                f"Analysis class '{producer_name}' not found in Analysis subclasses."
            )

        # get class and instantiate it
        return subclasses[producer_name]()
