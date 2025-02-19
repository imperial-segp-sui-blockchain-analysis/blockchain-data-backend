from typing import Any, Dict, List
from pymongo import MongoClient
from src.analysis.analysis_state import AnalysisState
from src.analysis_state_consumer import AnalysisConsumer


class MongoConsumer(AnalysisConsumer):
    def __init__(self, mongo_client: MongoClient[Any], start: int, end: int) -> None:
        self.db = mongo_client["preprocess"]
        self.data = self.db.get_collection("results")
        self.chunk_metadata = self.db.get_collection("chunk_metadata")
        self.chunk: List[Dict[str, Any]] = []

        self.start = start
        self.end = end

    def save(self) -> None:
        # Once we save, put chunk into the database
        inserted = self.data.insert_many(self.chunk)
        # Extract objectId and create a metadata object
        metadata = {
            "start": self.start,
            "end": self.end,
            "chunk_ids": inserted.inserted_ids,
        }
        self.chunk_metadata.insert_one(metadata)

    def consume(self, state: AnalysisState) -> None:
        self.chunk.append(state.gen_res().to_dict())
