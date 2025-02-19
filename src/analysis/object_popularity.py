from collections import defaultdict

import numpy as np
from src.transaction_history import Tx
from src.analysis.result import LineChart, Result
from src.analysis.analysis import Analysis, fit_kde_dist
from typing import Generator


class ObjectPopularity(Analysis):
    """Find the distribution of how many times objects are accessed

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.d: defaultdict[str, float] = defaultdict(float)

    def gen_res(self) -> Result:
        """Generate the object popularity result based on transactions that have been processed so far

        Returns:
            Result: In this case a linechart object is returned.
        """
        print("[DEBUG] Creating result for ObjsPop")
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

        print("[DEBUG] Cpmpleted result for ObjPop")

        return res

    def process(self, tx: Tx) -> None:
        for object in tx.objects:
            self.d[object.address] += 1
