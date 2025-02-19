from collections import defaultdict
from itertools import chain

from src.transaction_history import Tx
from src.analysis.result import LineChart, Result
from src.analysis.analysis import Analysis, fit_kde_dist
from typing import Any, Generator, List
import numpy as np
from numpy import ndarray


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
        """Generate a distribution of the interval times between object references across transaction

        Returns:
            Result: A general way to interpret the results from this analysis.
        """
        print("[DEBUG] Creating result for ObjsPeriod")
        # get all time access intervals across all objects
        all_intervals: List[float] = list(
            chain.from_iterable(intervals for intervals in self.d.values() if intervals)
        )

        x, pdf = fit_kde_dist(all_intervals)
        x_to_log: ndarray[Any, Any] = np.array(x)
        x_log: List[float] = list(np.log(x_to_log, out=x_to_log, where=x_to_log > 0))

        title: str = "Object access interval times"
        description: str = (
            "When objects are accessed there is some interval of time between references, this distribution plots all of these time intervals between accesses for all objects"
        )
        x_label: str = "interval time (log10)"
        y_label: str = "% of times"
        res = LineChart(self.__class__.__name__, title, description, x_label, y_label)
        res.add_data(x_log, pdf)
        print("[DEBUG] Completed result for ObjsPop")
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
