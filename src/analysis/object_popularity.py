from collections import defaultdict
from typing import Optional

import numpy as np
from src.endpoint.progress_loader import ProgressLoader
from src.utils.numerical_utils import fit_kde_dist
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState, add_merge, merge_dicts
from src.transaction_history import Tx
from src.result import LineChart, Result
from src.analysis.analysis import Analysis


class ObjectPopularityState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(ObjectPopularity.__name__, ObjectPopularityCompose.__name__)
        self.d: defaultdict[str, float] = defaultdict(float)

    @staticmethod
    def empty() -> "ObjectPopularityState":
        return ObjectPopularityState()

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


class ObjectPopularity(Analysis[ObjectPopularityState]):
    """Find the distribution of how many times objects are accessed

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self) -> None:
        super().__init__(ObjectPopularityState.empty())

    @staticmethod
    def process_analysis(state: ObjectPopularityState, tx: Tx) -> ObjectPopularityState:
        for object in tx.objects:
            state.d[object.address] += 1

        return state


class ObjectPopularityCompose(ComposeAnalysis[ObjectPopularityState]):
    def __init__(self, progress_loader: Optional[ProgressLoader] = None) -> None:
        super().__init__(ObjectPopularityState(), progress_loader=progress_loader)

    @staticmethod
    def compose(
        this: ObjectPopularityState, other: ObjectPopularityState
    ) -> ObjectPopularityState:
        # If multiple objects appear, then simply add the counts together
        this.d = merge_dicts(this.d, other.d, add_merge, float)
        return this
