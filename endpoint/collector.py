from endpoint.consumer import CollectResultConsumer

from typing import Generator, List, Type

from src.analysis.analysis import Analysis
from src.pipeline import Pipeline
from src.result_generator import ResultGenerator
from src.transaction_history import Tx


class AnalysisCollector:
    def __init__(
        self,
        input_stream: Generator[Tx, None, None],
        anal_list: List[Type[Analysis]],
        analysis_id: str,
    ):
        self.input_stream = input_stream
        self.anal_list = anal_list
        self.analysis_id = analysis_id

    def run(self) -> None:
        # Setup pipeline data
        consumer = CollectResultConsumer(self.analysis_id)
        res_get = ResultGenerator(consumer, len(self.anal_list)).generator()

        pipeline = Pipeline(self.anal_list, self.input_stream, res_get)
        pipeline.run()

        # Busy wait for job to finish
        while not consumer.finished:
            pass
