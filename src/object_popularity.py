from collections import defaultdict
from src.transaction_history import shorten_id, Tx
from src.analysis import Analysis, Result, BarChart
from typing import Generator


class ObjectPopularity(Analysis):
    """Find the number of times an object is referenced in a transaction history

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.d: defaultdict[str, float] = defaultdict(float)

    def gen_res(self) -> Result:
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

        x_data, y_data = map(list, zip(*self.d.items()))
        x_data = [shorten_id(x) for x in x_data]

        res: BarChart = BarChart(title, x_label, y_label, description)
        res.add_data(x_data, y_data)

        return res

    def process(self, tx: Tx) -> None:
        for object in tx.objects:
            self.d[object.address] += 1
