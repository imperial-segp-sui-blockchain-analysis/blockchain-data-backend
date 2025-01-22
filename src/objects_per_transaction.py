from collections import defaultdict
from src.transaction_history import Tx
from src.analysis import Analysis, Result, ScatterPlot
from typing import Generator


class ObjectsPerTransaction(Analysis):
    """Find the number of objects involved in each transaction"""

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.d: defaultdict[float, float] = defaultdict(float)

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of objects per transaction

        Args:
            history (TxHistory): The transaction history to process

        Returns:
            Result: The result in the form of a BarChart object
        """
        # define parameters needed for the BarChart result
        y_label = "Number of Txs"
        x_label = "Objects involved in Tx"
        title: str = "Analysis: Objects Per Transaction"
        description: str = (
            "The following plot describes the number of objects associated with transactions in the timeframe."
        )

        res: ScatterPlot = ScatterPlot(title, description, x_label, y_label)
        res.add_data_points(list(((y, x) for (x, y) in self.d.items())))

        return res

    def process(self, tx: Tx) -> None:
        self.d[len(tx.objects)] += 1
