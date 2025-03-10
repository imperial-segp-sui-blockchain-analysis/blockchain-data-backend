from collections import defaultdict
from typing import List, Optional

import numpy as np
from src.progress.loader import Loader
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState, add_merge, merge_dicts
from src.transaction_history import Tx
from src.result import BarChart, MultipleResult, Result
from src.analysis.analysis import Analysis


class ObjectPopularityState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(ObjectPopularity.__name__, ObjectPopularityCompose.__name__)
        self.d: defaultdict[str, float] = defaultdict(float)
        self.total_obj_accesses = 0
        self.initial_time: int = -1
        self.final_time: int = -1

    @staticmethod
    def empty() -> "ObjectPopularityState":
        return ObjectPopularityState()

    def gen_res_relative(self) -> Result:
        # define parameters needed for the BarChart result
        x_label = "Object Popularities"
        y_label = "% of objects"
        title: str = "Analysis: Object popularity"
        description: str = (
            "Across each transaction unique objects that are on chain are accessed. We are interested in seeing how many accesses does each object have."
        )

        res: BarChart = BarChart(
            self.__class__.__name__ + "__rel", title, x_label, y_label, description
        )

        popularities = list(self.d.values())
        filtered_popularity = [p for p in popularities if p > 1]

        Q1 = np.percentile(filtered_popularity, 25)
        Q3 = np.percentile(filtered_popularity, 75)
        IQR = Q3 - Q1

        normal_popularity_threshold = Q1 + 1.5 * IQR
        high_popularity_threshold = Q3 + 3 * IQR
        print(
            f"normal threshold: {normal_popularity_threshold} and high threshold {high_popularity_threshold} analysing {len(filtered_popularity) / len(popularities)} of data"
        )

        normal_popularity = [
            x for x in filtered_popularity if x <= normal_popularity_threshold
        ]
        high_popularity = [
            x
            for x in filtered_popularity
            if normal_popularity_threshold < x <= high_popularity_threshold
        ]
        very_high_popularity = [
            x for x in filtered_popularity if x > high_popularity_threshold
        ]

        buckets: dict[str, list[float]] = {
            f"<{normal_popularity_threshold} accesses": normal_popularity,
            f"{normal_popularity_threshold} to {high_popularity_threshold} accesses": high_popularity,
            f">{high_popularity_threshold}": very_high_popularity,
        }

        bin_labels = list(buckets.keys())
        hist = [
            (len(bucket) / len(filtered_popularity)) * 100
            for bucket in buckets.values()
        ]

        res.add_data(bin_labels, hist)

        insight_bounds = (
            f"An absolute bucketing strategy is used in order to sort the objects into popularity based on the number of accesses per unit time.\n"
            f"Bounds for bucketing popularity based on number of references to object{'s' if normal_popularity_threshold != 1 else ''}:\n"
            f"Normal popularity: {normal_popularity_threshold} access{'es' if normal_popularity_threshold != 1 else ''} or below [1, {normal_popularity_threshold}]\n"
            f"High popularity bucket: between {normal_popularity_threshold} and {high_popularity_threshold} access{'es' if high_popularity_threshold != 1 else ''} ({normal_popularity_threshold}, {high_popularity_threshold}]\n"
            f"Very high popularity bucket: above {high_popularity_threshold} access{'es' if high_popularity_threshold != 1 else ''} ({high_popularity_threshold}, ∞)\n"
        )

        res.add_insight(insight_bounds)

        insight_1 = (
            f"Most objects are only accessed once so this analysis considers popularity of all objects are are accessed at least twice."
            f"The relevant objects make up {(len(filtered_popularity) / len(popularities)*100):.2f}% of total objects which is {len(filtered_popularity)} object{'s' if len(filtered_popularity) != 1 else ''}"
        )

        insight_agg_non_zero = (
            f"Aggregate metrics on popularity of all objects that reference >1 object{'s' if len(filtered_popularity) != 1 else ''}:\n"
            f"Min: {min(filtered_popularity)} access{'es' if min(filtered_popularity) != 1 else ''}\n"
            f"Max: {max(filtered_popularity)} access{'es' if max(filtered_popularity) != 1 else ''}\n"
            f"Median: {np.median(filtered_popularity)} access{'es' if np.median(filtered_popularity) != 1 else ''}\n"
            f"High popularity objects make up {round(sum(high_popularity) / self.total_obj_accesses * 100, 2)}% of all object accesses\n"
            f"Very high popularity objects make up {round(sum(very_high_popularity) / self.total_obj_accesses * 100, 2)}% of all object accesses\n"
        )

        res.add_insight(insight_1)
        res.add_insight(insight_agg_non_zero)
        return res

    def gen_res_absolute(self) -> Result:
        # define parameters needed for the BarChart result
        x_label = "Object Popularities"
        y_label = "% of objects"
        title: str = "Analysis: Object popularity"
        description: str = (
            "Across each transaction unique objects that are on chain are accessed. We are interested in seeing how many accesses does each object have."
        )

        res: BarChart = BarChart(
            self.__class__.__name__ + "__abs", title, x_label, y_label, description
        )

        popularities = list(self.d.values())
        filtered_popularity = [p for p in popularities if p > 1]
        elapsed_time = round((self.final_time - self.initial_time)) / 1000  # in s
        normal_popularity_threshold = round(1 * elapsed_time / 300)  # 1 per 5min
        high_popularity_threshold = round(1 * elapsed_time / 60)  # once per minute

        normal_popularity = [
            x for x in filtered_popularity if x <= normal_popularity_threshold
        ]
        high_popularity = [
            x
            for x in filtered_popularity
            if normal_popularity_threshold < x <= high_popularity_threshold
        ]
        very_high_popularity = [
            x for x in filtered_popularity if x > high_popularity_threshold
        ]

        buckets: dict[str, list[float]] = {
            f"<{normal_popularity_threshold} accesses [normal]": normal_popularity,
            f"{normal_popularity_threshold} to {high_popularity_threshold} accesses [high]": high_popularity,
            f">{high_popularity_threshold} [very high]": very_high_popularity,
        }

        bin_labels = list(buckets.keys())
        hist = [
            (len(bucket) / len(filtered_popularity)) * 100
            for bucket in buckets.values()
        ]

        res.add_data(bin_labels, hist)

        insight_bounds = (
            f"An absolute bucketing strategy is used in order to sort the objects into popularity based on the number of accesses per unit time.\n"
            f"Bounds for bucketing popularity based on number of references to object{'s' if normal_popularity_threshold != 1 else ''}:\n"
            f"Normal popularity: {normal_popularity_threshold} access{'es' if normal_popularity_threshold != 1 else ''} or below [max of 0.2 accesses per min]\n"
            f"High popularity bucket: between {normal_popularity_threshold} and {high_popularity_threshold} access{'es' if high_popularity_threshold != 1 else ''} [at most 1 accesses per min]\n"
            f"Very high popularity bucket: above {high_popularity_threshold} access{'es' if high_popularity_threshold != 1 else ''} [more than 1 access per min]\n"
        )

        res.add_insight(insight_bounds)

        insight_1 = (
            f"Most objects are only accessed once so this analysis considers popularity of all objects are are accessed at least twice."
            f"The relevant objects make up {(len(filtered_popularity) / len(popularities)*100):.2f}% of total objects which is {len(filtered_popularity)} object{'s' if len(filtered_popularity) != 1 else ''}"
        )

        insight_agg_non_zero = (
            f"Aggregate metrics on popularity of all objects that reference >1 object{'s' if len(filtered_popularity) != 1 else ''}:\n"
            f"Min: {min(filtered_popularity)} access{'es' if min(filtered_popularity) != 1 else ''}\n"
            f"Max: {max(filtered_popularity)} access{'es' if max(filtered_popularity) != 1 else ''}\n"
            f"Median: {np.median(filtered_popularity)} access{'es' if np.median(filtered_popularity) != 1 else ''}\n"
            f"High popularity objects make up {round(sum(high_popularity) / self.total_obj_accesses * 100, 2)}% of all object accesses\n"
            f"Very high popularity objects make up {round(sum(very_high_popularity) / self.total_obj_accesses * 100, 2)}% of all object accesses\n"
        )

        res.add_insight(insight_1)
        res.add_insight(insight_agg_non_zero)
        return res

    def gen_res(self) -> Result:
        """Generate the object popularity result based on transactions that have been processed so far

        Returns:
            Result: In this case a linechart object is returned.
        """
        res1 = self.gen_res_relative()
        res2 = self.gen_res_absolute()

        results: List[Result] = [res1, res2]

        return MultipleResult(self.__class__.__name__, "", "", results)


