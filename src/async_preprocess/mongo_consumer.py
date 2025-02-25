from typing import Any
from pymongo import MongoClient
from src.analysis.analysis_state import AnalysisState, ErrorState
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
        print("we are saving an analysis")
        if isinstance(out, ErrorState):
            print("[ERROR] Mongo Consumer received ErrorState")
            return

        """Insert or update an AnalysisState and update chunk_ids by type."""
        # Convert AnalysisState to dict
        out_dict = out.to_dict()
        out_type = out.__class__.__name__

        # Find an entry with the same type in chunk_ids
        metadata = self.chunk_metadata.find_one({"start": self.start, "end": self.end})
        result_id = None

        # if already cached, no need to save it again
        if metadata and out_type in metadata.get("chunk_ids", {}):
            return

        # Insert as new entry if type not found in chunk_ids
        result_id = self.data.insert_one(out_dict).inserted_id

        # Update or create metadata entry with type-to-result_id mapping
        self.chunk_metadata.update_one(
            {"start": self.start, "end": self.end},
            {
                "$setOnInsert": {"start": self.start, "end": self.end},
                "$set": {f"chunk_ids.{out_type}": result_id},  # Set or update by type
            },
            upsert=True,
        )
