from consumer import CollectResultConsumer

from typing import Dict, Generator, List, Type

from src.analysis import Analysis, Result
from src.pipeline import Pipeline
from src.result_generator import ResultGenerator
from src.transaction_history import Tx


class AnalysisCollector:
    def __init__(
        self, input_stream: Generator[Tx, None, None], anal_list: List[Type[Analysis]]
    ):
        self.input_stream = input_stream
        self.anal_list = anal_list

    def run(self) -> Dict[str, Result]:
        # Setup pipeline data
        consumer = CollectResultConsumer()
        res_get = ResultGenerator(consumer, len(self.anal_list)).generator()

        pipeline = Pipeline(self.anal_list, self.input_stream, res_get)
        pipeline.run()

        # Busy wait for job to finish
        while not consumer.finished:
            pass

        # Job done!
        return consumer.res_list
