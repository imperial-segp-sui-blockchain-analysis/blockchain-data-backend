from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis, fit_kde_dist
from src.transaction_history import Tx
from src.analysis.result import LineChart, Result
from typing import Generator, List
import numpy as np


class ObjectsPerTransactionState(AnalysisState):
    def __init__(self) -> None:
        self.obj_lens: List[float] = []

    def gen_res(self) -> Result:
        """Create a DS that holds information to store the number of objects involved in each transaction

        Returns:
            Result: The result in the form of a LineChart object
        """

        x_label = "Objects in Transaction (log10)"
        y_label = "% of transaction"
        title: str = "Analysis: Objects Per Transaction"
        description: str = (
            "Each transaction involves some number of objects, we can find the distribution of how many objects are in each transaction here."
        )

        res: LineChart = LineChart(
            self.__class__.__name__, title, description, x_label, y_label
        )
        x, pdf = fit_kde_dist(self.obj_lens)
        res.add_data(list(np.log(x)), pdf)

        return res


class ObjectsPerTransaction(Analysis[ObjectsPerTransactionState]):
    """Find the number of objects involved in each transaction"""

    def __init__(self, res: Generator[None, Analysis[AnalysisState], None]) -> None:
        super().__init__(res, ObjectsPerTransactionState)

    @staticmethod
    def compose(
        this: ObjectsPerTransactionState, other: ObjectsPerTransactionState
    ) -> ObjectsPerTransactionState:
        # Simply append the same type of state together
        this.obj_lens.extend(other.obj_lens)
        return this

    @staticmethod
    def process(
        state: ObjectsPerTransactionState, tx: Tx
    ) -> ObjectsPerTransactionState:
        object_len = len(tx.objects)
        state.obj_lens.append(object_len)

        return state
