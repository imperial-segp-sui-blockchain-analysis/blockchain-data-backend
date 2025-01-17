from src.transaction_history import TxHistory
from pandas import DataFrame
import pandas as pd


class ObjectPopularity:
    """Find the number of times an object is referenced in a transaction history"""

    def __init__(self) -> None:
        self.title: str = "Analysis: Objects popularity"
        self.description: str = (
            "The following plot describes the number of times that an object is changed across all transactions. The object IDs are shortened due to their length"
        )

    def __call__(self, history: TxHistory) -> DataFrame:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            DataFrame: Stores the number of times each object is referenced
        """
        objects: DataFrame = history.objects

        # Count occurrences of each transaction_id
        freqs: DataFrame = objects["object_id"].value_counts().reset_index()
        freqs.columns = pd.Index(["object_id", "frequency"])

        return freqs
