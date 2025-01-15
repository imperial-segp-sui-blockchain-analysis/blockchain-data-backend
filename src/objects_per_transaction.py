from src.transaction_history import TxHistory
from pandas import DataFrame
import pandas as pd


class ObjectsPerTransaction:
    """Finf the number of objects involved in each transaction"""

    def __call__(self, history: TxHistory) -> DataFrame:
        """Take a history and report back the desired statistic of number of objects per transaction

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            DataFrame: Stores the number of objects per tranasaction
        """
        objects: DataFrame = history.objects

        # Count occurrences of each transaction_id
        key_counts: DataFrame = objects["transaction_id"].value_counts().reset_index()
        key_counts.columns = pd.Index(["transaction_id", "object_count"])

        return key_counts
