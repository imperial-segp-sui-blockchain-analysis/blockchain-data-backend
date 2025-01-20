from collections import defaultdict
from src.transaction_history import shorten_id, Tx
from src.analysis import Analysis, Result, BarChart
from typing import Any, Generator


class ObjectPopularity(Analysis):
    """Find the number of times an object is referenced in a transaction history

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self) -> None:
        self.d: defaultdict[str, float] = defaultdict(float)

    def gen_res(self) -> Generator[Result, None, None]:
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

        t: Any = self.d.items()
        x_data, y_data = t
        x_data = [shorten_id(x) for x in x_data]

        res: BarChart = BarChart(title, x_label, y_label, x_data, y_data, description)

        yield res

    def process(self, tx: Tx) -> None:
        for object in tx.objects:
            self.d[object] += 1
