from collections import defaultdict
from src.transaction_history import Tx
from src.analysis import Analysis, LineChart, Result
from typing import Generator, List
import numpy as np


class ObjectPeriodicity(Analysis):
    """Find the patterns in the periodcity of object accesses

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.d: defaultdict[str, List[int]] = defaultdict(list)
        self.start_times: defaultdict[str, float] = defaultdict(float)

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Returns:
            Result: A general way to interpret the results from this analysis.
        """
        mean_counts: defaultdict[float, int] = defaultdict(int)
        for _, intervals in self.d.items():
            if intervals:
                mean_interval = round(np.mean(intervals))
                mean_counts[mean_interval] += 1

        x_data: List[float] = list(mean_counts.keys())
        y_data: List[float] = list(mean_counts.values())

        title: str = "Object access periodicity"
        description: str = (
            "The distribution of average interval time for package accesses"
        )
        x_label: str = "mean interval"
        y_label: str = "frequency"
        res = LineChart(title, description, x_label, y_label)
        res.add_data(x_data, y_data)
        return res

    def process(self, tx: Tx) -> None:
        for obj in tx.objects:
            address = obj.address
            time = tx.unix_time

            if address not in self.start_times:
                self.start_times[address] = time
            else:
                # Calculate the interval since the last access
                interval = round(time - self.start_times[address])
                self.d[address].append(interval)
                # Update the last access time to the current time
                self.start_times[address] = time
