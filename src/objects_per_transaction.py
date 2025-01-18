from src.transaction_history import TxHistory
from src.analysis import Analysis, Result, BarChart
from pandas import DataFrame
import pandas as pd
from typing import List


class ObjectsPerTransaction(Analysis):
    """Find the number of objects involved in each transaction"""

    def analyse(self, history: TxHistory) -> Result:
        """Take a history and report back the desired statistic of number of objects per transaction

        Args:
            history (TxHistory): The transaction history to process

        Returns:
            Result: The result in the form of a BarChart object
        """
        x_label = "transaction_id"
        y_label = "frequency"
        title: str = "Analysis: Objects per Transaction"
        description: str = (
            "The following plot describes the number of times objects that are involved in each transaction"
        )
        objects: DataFrame = history.objects

        # Count occurrences of each transaction_id
        data: DataFrame = (
            objects[history.transaction_id_label].value_counts().reset_index()
        )
        data.columns = pd.Index([x_label, y_label])
        data.sort_values(by=x_label, ascending=True, inplace=True)

        x_data: List[str] = data[x_label].to_list()
        y_data: List[float] = data[y_label].to_list()

        res: BarChart = BarChart(title, x_label, y_label, x_data, y_data, description)

        return res
