from src.analysis.analysis_state import AnalysisState
from src.transaction_history import Tx
from src.analysis.result import LineChart, MultipleResult, Result
from src.analysis.analysis import Analysis
from typing import Generator, List, Tuple
import numpy as np


class ChainLoadState(AnalysisState):
    def __init__(self) -> None:
        # transactions per second
        self.clock: float = 0
        self.txs: List[float] = []
        self.objs: List[float] = []

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Returns:
            Result: A general way to interpret the results from this analysis.
        """
        print("[DEBUG] Creating result for ChainLoad")
        title: str = "Multiple: Load on the Chain"
        description: str = "Multiple results for the load on the blockchain overtime"
        tx_load: Result = self.__gen_tx_load()
        tx_load_fft: Result = self.__gen_tx_load_fft()
        obj_load: Result = self.__gen_obj_load()
        obj_load_fft = self.__gen_obj_load_fft()
        res = MultipleResult(
            self.__class__.__name__,
            title,
            description,
            [tx_load, tx_load_fft, obj_load, obj_load_fft],
        )
        print("[DEBUG] Finished creating result for ObjsPop")
        return res

    def __gen_tx_load(self) -> Result:
        title: str = "Transactions processed over time"
        description: str = (
            "This chart shows how the transactions flowing through the chain change over time"
        )
        x_label: str = "Time (s)"
        y_label: str = "Transaction count"
        res = LineChart(self.__class__.__name__, title, description, x_label, y_label)
        res.add_data(list(range(1, len(self.txs) + 1)), self.txs)

        return res

    def __fft(self, data: List[float]) -> Tuple[List[float], List[float]]:
        fft_result = np.fft.fft(data)
        frequencies = np.fft.fftfreq(
            len(fft_result), d=1
        )  # 1 sample per second, so d=1

        # Extract positive frequencies
        positive_freqs = frequencies[: len(frequencies) // 2]
        magnitudes = np.abs(fft_result)[: len(fft_result) // 2]

        # Combine into a list of tuples

        return list(positive_freqs), list(magnitudes)

    def __gen_tx_load_fft(self) -> Result:
        # Compute the FFT
        title: str = "FFT on transaction load"
        description: str = (
            "This chart shows the main frequencies that are present in the trasnsactions time series"
        )
        x_label: str = "Frequency"
        y_label: str = "Magnitude"
        res = LineChart(self.__class__.__name__, title, description, x_label, y_label)
        x_data, y_data = self.__fft(self.txs)
        res.add_data(x_data, y_data)
        return res

    def __gen_obj_load(self) -> Result:
        title: str = "Object count over time"
        description: str = (
            "This chart shows how the objects being accessed through the chain change over time"
        )
        x_label: str = "Time (s)"
        y_label: str = "Transaction count"
        res = LineChart(self.__class__.__name__, title, description, x_label, y_label)
        res.add_data(list(range(1, len(self.objs) + 1)), self.objs)

        return res

    def __gen_obj_load_fft(self) -> Result:
        # Compute the FFT
        title: str = "FFT on object load"
        description: str = (
            "This chart shows the main frequencies that are present in the object load time series"
        )
        x_label: str = "Frequency"
        y_label: str = "Magnitude"
        res = LineChart(self.__class__.__name__, title, description, x_label, y_label)

        x_data, y_data = self.__fft(self.objs)
        res.add_data(x_data, y_data)
        return res


class ChainLoad(Analysis[ChainLoadState]):
    """Find the patterns in the load over time

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, Analysis[AnalysisState], None]) -> None:
        super().__init__(res, ChainLoadState)

    @staticmethod
    def compose(this: ChainLoadState, other: ChainLoadState) -> ChainLoadState:
        # TODO: Right now naive is way to simply merge lists
        # However, we should track transaction timestamps and to check for overlap
        # Additionally, we have a strong assumption on the correctness here: this code works iff these two states are "adjacent" in time
        # Ensure that we append in the correct order as this data is not time invariant
        if this.clock < other.clock:
            this.txs.extend(other.txs)
            this.objs.extend(other.objs)
            return this
        else:
            return ChainLoad.compose(other, this)

    @staticmethod
    def process(state: ChainLoadState, tx: Tx) -> ChainLoadState:
        # These must come in order
        if tx.unix_time == state.clock:
            state.txs[-1] += 1
            state.objs[-1] += len(tx.objects)
        else:
            state.clock = tx.unix_time
            state.txs.append(1)
            state.objs.append(len(tx.objects))

        return state
