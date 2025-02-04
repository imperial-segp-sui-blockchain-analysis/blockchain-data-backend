from src.result_consumer import ResultConsumer
from typing import Dict
from src.analysis import Result


class CollectResultConsumer(ResultConsumer):
    def __init__(self) -> None:
        self.res_list: Dict[str, Result] = {}
        self.finished: bool = False

    def save(self) -> None:
        self.finished = True

    # Collect stream
    def consume(self, res: Result) -> None:
        self.res_list[res.id] = res
