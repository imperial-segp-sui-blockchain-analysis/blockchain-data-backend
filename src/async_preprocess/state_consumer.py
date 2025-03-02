import json
from typing import Any, List
from pymongo import MongoClient
from src.analysis.analysis_state import AnalysisState, ErrorState
from src.pipeline.consumer import Consumer
import base64


class AnalysisStateConsumer(Consumer[AnalysisState]):
    MAX_SIZE = 16000000

    def __init__(self, mongo_client: MongoClient[Any], start: int, end: int) -> None:

        db = mongo_client["preprocess"]
        self.data = db.get_collection("results")
        self.chunk_metadata = db.get_collection("chunk_metadata")

        self.start = start
        self.end = end

    def save(self) -> None:
        pass

    @staticmethod
    def get_chunks(data: str) -> List[str]:
        chunks = []
        for i in range(0, len(data), AnalysisStateConsumer.MAX_SIZE):
            chunks.append(data[i : i + AnalysisStateConsumer.MAX_SIZE])
        return chunks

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

        # if already cached, no need to save it again
        if metadata and out_type in metadata.get("chunk_ids", {}):
            return

        # Insert as new entry if type not found in chunk_ids
        b64data: str = base64.b64encode(json.dumps(out_dict).encode("utf-8")).decode(
            "utf-8"
        )
        chunks: List[str] = AnalysisStateConsumer.get_chunks(b64data)
        chunk_ids: List[str] = []
        for chunk in chunks:
            chunk_dict = {"value": chunk}
            chunk_ids.append(self.data.insert_one(chunk_dict).inserted_id)

        # Update or create metadata entry with type-to-result_id mapping
        self.chunk_metadata.update_one(
            {"start": self.start, "end": self.end},
            {
                "$setOnInsert": {"start": self.start, "end": self.end},
                "$set": {f"chunk_ids.{out_type}": chunk_ids},  # Set or update by type
            },
            upsert=True,
        )
