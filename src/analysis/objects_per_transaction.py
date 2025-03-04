from src.progress.loader import Loader
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis
from src.transaction_history import Tx
from src.result import BarChart, Result
from typing import List, Optional
import numpy as np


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

        x_label = "Number of Objects in Tx"
        y_label = "% of transactions"
        title: str = "Analysis: Objects Per Transaction"
        description: str = (
            "Each transaction involves some number of objects, we can find the distribution of how many objects are in each transaction here. whattt???"
        )
        res: BarChart = BarChart(
            self.__class__.__name__, title, x_label, y_label, description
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

        res.add_data(bin_labels, hist)
        insight_bucket_sizes = "Bounds for buckets:\nSmall: between 1 and 10\nMedium: between 10 and 100\nLarge: 100+"
        res.add_insight(insight_bucket_sizes)

        insight_agg = (
            "Aggregate metrics on transactions:\n"
            f"Min number of objects in a transaction: {min(self.obj_lens)}\n"
            f"Max number of objects in a transaction: {max(self.obj_lens)}\n"
            f"Median number of objects in a transaction: {np.median(self.obj_lens)}\n"
            f"Total transactions processed: {len(self.obj_lens)}"
        )

        res.add_insight(insight_agg)
        return res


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
