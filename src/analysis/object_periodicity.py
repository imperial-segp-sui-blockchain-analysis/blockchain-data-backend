from collections import defaultdict

from src.progress.loader import Loader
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
from typing import List, Optional
import numpy as np


class ObjectPeriodicityState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(ObjectPeriodicity.__name__, ObjectPeriodicityCompose.__name__)
        self.d: defaultdict[str, List[int]] = defaultdict(list)
        self.start_times: defaultdict[str, float] = defaultdict(float)
        self.initial_time: int = -1
        self.final_time: int = -1

    @staticmethod
    def empty() -> "ObjectPeriodicityState":
        return ObjectPeriodicityState()

    def gen_res(self) -> Result:
        """Generate a distribution of the interval times between object references across transaction

        Returns:
            Result: A general way to interpret the results from this analysis.
        """
        title: str = "Object access interval times"
        description: str = (
            "When objects are accessed there is some interval of time between references, this distribution plots all of these time intervals between accesses for all objects"
        )
        x_label: str = "interval time (log10)"
        y_label: str = "% of times"

        res: BarChart = BarChart(
            self.__class__.__name__, title, x_label, y_label, description
        )

        bucket_counts = {
            "not_periodic_singular": 0,
            "not_periodic_multiple": 0,
            "periodic_whole_range": 0,
            "periodic_subset_range": 0,
        }

        agg_whole_intervals = []
        agg_sub_whole_intervals = []

        elapsed_time = self.final_time - self.initial_time
        print(f"start and final {self.final_time} {self.initial_time}")

        for _, intervals in self.d.items():
            if len(intervals) < 2:
                bucket_counts["not_periodic_singular"] += 1
                continue

            avg_interval = sum(intervals) / len(intervals)
            tolerance = 0.1 * avg_interval
            # allow 10% of data to go against the overall periodic trend
            allowed_deviation = 0.1 * len(intervals)

            deviations = sum(
                abs(interval - avg_interval) > tolerance for interval in intervals
            )

            is_periodic = deviations <= allowed_deviation

            if is_periodic:
                if (
                    sum(intervals) + avg_interval * (elapsed_time / 60000)
                    > elapsed_time
                ):
                    bucket_counts["periodic_whole_range"] += 1
                    agg_whole_intervals.append(avg_interval)
                else:
                    bucket_counts["periodic_subset_range"] += 1
                    agg_sub_whole_intervals.append(avg_interval)
            else:
                if len(intervals) == 1:
                    bucket_counts["not_periodic_singular"] += 1
                else:
                    bucket_counts["not_periodic_multiple"] += 1

        bucket_labels = [
            "Not Periodic (Singular Reference)",
            "Not Periodic (Multiple References)",
            "Periodic (Subset of Time Range)",
            "Periodic (Whole Time Range)",
        ]

        bucket_percentage = [
            (bucket_counts["not_periodic_singular"] / len(self.d)) * 100,
            (bucket_counts["not_periodic_multiple"] / len(self.d)) * 100,
            (bucket_counts["periodic_subset_range"] / len(self.d)) * 100,
            (bucket_counts["periodic_whole_range"] / len(self.d)) * 100,
        ]

        res.add_data(bucket_labels, bucket_percentage)
        if agg_whole_intervals:
            insight_agg_1 = (
                "Aggregate metrics on periodic object intervals that span the whole range:\n"
                f"Min average interval: {round(min(agg_whole_intervals) / 1000, 2)}s\n"
                f"Max average interval: {round(max(agg_whole_intervals) / 1000, 2)}s\n"
                f"Median average interval: {round(np.median(agg_whole_intervals) / 1000, 2)}s\n"
            )
            res.add_insight(insight_agg_1)

        if agg_sub_whole_intervals:
            insight_agg_2 = (
                "Aggregate metrics on periodic object intervals that span a subset of the whole range:\n"
                f"Min average interval: {round(min(agg_sub_whole_intervals) / 1000, 2)}s\n"
                f"Max average interval: {round(max(agg_sub_whole_intervals) / 1000, 2)}s\n"
                f"Median average interval: {round(np.median(agg_sub_whole_intervals) / 1000, 2)}s\n"
            )

            res.add_insight(insight_agg_2)

        return res


class ObjectPeriodicity(Analysis[ObjectPeriodicityState]):
    """Find the patterns in the periodicity of object accesses"""

    def __init__(self) -> None:
        super().__init__(ObjectPeriodicityState())

    @staticmethod
    def process_analysis(
        state: ObjectPeriodicityState, tx: Tx
    ) -> ObjectPeriodicityState:
        if state.initial_time == -1:
            state.initial_time = tx.unix_time

        state.final_time = tx.unix_time

        for obj in tx.objects:
            address = obj.address
            time = tx.unix_time

            if address not in state.start_times:
                state.start_times[address] = time
            else:
                interval = round(time - state.start_times[address])
                # if the interval is zero it is temporally insignificant
                if interval > 0:
                    state.d[address].append(interval)
                    state.start_times[address] = time

        return state


class ObjectPeriodicityCompose(ComposeAnalysis[ObjectPeriodicityState]):
    def __init__(self, progress_loader: Optional[Loader] = None) -> None:
        super().__init__(ObjectPeriodicityState(), progress_loader=progress_loader)

    @staticmethod
    def compose(
        this: ObjectPeriodicityState, other: ObjectPeriodicityState
    ) -> ObjectPeriodicityState:
        this.d = merge_dicts(this.d, other.d, append_list, list)
        this.start_times = merge_dicts(
            this.start_times, other.start_times, choose_max, float
        )
        if this.initial_time == -1:
            this.initial_time = other.initial_time
            this.final_time = other.final_time
        elif other.initial_time == -1:
            return this
        else:
            this.initial_time = min(this.initial_time, other.initial_time)
            this.final_time = max(this.final_time, other.final_time)

        return this
