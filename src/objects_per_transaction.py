from src.transaction_history import TxHistory
from pandas import DataFrame
import pandas as pd


class ObjectsPerTransaction:
    """Find the number of objects involved in each transaction"""

    def __init__(self) -> None:
        self.title: str = "Analysis: Objects per Transaction"
        self.description: str = (
            "The following plot describes the number of objects that are involved in each transactions. A custom transaction ID is used for each one "
        )
        self.x_label: str = "transaction_id"

    def __call__(self, history: TxHistory) -> DataFrame:
        """Take a history and report back the desired statistic of number of objects per transaction

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            DataFrame: Stores the number of objects per tranasaction
        """
        objects: DataFrame = history.objects

        # Count occurrences of each transaction_id
        obj_counts: DataFrame = objects["transaction_id"].value_counts().reset_index()
        obj_counts.columns = pd.Index(["transaction_id", "object_count"])

        return obj_counts
