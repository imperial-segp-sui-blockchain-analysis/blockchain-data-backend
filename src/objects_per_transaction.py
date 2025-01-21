from collections import defaultdict
from src.transaction_history import Tx
from src.analysis import Analysis, Result, BarChart
from typing import Generator


class ObjectsPerTransaction(Analysis):
    """Find the number of objects involved in each transaction"""

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.d: defaultdict[str, float] = defaultdict(float)

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of objects per transaction

        Args:
            history (TxHistory): The transaction history to process

        Returns:
            Result: The result in the form of a BarChart object
        """
        # define parameters needed for the BarChart result
        x_label = "object count"
        y_label = "transaction count"
        title: str = "Analysis: Objects popularity"
        description: str = (
            "The following plot describes the number of times that an object is changed across all transactions."
        )
        x_data, y_data = map(list, zip(*self.d.items()))

        res: BarChart = BarChart(title, x_label, y_label, description)
        res.add_data(x_data, y_data)

        return res

    def process(self, tx: Tx) -> None:
        self.d["{}".format(len(tx.objects))] += 1
