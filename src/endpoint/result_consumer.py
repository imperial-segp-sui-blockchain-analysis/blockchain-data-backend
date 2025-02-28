import json
from typing import List
from src.database.db_chunker import store_in_chunks
from src.result import MultipleResult, Result
from src.endpoint.report_meta_data import ReportMetaData
from src.analysis.analysis_state import AnalysisState
from src.pipeline.consumer import Consumer
from src.database.mongo_client import mongo_client


class ResultConsumer(Consumer[AnalysisState]):
    def __init__(self, report_id: str) -> None:
        self.finished: bool = False
        self.report_id = report_id

        self.db = mongo_client["results"]
        self.metadata = self.db["metadata"]
        self.result_data = self.db["result_data"]

    def save(self) -> None:
        self.finished = True
        record = self.db["metadata"].find_one(
            {"serialized_obj.report_id": self.report_id}
        )

        if record:
            metadata = ReportMetaData.to_entity(record)
            # TODO: move this into report metadata class
            metadata.status = "COMPLETE"

            self.metadata.update_one(
                {"serialized_obj.report_id": self.report_id},
                {"$set": metadata.to_dict()},
            )
        else:
            error_str = f"Trying to save '{self.report_id}', but it does not exist."
            raise ValueError(error_str)

    def save_result(self, data: Result) -> None:
        if isinstance(data, MultipleResult):
            for result in data.results:
                self.save_result(result)
            return

        # Insert as new entry if type not found in chunk_ids
        chunk_ids: List[str] = store_in_chunks(
            self.result_data, json.dumps(data.to_dict())
        )

        self.result_data.insert_one(
            {
                "report_id": self.report_id,
                "producer": data.producer,
                "result": chunk_ids,
            }
        )

    # Collect stream
    def consume(self, out: AnalysisState) -> None:
        self.save_result(out.gen_res())
