from src.endpoint.persistence import ReportMetaData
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
            metadata.status = "COMPLETE"

            self.metadata.update_one(
                {"serialized_obj.report_id": self.report_id},
                {"$set": metadata.to_dict()},
            )
        else:
            error_str = f"Trying to save '{self.report_id}', but it does not exist."
            raise ValueError(error_str)

    # Collect stream
    def consume(self, out: AnalysisState) -> None:
        res = out.gen_res()
        print("CONSUMIGN")
        self.result_data.insert_one(
            {
                "report_id": self.report_id,
                "producer": res.producer,
                "result": res.to_dict(),
            }
        )
