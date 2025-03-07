from collections import defaultdict
from typing import Optional

import numpy as np
from src.progress.loader import Loader
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState, add_merge, merge_dicts
from src.transaction_history import Tx
from src.result import BarChart, Result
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
        x_label = "Object access popularity Type"
        y_label = "% of objects"
        title: str = "Analysis: Object popularity"
        description: str = (
            "Across each transaction unique objects that are on chain are accessed. We are interested in seeing how many accesses does each object have."
        )

        res: BarChart = BarChart(
            self.__class__.__name__, title, x_label, y_label, description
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

        buckets = {
            "Normal Popularity": normal_popularity,
            "High Popularity": high_popularity,
            "Very High Popularity": very_high_popularity,
        }

        bin_labels = list(buckets.keys())
        hist = [
            (len(bucket) / len(filtered_popularity)) * 100
            for bucket in buckets.values()
        ]

        res.add_data(bin_labels, hist)

        insight_bounds = (
            f"Bounds for bucketing popularity based on number of referneces to objects:\n"
            f"Normal popularity: {normal_popularity_threshold} acceses or below\n"
            f"High popularity bucket: between {normal_popularity_threshold} and {high_popularity_threshold} acceses\n"
            f"Very high popularity bucket: above {high_popularity_threshold} acceses\n"
        )

        res.add_insight(insight_bounds)

        insight_1 = (
            f"Most objects are only accessed once so this analysis considers popularity of all objects are are accessed at least twice."
            f"The relevant objects make up {(len(filtered_popularity) / len(popularities)*100):.2f}% of total objects"
        )

        insight_agg_non_zero = (
            f"Aggregate metrics on popularity of all objects that reference >1 objects:\n"
            f"Min: {min(filtered_popularity)}\n"
            f"Max: {max(filtered_popularity)}\n"
            f"Median: {np.median(filtered_popularity)}\n"
            f"Total objects: {len(filtered_popularity)}"
        )

        res.add_insight(insight_1)
        res.add_insight(insight_agg_non_zero)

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
    def __init__(self, progress_loader: Optional[Loader] = None) -> None:
        super().__init__(ObjectPopularityState(), progress_loader=progress_loader)

    @staticmethod
    def compose(
        this: ObjectPopularityState, other: ObjectPopularityState
    ) -> ObjectPopularityState:
        # If multiple objects appear, then simply add the counts together
        this.d = merge_dicts(this.d, other.d, add_merge, float)
        return this
