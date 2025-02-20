from typing import Any, Generator, Iterable
from collections import deque
from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis
from src.transaction_history import Tx


class Pipeline:

    def __init__(
        self,
        analysers: Iterable[Any],
        input_stream: Generator[Tx, None, None],
        reg_get: Generator[None, Analysis[AnalysisState], None],
    ) -> None:
        self.analysers: map[Analysis[AnalysisState]] = map(
            lambda x: x(reg_get), analysers
        )
        self.input_stream = input_stream

    @staticmethod
    def consumer(generator: Generator[Tx, None, None]) -> None:
        deque(generator, maxlen=0)

    def run(self) -> None:
        curr = self.input_stream
        for analyser in self.analysers:
            curr = analyser.analyse(curr)

        # Needed so that the data goes through because it is lazy
        Pipeline.consumer(curr)
