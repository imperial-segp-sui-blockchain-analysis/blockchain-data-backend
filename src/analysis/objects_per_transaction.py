from src.endpoint.progress_loader import ProgressLoader
from src.utils.numerical_utils import fit_kde_dist
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis
from src.transaction_history import Tx
from src.result import LineChart, Result
from typing import List, Optional
import numpy as np


class ObjectsPerTransactionState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(
            ObjectsPerTransaction.__name__, ObjectsPerTransactionCompose.__name__
        )
        self.obj_lens: List[float] = []

    @staticmethod
    def empty() -> "ObjectsPerTransactionState":
        return ObjectsPerTransactionState()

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

    def __init__(self) -> None:
        super().__init__(ObjectsPerTransactionState())

    @staticmethod
    def process_analysis(
        state: ObjectsPerTransactionState, tx: Tx
    ) -> ObjectsPerTransactionState:
        object_len = len(tx.objects)
        state.obj_lens.append(object_len)
        return state


class ObjectsPerTransactionCompose(ComposeAnalysis[ObjectsPerTransactionState]):
    def __init__(self, progress_loader: Optional[ProgressLoader] = None) -> None:
        super().__init__(
            ObjectsPerTransactionState.empty(), progress_loader=progress_loader
        )

    @staticmethod
    def compose(
        this: ObjectsPerTransactionState, other: ObjectsPerTransactionState
    ) -> ObjectsPerTransactionState:
        # Simply append the same type of state together
        this.obj_lens.extend(other.obj_lens)
        return this
