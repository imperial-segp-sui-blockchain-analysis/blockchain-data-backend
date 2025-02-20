from src.analysis.db_entity import DBEntity
from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis, fit_kde_dist
from src.transaction_history import Tx
from src.analysis.result import LineChart, Result
from typing import Any, Dict, Generator, List
import numpy as np


class ObjectsPerTransactionState(AnalysisState):
    def __init__(self) -> None:
        self.obj_lens: List[float] = []

    def compose(self, other: "AnalysisState") -> AnalysisState:
        # Simply append the same type of state together
        if not isinstance(other, self.__class__):
            raise TypeError("Can only compose with the same type")
        else:
            self.obj_lens.extend(other.obj_lens)
            return self

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)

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


class ObjectsPerTransaction(Analysis):
    state: ObjectsPerTransactionState

    """Find the number of objects involved in each transaction"""

    def __init__(self, res: Generator[None, AnalysisState, None]) -> None:
        super().__init__(res, ObjectsPerTransactionState())

    def gen_res(self) -> Result:
        return self.state.gen_res()

    def process(self, tx: Tx) -> None:
        object_len = len(tx.objects)
        self.state.obj_lens.append(object_len)
