from src.transaction_history import TxHistory, shorten_id
from src.analysis import Analysis, Result, BarChart
from pandas import DataFrame
import pandas as pd
from typing import List


class ObjectPopularity(Analysis):
    """Find the number of times an object is referenced in a transaction history

    Args:
        Analysis: Extends the analysis abstract class
    """

    def analyse(self, history: TxHistory) -> Result:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            Result: In this case a barchart object is returned.
        """
        # define parameters needed for the BarChart result
        x_label = "object_id"
        y_label = "frequency"
        title: str = "Analysis: Objects popularity"
        description: str = (
            "The following plot describes the number of times that an object is changed across all transactions. The object IDs are shortened due to their length"
        )

        # Count occurrences of each transaction_id
        objects: DataFrame = history.objects

        data: DataFrame = objects[history.object_id_label].value_counts().reset_index()
        data.columns = pd.Index([x_label, y_label])

        x_data: List[str] = data[x_label].to_list()
        x_data = [shorten_id(x) for x in x_data]
        y_data: List[float] = data[y_label].to_list()

        res: BarChart = BarChart(title, x_label, y_label, x_data, y_data, description)

        return res
