from typing import Generator, List, Type, Dict
from src.analysis import Analysis, Result
from src.pipeline import Pipeline
from src.result_consumer import ResultConsumer
from src.result_generator import ResultGenerator
from src.transaction_history import Tx


class CollectResultConsumer(ResultConsumer):
    def __init__(self) -> None:
        self.res_list: Dict[str, Result] = {}
        self.finished: bool = False

    def save(self) -> None:
        self.finished = True

    # Collect stream
    def consume(self, res: Result) -> None:
        self.res_list[res.title] = res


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


if __name__ == "__main__":
    from main import get_offline_input_stream

    input_stream: Generator[Tx, None, None] = get_offline_input_stream()

    # Setup analysis list
    from src.objects_per_transaction import ObjectsPerTransaction

    anal_list: List[Type[Analysis]] = [ObjectsPerTransaction]

    resolver = AnalysisCollector(input_stream, anal_list)
    print(resolver.run())
