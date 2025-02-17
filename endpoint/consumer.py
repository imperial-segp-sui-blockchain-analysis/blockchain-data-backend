from endpoint.persistence import persist_completion, persist_result
from src.result_consumer import ResultConsumer
from src.analysis.analysis import Result


class CollectResultConsumer(ResultConsumer):
    def __init__(self, analysis_id: str) -> None:
        self.finished: bool = False
        self.analysis_id = analysis_id

    def save(self) -> None:
        self.finished = True
        persist_completion(self.analysis_id)

    # Collect stream
    def consume(self, res: Result) -> None:
        persist_result(self.analysis_id, res)
