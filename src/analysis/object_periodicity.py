from collections import defaultdict
from itertools import chain

from src.analysis.analysis_state import AnalysisState
from src.analysis.db_entity import DBEntity
from src.transaction_history import Tx
from src.analysis.result import LineChart, Result
from src.analysis.analysis import Analysis, fit_kde_dist
from typing import Any, Dict, Generator, List
import numpy as np
from numpy import ndarray

from src.utils import append_list, choose_max, merge_dicts


class ObjectPeriodicityState(AnalysisState):
    def __init__(self) -> None:
        self.d: defaultdict[str, List[int]] = defaultdict(list)
        self.start_times: defaultdict[str, float] = defaultdict(float)

    def compose(self, other: "AnalysisState") -> AnalysisState:
        # We should only be able to compoese the same type
        if not isinstance(other, self.__class__):
            raise TypeError("Can only compose with the same type")
        else:
            # We assume that the two states do not overlap!
            self.d = merge_dicts(self.d, other.d, append_list, list)
            self.start_times = merge_dicts(
                self.start_times, other.start_times, choose_max, float
            )
            return self

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)

    def gen_res(self) -> Result:
        """Generate a distribution of the interval times between object references across transaction

        Returns:
            Result: A general way to interpret the results from this analysis.
        """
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

        return res


class ObjectPeriodicity(Analysis):
    state: ObjectPeriodicityState

    """Find the patterns in the periodcity of object accesses

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, AnalysisState, None]) -> None:
        super().__init__(res, ObjectPeriodicityState())

    def gen_res(self) -> Result:
        return self.state.gen_res()

    def process(self, tx: Tx) -> None:
        # Assume transactions are ordered in ascending timestamp order
        for obj in tx.objects:
            address = obj.address
            time = tx.unix_time

            if address not in self.state.start_times:
                self.state.start_times[address] = time
            else:
                # Calculate the interval since the last access
                interval = round(time - self.state.start_times[address])
                self.state.d[address].append(interval)
                # Update the last access time to the current time
                self.state.start_times[address] = time