class ObjectPopularity(Analysis[ObjectPopularityState]):
    """Find the distribution of how many times objects are accessed

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self) -> None:
        super().__init__(ObjectPopularityState.empty())

    @staticmethod
    def process_analysis(state: ObjectPopularityState, tx: Tx) -> ObjectPopularityState:
        if state.initial_time == -1:
            state.initial_time = tx.unix_time

        state.final_time = tx.unix_time
        for object in tx.objects:
            state.d[object.address] += 1
            state.total_obj_accesses += 1

        return state


class ObjectPopularityCompose(ComposeAnalysis[ObjectPopularityState]):
    def __init__(self, progress_loader: Optional[Loader] = None) -> None:
        super().__init__(ObjectPopularityState(), progress_loader=progress_loader)

    @staticmethod
    def compose(
        this: ObjectPopularityState, other: ObjectPopularityState
    ) -> ObjectPopularityState:
        # If multiple objects appear, then simply add the counts together
        this.d = merge_dicts(this.d, other.d, add_merge, float)
        this.total_obj_accesses += other.total_obj_accesses
        if this.initial_time == -1:
            this.initial_time = other.initial_time
            this.final_time = other.final_time
        elif other.initial_time == -1:
            return this
        else:
            this.initial_time = min(this.initial_time, other.initial_time)
            this.final_time = max(this.final_time, other.final_time)

        return this
