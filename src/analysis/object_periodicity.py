from collections import defaultdict
from itertools import chain

from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import (
    AnalysisState,
    append_list,
    choose_max,
    merge_dicts,
)
from src.transaction_history import Tx
from src.result import BarChart, Result
from src.analysis.analysis import Analysis
from typing import Any, List
import numpy as np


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
        all_intervals: List[float] = list(
            chain.from_iterable(
                intervals
                for intervals in self.d.values()
                if intervals and len(intervals) > 1
            )
        )

        title: str = "Object access interval times"
        description: str = (
            "When objects are accessed there is some interval of time between references, this distribution plots all of these time intervals between accesses for all objects"
        )
        x_label: str = "interval time (log10)"
        y_label: str = "% of times"

        res: BarChart = BarChart(
            self.__class__.__name__, title, x_label, y_label, description
        )
        # Create 25 equal bins
        # Calculate the 99th percentile
        percentile_99 = np.percentile(all_intervals, 99)

        bins: List[float] = list(np.linspace(min(all_intervals), percentile_99, num=25))
        bins.append(float(max(all_intervals)))

        h, e = np.histogram(all_intervals, bins=bins)
        hist: List[Any] = list(h)
        edges: List[Any] = list(e)

        # Normalize hist to percentages
        total = sum(hist)
        hist_percentage: List[float] = [(x / total) * 100 for x in hist]

        # Create bin labels (edges are converted to integers for bin ranges)
        bin_labels: List[str] = [
            f"{int(edges[i])}-{int(edges[i + 1])}" for i in range(len(edges) - 1)
        ]

        res.add_data(bin_labels, hist_percentage)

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
    def __init__(self) -> None:
        super().__init__(ObjectPeriodicityState())

    @staticmethod
    def compose(
        this: ObjectPeriodicityState, other: ObjectPeriodicityState
    ) -> ObjectPeriodicityState:
        this.d = merge_dicts(this.d, other.d, append_list, list)
        this.start_times = merge_dicts(
            this.start_times, other.start_times, choose_max, float
        )
        return this
