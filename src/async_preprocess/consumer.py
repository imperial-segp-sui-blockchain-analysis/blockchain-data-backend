from typing import Any, List
from pymongo import MongoClient
from src.analysis.analysis import Result
from src.result_consumer import ResultConsumer


class MongoConsumer(ResultConsumer):
    def __init__(self, mongo_client: MongoClient[Any]) -> None:
        self.db = mongo_client["preprocess"]
        self.chunk: List[str] = []

    def save(self) -> None:
        # Once we save, put chunk into the database
        self.db.insert_many(self.chunk)

    def consume(self, res: Result) -> None:
        self.chunk.append(res.to_json())
