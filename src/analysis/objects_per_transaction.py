from src.progress.loader import Loader
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis
from src.transaction_history import Tx
from src.result import BarChart, LineChart, MultipleResult, Result
from typing import List, Optional
import numpy as np

from src.utils.numerical_utils import fit_kde_dist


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

        # Add line chart of all data

        x_label_1 = "Number of objects per transaction (log10)"
        y_label_1 = "% of transactions"
        title_1: str = "Analysis: Objects Per Transaction"
        description_1: str = (
            "Each transaction involves some number of objects, we can find the distribution of how many objects are in each transaction here. whattt???"
        )

        res1: LineChart = LineChart(
            self.__class__.__name__ + "__line",
            title_1,
            description_1,
            x_label_1,
            y_label_1,
        )
        x, pdf = fit_kde_dist(self.obj_lens)
        res1.add_data(list(np.log(x)), pdf)

        # Add bar chart of simple data
        x_label_2 = "Type of Transaction"
        y_label_2 = "% of transactions"
        title_2 = "Analysis: Objects Per Transaction"
        description_2 = "Each transaction involves some number of objects, we can find the distribution of how many objects are in each transaction here. whattt???"
        res2: BarChart = BarChart(
            self.__class__.__name__ + "__bar",
            title_2,
            x_label_2,
            y_label_2,
            description_2,
        )

        small_bucket = [x for x in self.obj_lens if 1 <= x <= 10]
        medium_bucket = [x for x in self.obj_lens if 10 < x <= 100]
        large_bucket = [x for x in self.obj_lens if x > 100]

        buckets = {
            "Small Tx": small_bucket,
            "Medium Tx": medium_bucket,
            "Large Tx": large_bucket,
        }

        bin_labels = list(buckets.keys())
        hist = [(len(bucket) / len(self.obj_lens)) * 100 for bucket in buckets.values()]

        res2.add_data(bin_labels, hist)
        insight_bucket_sizes = "Each bucket category has the following number of objects in a transaction:\nSmall: between 1 and 10 objects\nMedium: between 10 and 100 objects\nLarge: 100+ objects"
        res2.add_insight(insight_bucket_sizes)

        insight_agg = (
            "Aggregate metrics on the number of objects in a transaction:\n"
            f"Min: {min(self.obj_lens)}\n"
            f"Max: {max(self.obj_lens)}\n"
            f"Median: {np.median(self.obj_lens)}\n"
            f"Total transactions processed: {len(self.obj_lens)}"
        )

        res2.add_insight(insight_agg)

        results: List[Result] = [res1, res2]

        return MultipleResult(self.__class__.__name__, "", "", results)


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
    def __init__(self, progress_loader: Optional[Loader] = None) -> None:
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
