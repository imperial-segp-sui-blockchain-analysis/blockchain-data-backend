from collections import defaultdict

import numpy as np
from src.analysis.analysis_state import AnalysisState
from src.analysis.db_entity import DBEntity
from src.transaction_history import Tx
from src.analysis.result import LineChart, Result
from src.analysis.analysis import Analysis, fit_kde_dist
from typing import Any, Dict, Generator

from src.utils import add_merge, merge_dicts


class ObjectPopularityState(AnalysisState):
    def __init__(self) -> None:
        self.d: defaultdict[str, float] = defaultdict(float)

    def gen_res(self) -> Result:
        """Generate the object popularity result based on transactions that have been processed so far

        Returns:
            Result: In this case a linechart object is returned.
        """
        # define parameters needed for the BarChart result
        x_label = "total object references (log10)"
        y_label = "% of objects"
        title: str = "Analysis: Object popularity"
        description: str = (
            "Across each transaction unique objects that are on chain are accessed. We are interested in seeing how many accesses does each object have."
        )
        res: LineChart = LineChart(
            self.__class__.__name__, title, description, x_label, y_label
        )

        popularities = list(self.d.values())
        x, pdf = fit_kde_dist(popularities)

        res.add_data(list(np.log(x)), pdf)

        return res

    def compose(self, other: "AnalysisState") -> AnalysisState:
        # If multiple objects appear, then simply add the counts together
        if not isinstance(other, self.__class__):
            raise TypeError("Can only compose with the same type")
        else:
            self.d = merge_dicts(self.d, other.d, add_merge, float)
            return self

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)


class ObjectPopularity(Analysis):
    state: ObjectPopularityState

    """Find the distribution of how many times objects are accessed

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, AnalysisState, None]) -> None:
        super().__init__(res, ObjectPopularityState())

    def gen_res(self) -> Result:
        return self.state.gen_res()

    def process(self, tx: Tx) -> None:
        for object in tx.objects:
            self.state.d[object.address] += 1
