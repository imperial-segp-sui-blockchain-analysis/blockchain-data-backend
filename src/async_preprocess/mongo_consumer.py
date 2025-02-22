from typing import Any
from pymongo import MongoClient
from src.analysis.analysis_state import AnalysisState
from src.pipeline.consumer import Consumer


class MongoConsumer(Consumer[AnalysisState]):
    def __init__(self, mongo_client: MongoClient[Any], start: int, end: int) -> None:

        db = mongo_client["preprocess"]
        self.data = db.get_collection("results")
        self.chunk_metadata = db.get_collection("chunk_metadata")

        self.start = start
        self.end = end

    def save(self) -> None:
        pass

    def consume(self, out: AnalysisState) -> None:
        # insert the state into the results collection
        result = self.data.insert_one(out.to_dict()).inserted_id

        # Update or create metadata entry with the new result ID
        self.chunk_metadata.update_one(
            {"start": self.start, "end": self.end},
            {
                "$setOnInsert": {"start": self.start, "end": self.end},
                "$push": {"chunk_ids": result},
            },
            upsert=True,
        )
