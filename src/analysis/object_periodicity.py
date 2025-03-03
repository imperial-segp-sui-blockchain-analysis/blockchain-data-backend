from collections import defaultdict
from itertools import chain

from src.endpoint.progress_loader import ProgressLoader
from src.utils.numerical_utils import fit_kde_dist
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import (
    AnalysisState,
    append_list,
    choose_max,
    merge_dicts,
)
from src.transaction_history import Tx
from src.result import LineChart, Result
from src.analysis.analysis import Analysis
from typing import Any, List, Optional
import numpy as np
from numpy import ndarray


class ObjectPeriodicityState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(ObjectPeriodicity.__name__, ObjectPeriodicityCompose.__name__)
        self.d: defaultdict[str, List[int]] = defaultdict(list)
        self.start_times: defaultdict[str, float] = defaultdict(float)

    @staticmethod
    def empty() -> "ObjectPeriodicityState":
        return ObjectPeriodicityState()

    def gen_res(self) -> Result:
        """Generate a distribution of the interval times between object references across transaction

        Returns:
            Result: A general way to interpret the results from this analysis.
        """
        # get all time access intervals across all objects
        all_intervals: List[float] = list(
            chain.from_iterable(intervals for intervals in self.d.values() if intervals)
        )

        x, pdf = fit_kde_dist(all_intervals)
        x_to_log: ndarray[Any, Any] = np.array(x)
        x_log: List[float] = list(np.log(x_to_log, out=x_to_log, where=x_to_log > 0))

        title: str = "Object access interval times"
        description: str = (
            "When objects are accessed there is some interval of time between references, this distribution plots all of these time intervals between accesses for all objects"
        )
        x_label: str = "interval time (log10)"
        y_label: str = "% of times"
        res = LineChart(self.__class__.__name__, title, description, x_label, y_label)
        res.add_data(x_log, pdf)

        return res


class ObjectPeriodicity(Analysis[ObjectPeriodicityState]):
    """Find the patterns in the periodicity of object accesses"""

    def __init__(self) -> None:
        super().__init__(ObjectPeriodicityState())

    @staticmethod
    def process_analysis(
        state: ObjectPeriodicityState, tx: Tx
    ) -> ObjectPeriodicityState:
        for obj in tx.objects:
            address = obj.address
            time = tx.unix_time

            if address not in state.start_times:
                state.start_times[address] = time
            else:
                interval = round(time - state.start_times[address])
                state.d[address].append(interval)
                state.start_times[address] = time

        return state


class ObjectPeriodicityCompose(ComposeAnalysis[ObjectPeriodicityState]):
    def __init__(self, progress_loader: Optional[ProgressLoader] = None) -> None:
        super().__init__(ObjectPeriodicityState(), progress_loader=progress_loader)

    @staticmethod
    def compose(
        this: ObjectPeriodicityState, other: ObjectPeriodicityState
    ) -> ObjectPeriodicityState:
        this.d = merge_dicts(this.d, other.d, append_list, list)
        this.start_times = merge_dicts(
            this.start_times, other.start_times, choose_max, float
        )
        return this
